import asyncio
from io import BytesIO
from typing import Dict, List, Tuple
from uuid import UUID

from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from backend.config import _process_pool_executor, get_s3_client, get_bucket_name
from backend.core.bill_parser import process_pdf
from backend.db_models.jobs import JobStatusEnum
from backend.db_models.bills import BillStatusEnum
from backend.endpoints.schemas import ClassifyPdfResponse, JobResponse, JobBillInfo, GetJobsQueryParams, GetJobsResponse
from backend.models.bill_keywords import UtilityType
from backend.repository.image_repository import ImageObjectsRepository
from backend.repository.job_repository import JobRepository
from backend.repository.query_objects.delete_job import delete_job_query
from backend.services.helpers import create_bill, update_job, get_image_object

# Test UUIDs (replace with actual values in production)
TEST_USER_ID = UUID("00000000-0000-0000-0000-000000000002")

class JobService:
    def __init__(self, db_session: AsyncSession):
        self.db_session = db_session

    async def create_job_service(
        self, 
        pdfs: List[Dict], 
        name: str, 
        year: int, 
        company_code: str
    ) -> JobResponse:
        """
        Runs OCR pipeline on the provided PDF files.
        Returns a JobResponse containing the classification results.
        """
        # TODO: do we want to commit creations immediately?
        job_repo = JobRepository(self.db_session)
        job_id = await job_repo.create_job(
            name=name,
            created_by=TEST_USER_ID,
            year=year,
            company_code=company_code,
            status=JobStatusEnum.CLASSIFYING
        )
        await self.db_session.flush()

        image_ids: List[Tuple[str, UUID]] = []

        # Upload PDFs and create image objects
        for file in pdfs:
            upload_file_obj = file['file']
            file_size = file['size']

            image_id = await self.create_image_object(upload_file_obj, job_id, upload_file_obj.filename, file_size)
            image_ids.append((upload_file_obj.filename, image_id))

        # Flush created image objects to DB
        await self.db_session.flush()

        try:
            result = await self.process_job(image_ids, job_id)
            status = JobStatusEnum.CLASSIFIED if not result.error else JobStatusEnum.FAILED
            await update_job(self.db_session, job_id=job_id, status=status)

        except Exception as e:
            print(f"Error occurred with job {job_id}: {str(e)}")
            await update_job(self.db_session, job_id=job_id, status=JobStatusEnum.FAILED)
            result = JobResponse(data={}, job_id=job_id, error=True, error_message="Error occurred while processing job")

        return result

    async def process_job(self, image_ids: List[Tuple[str, UUID]], job_id: UUID) -> JobResponse:
        """
        Process PDFs from Object Storage and creates worker processes.
        Returns a JobResponse containing the classification results.
        """
        resp: Dict[UUID, ClassifyPdfResponse] = {}
        pdf_metadata: Dict[UUID, Tuple[str, bytes]] = {}

        # Fetch PDFs
        async with get_s3_client() as s3_client:
            for pdf_name, image_id in image_ids:
                with BytesIO() as buffer:
                    try:
                        image_object = await get_image_object(self.db_session, image_id)
                        if not image_object:
                            raise Exception(f"Image object not found for ID: {image_id}")

                        await s3_client.download_fileobj(
                            Bucket=get_bucket_name(),
                            Key=image_object.object_key,
                            Fileobj=buffer
                        )
                        buffer.seek(0)
                        pdf_metadata[image_id] = (pdf_name, buffer.getvalue())

                    except Exception as e:
                        resp[image_id] = ClassifyPdfResponse(
                            error=True,
                            error_message=f"Failed to fetch {pdf_name}. Please try again: {str(e)}",
                            retryable=True
                        )

        if not pdf_metadata:
            return JobResponse(data=resp, job_id=job_id, error=True, error_message="Failed to download PDFs. Please try again.")

        # Process PDFs in a child process due to OCR
        event_loop = asyncio.get_event_loop()
        results = await event_loop.run_in_executor(
            _process_pool_executor, process_pdf_batch, pdf_metadata
        )

        for image_id, result in results.items():
            if isinstance(result, dict):
                info: Dict[UUID, JobBillInfo] = {}
                for _, bill_info in result.items():
                    bill_id = await create_bill(
                        db_session=self.db_session,
                        job_id=job_id,
                        image_id=image_id,
                        status=BillStatusEnum.AWAITING_CONFIRMATION,
                        bill_type_enum=UtilityType(bill_info.bill_type.name.lower()),
                        page_start=bill_info.pages[0],
                        page_end=bill_info.pages[1],
                    )
                    info[bill_id] = bill_info

                resp[image_id] = ClassifyPdfResponse(
                    error=False,
                    info=info,
                    retryable=False
                )
            elif isinstance(result, str):
                resp[image_id] = ClassifyPdfResponse(
                    error=True,
                    error_message=result,
                    retryable=True
                )

        all_failed = all(result.error for result in resp.values())
        return JobResponse(
            data=resp,
            job_id=job_id,
            error=all_failed,
            error_message="Failed to process PDFs. Please try again." if all_failed else ""
        )

    async def create_image_object(self, file: UploadFile, job_id: UUID, file_name: str, file_size: int) -> UUID:
        """
        Upload file to S3 and create database record.
        Cleans up S3 object if DB write fails.
        """
        object_key = f"{job_id}/{file_name}"
        file_content = await file.read()

        with BytesIO(file_content) as file_stream:
            async with get_s3_client() as s3_client:
                await s3_client.upload_fileobj(
                    file_stream,
                    Bucket=get_bucket_name(),
                    Key=object_key,
                    ExtraArgs={"ContentType": file.content_type}
                )

            try:
                image_object_id = await ImageObjectsRepository(self.db_session).create_image_object(
                    job_id=job_id,
                    pdf_name=file_name,
                    size_bytes=file_size,
                    uploaded_by=TEST_USER_ID,
                    object_key=object_key,
                )
            except Exception as e:
                async with get_s3_client() as s3_client:
                    await s3_client.delete_object(Bucket=get_bucket_name(), Key=object_key)
                raise Exception(f"Failed to create image object for {file_name}: {str(e)}")

        return image_object_id

    async def retrieve_jobs_service(self, user_id: UUID, query_params: GetJobsQueryParams) -> List[GetJobsResponse]:
        """
        Gets all Jobs pertaining to the user_id using JobRepository

        Args:
            - user_id: UUID of user
            - query_params: Contains all query params for filtering and sorting Jobs table

        Returns:
            - list[GetJobsResponse]: A list of all Jobs created by user
        """
        job_repo = JobRepository(self.db_session)
        try:
            jobs = await job_repo.get_jobs(user_id, query_params)
        
            return [
                GetJobsResponse(
                    job_id=job.id,
                    name=job.name,
                    year=job.year,
                    company_code=job.company_code,
                    status=job.status,
                    created_at=job.created_at,
                    updated_at=job.updated_at
                ) for job in jobs
            ] 
        except Exception as e:
            print(f"Failed to retrieve jobs: {str(e)}")
            raise 
    
    async def delete_job(self, job_id: UUID) -> None:
        """
        Deletes a job and its associated data and images from S3.
        """
        await delete_job_query(self.db_session, job_id)

def process_pdf_batch(pdf_metadata: Dict[UUID, Tuple[str, bytes]]) -> Dict[UUID, Dict[str, JobBillInfo] | str]:
    """
    Processes a batch of PDFs and returns the classification results and billing arguments.
    This function is to be run in a child process ONLY.
    """
    res: Dict[UUID, Dict[str, JobBillInfo] | str] = {}

    for image_id, (pdf_name, pdf_buffer) in pdf_metadata.items():
        try:
            classification = process_pdf(pdf_buffer)
            assert isinstance(classification, dict), f"Expected dict from process_pdf, got {type(classification)}"
            res[image_id] = classification
        except Exception as e:
            # TODO: logging
            print(f"Error image {image_id}: {str(e)}")
            res[image_id] = f"Failed to process {pdf_name}. Please try again: {str(e)}"

    return res
