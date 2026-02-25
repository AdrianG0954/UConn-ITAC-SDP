import asyncio
from io import BytesIO
from typing import Dict, List, Tuple
from uuid import UUID

from fastapi import UploadFile

from backend.config import _process_pool_executor, get_s3_client, lock
from backend.core.bill_parser import process_pdf
from backend.db_models.jobs import Jobs, JobStatusEnum
from backend.db_models.bills import BillStatusEnum
from backend.endpoints.schemas import ClassifyPdfResponse, JobResponse, JobQueryParams
from backend.models.bill_keywords import UtilityType
from backend.repository.config import get_db_session
from backend.repository.image_objects_repository import ImageObjectsRepository
from backend.repository.job_repository import JobRepository
from backend.services.helpers import create_parsed_bill, update_job, get_image_object

# Test UUIDs (replace with actual values in production)
TEST_USER_ID = UUID("00000000-0000-0000-0000-000000000002")

async def create_job_service(pdfs: list[dict], year: int, company_code: str) -> JobResponse:
    """
    Runs OCR pipeline on the provided PDF files.

    Returns: JobResponse containing the classification results
    """
    async with get_db_session() as db_session:
        job_repo = JobRepository(db_session)
        job_id = await job_repo.create_job(
            user_id=TEST_USER_ID,
            year=year,
            company_code=company_code
    )

    image_ids: List[Tuple[str, UUID]] = [] 
    failed_uploads: Dict[str, str] = {}
    for file in pdfs:
        upload_file_obj = file['file']
        file_size = file['size']
        file_name = upload_file_obj.filename
        try: 
            image_id = await create_image_object(
                upload_file_obj,
                job_id,
                file_name,
                file_size
            )
            image_ids.append((file_name, image_id))
        except Exception as e:
            # TODO: logging
            print(f"Failed to upload {file_name} for job {job_id}: {str(e)}")
            failed_uploads[file_name] = f"Failed to upload {file_name}"
    
    if not image_ids:
        await update_job(job_id=job_id, updates=Jobs(status=JobStatusEnum.FAILED))
        result = JobResponse(data={}, job_id=job_id, error=True, error_message="Failed to upload all PDFs")
    else:
        try:
            result = await process_job(image_ids, job_id)
            status = JobStatusEnum.COMPLETE if not result.error else JobStatusEnum.FAILED
            await update_job(job_id=job_id, updates=Jobs(status=status))

        except Exception as e:
            # TODO: logging
            print(f"Error occurred with job {job_id}: {str(e)}")
            await update_job(job_id=job_id, updates=Jobs(status=JobStatusEnum.FAILED))
            result = JobResponse(data={}, job_id=job_id, error=True, error_message="Error occurred while processing job")

    for file_name, error_message in failed_uploads.items():
            result.data[file_name] = ClassifyPdfResponse(
                error=True,
                error_message=error_message,
                retryable=True
            )
    return result

async def process_job(image_ids: List[Tuple[str, UUID]], job_id: UUID) -> JobResponse:
    """
    Process PDFs from Object Storage and creates worker process

    Returns: JobResponse containing the classification results

    Args:
        object_keys: List of (pdf_name, object_key) tuples
        job_id: The job ID
    """
    resp: Dict[str, ClassifyPdfResponse] = {}
    pdf_metadata: Dict[str, Tuple[UUID, bytes]] = {}

    async def fetch_pdf_metadata(pdf_name: str, image_id: UUID, s3_client) -> None:
        """
        Allows pdf data to be fetch concurrently

        Args:
            pdf_name - name of pdf to be fetched
            image_id - id of the related DB entry
            s3_client: aioboto3 client 
        """
        with BytesIO() as buffer:
            try:
                image_object = await get_image_object(image_id)
                if not image_object:
                    raise Exception(f"Image object not found for ID: {image_id}")

                await s3_client.download_fileobj(
                    Bucket="sdp13-test",
                    Key=image_object.object_key,
                    Fileobj=buffer
                )
                buffer.seek(0)

                async with lock:
                    pdf_metadata[pdf_name] = (image_id, buffer.getvalue())

            except Exception as e:
                async with lock:
                    resp[pdf_name] = ClassifyPdfResponse(
                        error=True, 
                        error_message=f"Failed to fetch {pdf_name}. Please try again: {str(e)}",
                        retryable=True
                    )

    # fetch pdf data concurrently
    async with get_s3_client() as s3_client: 
        await asyncio.gather(*(fetch_pdf_metadata(pdf_name, image_id, s3_client) for pdf_name, image_id in image_ids))

    if not pdf_metadata:
        return JobResponse(data=resp, job_id=job_id, error=True, error_message="Failed to upload PDFs. Please try again.")
    
    event_loop = asyncio.get_event_loop()
    results, create_bill_args = await event_loop.run_in_executor(_process_pool_executor, process_pdf_batch, job_id, pdf_metadata)
    resp.update(results)

    # run all DB writes concurrently
    tasks = [create_parsed_bill(*args) for args in create_bill_args]
    err = await asyncio.gather(*tasks, return_exceptions=True)
    for e in err:
        if isinstance(e, Exception):
            # TODO: Logging
            print(f"Failed to create parsed bill: {str(e)} for job {job_id}")


    all_failed = all(result.error for result in resp.values())
    return JobResponse(
        data=resp, 
        job_id=job_id, 
        error=all_failed, 
        error_message="Failed to process PDFs. Please try again." if all_failed else ""
    )

