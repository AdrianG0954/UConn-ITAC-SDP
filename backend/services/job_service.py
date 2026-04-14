import asyncio
from io import BytesIO
from typing import Dict, List, Tuple, Union
from uuid import UUID

from fastapi import UploadFile
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from backend.config import _process_pool_executor, get_async_s3_client, get_bucket_name, get_sync_s3_client, get_ocr_enabled_for_job
from backend.core.bill_parser import process_pdf
from backend.db_models.bills import BillStatusEnum
from backend.db_models.jobs import JobStatusEnum
from backend.db_models.users import Users
from backend.endpoints.schemas import (
    ClassifyPdfResponse,
    GetJobsQueryParams,
    GetJobsResponse,
    JobBillInfo,
    JobResponse,
    RetryJobResponse,
    UpdateJobRequest,
)
from backend.models.bill_keywords import UtilityType
from backend.repository.image_repository import ImageObjectsRepository
from backend.repository.job_repository import JobRepository
from backend.repository.query_objects.delete_job import delete_job_query
from backend.services.helpers import create_bill, update_job, get_image_object

EMPTY_CLASSIFICATION_MESSAGE = (
    "No bill text could be extracted from this PDF. "
    "Enable OCR in Admin settings, or use a PDF with embedded (selectable) text."
)


class JobService:
    def __init__(self, db_session: AsyncSession):
        self.db_session = db_session
        self.job_repo = JobRepository(db_session)
        self.image_repo = ImageObjectsRepository(db_session)

    async def create_job_service(
        self,
        pdfs: List[Dict],
        name: str,
        company_code: str,
        user: Users
    ) -> JobResponse:
        """
        Runs OCR pipeline on the provided PDF files.
        Returns a JobResponse containing the classification results.
        """
        job_id = await self.job_repo.create_job(
            name=name,
            created_by=user.id,
            company_code=company_code,
            status=JobStatusEnum.CLASSIFYING,
        )
        try:
            await self.db_session.flush()
        except IntegrityError:
            # the only issue that could happen here is a duplicate company code (as Job IDs are unique)
            raise ValueError(
                "A job with this company code already exists for your account."
            ) from None

        image_ids: List[Tuple[str, UUID]] = []

        # Upload PDFs and create image objects
        for file in pdfs:
            upload_file_obj = file['file']
            filename = upload_file_obj.filename
            file_size = file['size']

            image_id = await self.create_image_object(upload_file_obj, job_id, filename, file_size, user.id)
            image_ids.append((filename, image_id))

        # Flush created image objects to DB
        await self.db_session.flush()

        try:
            result = await self.process_job(
                user_id=user.id,
                image_ids=image_ids,
                job_id=job_id,
            )
            status = (
                JobStatusEnum.CLASSIFIED if not result.error else JobStatusEnum.FAILED
            )
            await update_job(self.db_session, user_id=user.id, job_id=job_id, status=status)

        except Exception as e:
            print(f"Error occurred with job {job_id}: {str(e)}")
            await update_job(
                self.db_session, user_id=user.id, job_id=job_id, status=JobStatusEnum.FAILED
            )
            result = JobResponse(
                data={},
                job_id=job_id,
                error=True,
                error_message="Error occurred while processing job",
            )

        return result

    async def process_job(
        self,
        user_id: UUID,
        image_ids: List[Tuple[str, UUID]],
        job_id: UUID,
    ) -> JobResponse:
        """
        Process PDFs from Object Storage and creates worker processes.
        Returns a JobResponse containing the classification results.
        """
        resp: Dict[UUID, ClassifyPdfResponse] = {}
        pdf_metadata: Dict[UUID, Tuple[str, str]] = {}

        # Build metadata; PDF bytes are downloaded in worker process to avoid parent-process memory overhead.
        for pdf_name, image_id in image_ids:
            image_object = await get_image_object(self.db_session, user_id=user_id, image_id=image_id)
            if not image_object:
                raise ValueError(f"Image object not found for ID: {image_id}")
            pdf_metadata[image_id] = (pdf_name, image_object.object_key)

        if not pdf_metadata:
            return JobResponse(
                data=resp,
                job_id=job_id,
                error=True,
                error_message="Failed to download PDFs. Please try again.",
            )

        # Process PDFs in a child process due to OCR
        ocr_flag = get_ocr_enabled_for_job()
        event_loop = asyncio.get_event_loop()
        results = await event_loop.run_in_executor(
            _process_pool_executor,
            process_pdf_batch,
            pdf_metadata,
            ocr_flag,
        )

        bills = await self.create_bills_from_classifications(user_id=user_id, results=results, job_id=job_id)
        resp.update(bills)

        all_failed = any(result.error for result in resp.values())
        return JobResponse(
            data=resp,
            job_id=job_id,
            error=all_failed,
            error_message="Failed to process PDFs. Please try again." if all_failed else None,
        )

    async def create_image_object(
        self, file: UploadFile, job_id: UUID, file_name: str, file_size: int, user_id: UUID
    ) -> UUID:
        """
        Upload file to S3 and create database record.
        Cleans up S3 object if DB write fails.
        """
        object_key = f"{job_id}/{file_name}"
        async with get_async_s3_client() as s3_client: #type: ignore (Pylance incorrectly flags)
            await s3_client.upload_fileobj(
                Fileobj=file.file,
                Bucket=get_bucket_name(),
                Key=object_key,
                ExtraArgs={"ContentType": file.content_type}
            )

        try:
            image_object_id = await ImageObjectsRepository(self.db_session).create_image_object(
                job_id=job_id,
                pdf_name=file_name,
                size_bytes=file_size,
                uploaded_by=user_id,
                object_key=object_key,
            )
        except Exception as e:
            async with get_async_s3_client() as s3_client: #type: ignore (Pylance incorrectly flags)
                await s3_client.delete_object(Bucket=get_bucket_name(), Key=object_key)
            raise Exception(f"Failed to create image object for {file_name}: {str(e)}")

        return image_object_id

    async def retrieve_jobs_service(
        self, user: Users, query_params: GetJobsQueryParams
    ) -> List[GetJobsResponse]:
        """
        Gets all Jobs pertaining to the user_id using JobRepository
        """
        try:
            jobs = await self.job_repo.get_jobs(user.id, query_params)

            return [
                GetJobsResponse(
                    job_id=job.id,
                    name=job.name,
                    company_code=job.company_code,
                    status=job.status,
                    created_at=job.created_at,
                    updated_at=job.updated_at,
                )
                for job in jobs
            ]
        except Exception as e:
            print(f"Failed to retrieve jobs: {str(e)}")
            raise

    async def delete_job(self, user: Users, job_id: UUID) -> None:
        """
        Deletes a job and its associated data and images from S3.
        """
        await delete_job_query(self.db_session, user_id=user.id, job_id=job_id)

    async def retry_classification(
        self, user: Users, job_id: UUID, req: List[UUID]
    ) -> RetryJobResponse:
        # ensure job exists before proceeding
        job = await self.job_repo.get_job(user_id=user.id, job_id=job_id)
        if not job:
            raise ValueError(f"Job {job_id} not found")

        pdf_metadata: Dict[UUID, Tuple[str, str]] = {}
        images = await ImageObjectsRepository(self.db_session).get_images(user_id=user.id, image_ids=req)
        if len(images) != len(req):
            raise ValueError("Some images not found")

        for image in images:
            pdf_metadata[image.id] = (image.pdf_name, image.object_key)

        ocr_flag = get_ocr_enabled_for_job()
        event_loop = asyncio.get_event_loop()
        results = await event_loop.run_in_executor(
            _process_pool_executor,
            process_pdf_batch,
            pdf_metadata,
            ocr_flag,
        )
        data = await self.create_bills_from_classifications(user_id=user.id, results=results, job_id=job_id)

        all_failed = all(result.error for result in data.values())
        resp = RetryJobResponse(
            data=data,
            error=all_failed,
            error_message="Failed to process PDFs. Please try again." if all_failed else None,
        )

        # Update job status as we retried all failing bills.
        await update_job(
            self.db_session, 
            user_id=user.id,
            job_id=job_id, 
            status=JobStatusEnum.CLASSIFIED if not resp.error else JobStatusEnum.FAILED
        )
        return resp

    async def create_bills_from_classifications(
        self, user_id: UUID, results: Dict[UUID, Union[Dict[str, JobBillInfo], str]], job_id: UUID
    ) -> Dict[UUID, ClassifyPdfResponse]:
        resp = {}
        for image_id, result in results.items():
            if isinstance(result, dict):
                if not result:
                    resp[image_id] = ClassifyPdfResponse(
                        error=True,
                        error_message=EMPTY_CLASSIFICATION_MESSAGE,
                    )
                    continue
                info: Dict[UUID, JobBillInfo] = {}
                for _, bill_info in result.items():
                    bill_id = await create_bill(
                        db_session=self.db_session,
                        user_id=user_id,
                        job_id=job_id,
                        image_id=image_id,
                        status=BillStatusEnum.AWAITING_CONFIRMATION,
                        bill_type_enum=UtilityType(bill_info.bill_type.name.lower()),
                        bill_type_confidence=bill_info.bill_type.confidence,
                        page_start=bill_info.pages[0],
                        page_end=bill_info.pages[1],
                    )
                    info[bill_id] = bill_info

                resp[image_id] = ClassifyPdfResponse(
                    error=False, info=info
                )
            elif isinstance(result, str):
                resp[image_id] = ClassifyPdfResponse(
                    error=True, error_message=result
                )
        return resp
    

    async def update_job_service(self, user: Users, job_id: UUID, req: UpdateJobRequest) -> None:
        """
        Updates a job's name
        """
        await update_job(self.db_session, user_id=user.id, job_id=job_id, name=req.name)


def process_pdf_batch(
    pdf_metadata: Dict[UUID, Tuple[str, str]],
    ocr_enabled: bool = True,
) -> Dict[UUID, Union[Dict[str, JobBillInfo], str]]:
    """
    Processes a batch of PDFs and returns the classification results and billing arguments.
    This function is to be run in a child process ONLY.
    """
    res: Dict[UUID, Union[Dict[str, JobBillInfo], str]] = {}

    s3_client = get_sync_s3_client()
    try:
        for image_id, (pdf_name, object_key) in pdf_metadata.items():
            with BytesIO() as buffer:
                try:
                    s3_client.download_fileobj(
                        Bucket=get_bucket_name(),
                        Key=object_key,
                        Fileobj=buffer
                    )
                    buffer.seek(0)
                    classification = process_pdf(buffer.getvalue(), ocr_enabled=ocr_enabled)
                    assert isinstance(classification, dict), f"Expected dict from process_pdf, got {type(classification)}"
                    res[image_id] = classification
                except Exception as e:
                    # TODO: logging
                    print(f"Error image {image_id}: {str(e)}")
                    res[image_id] = f"Failed to process {pdf_name}. Please try again: {str(e)}"
    except Exception as e:
        print(f"Error processing PDF batch: {str(e)}")
        raise
    finally:
        s3_client.close()

    return res