def process_pdf_batch(job_id: UUID, pdf_metadata: Dict[str, Tuple[UUID, bytes]]) -> Tuple[Dict[str, ClassifyPdfResponse], List[Tuple]]:
    resp: Dict[str, ClassifyPdfResponse] = {}
    create_bill_args: List[Tuple] = []

    for pdf_name, (image_id, pdf_buffer) in pdf_metadata.items():
        try:
            res = process_pdf(pdf_buffer)
            assert isinstance(res, dict), f"Expected dict from process_pdf, got {type(res)}"

            resp[pdf_name] = ClassifyPdfResponse(
                error=False,
                info=res
            )
        except Exception as e:
            resp[pdf_name] = ClassifyPdfResponse(
                error=True,
                error_message=f"Failed to process {pdf_name}: {str(e)}",
                retryable=True
            )

            create_bill_args.append(
                (
                    job_id,
                    image_id,
                    None,
                    None,
                    None,
                    BillStatusEnum.FAILED,
                    resp[pdf_name].error_message
                )
            )
            continue

        bills = resp[pdf_name].info
        for bill, classification in bills.items():
            bill_type = classification.bill_type.name.lower()
            page_start = classification.split[0]
            page_end = classification.split[1]

            create_bill_args.append(
                (
                    job_id,
                    image_id,
                    UtilityType(bill_type),
                    page_start,
                    page_end
                )
            )

    return resp, create_bill_args

async def create_image_object(file: UploadFile, job_id: UUID, file_name: str, file_size: int) -> UUID:
    """
    Upload file to S3 and create database record.
    If DB write fails, cleans up S3 object before propagating exception.
    
    Returns:
        Tuple[UUID, str]: The ID of the created image object and the S3 object key
    """
    object_key = f"{job_id}/{file_name}"
    file_content = await file.read()
    with BytesIO(file_content) as file_stream:
        async with get_s3_client() as s3_client:
            await s3_client.upload_fileobj(
                file_stream,
                Bucket="sdp13-test",
                Key=object_key,
                ExtraArgs={"ContentType": file.content_type}
            ) 

        try:
            async with get_db_session() as db_session:
                image_object_id = await ImageObjectsRepository(db_session).create_image_object(
                    job_id=job_id,
                    pdf_name=file_name,
                    size_bytes=file_size,
                    uploaded_by=TEST_USER_ID,  # TODO: replace with actual user ID
                    object_key=object_key,
                )
        except Exception as e:
            async with get_s3_client() as s3_client:
                await s3_client.delete_object(Bucket="sdp13-test", Key=object_key)
            raise Exception(f"Failed to create image object for {file_name}: {str(e)}")

    return image_object_id

async def retrieve_jobs_service(user_id: UUID, query_params: JobQueryParams) -> list[dict]:
    """
    Gets all Jobs pertaining to the user_id using JobRepository

    Args:
        - user_id: UUID of user
        - query_params: Contains all query params for filtering and sorting Jobs table

    Returns:
        - list[dict]: A list of all Jobs created by user
    """
    async with get_db_session() as db_session:
        job_repo = JobRepository(db_session)
        jobs = await job_repo.get_jobs(user_id,query_params)
        return [
            {
                "job_id": job.id,
                "year": job.year,
                "company_code": job.company_code,
                "status": job.status,
                "created_at": job.created_at,
                "updated_at": job.updated_at
            } for job in jobs
        ]
