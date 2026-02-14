import os
import asyncio
from typing import Dict, List, Tuple
from uuid import uuid4, UUID
from io import BytesIO

import boto3
from fastapi import UploadFile
from pathlib import Path

from backend.core.bill_parser import process_pdf
from backend.endpoints.schemas import JobResponse, ClassifyPdfResponse
from backend.config import _process_pool_executor, s3_client
from backend.repository.config import get_db_session
from backend.repository.image_objects_repository import ImageObjectsRepository
from backend.repository.query_objects.fetch_jobs_from_user import FetchJobsFromUser
from backend.db_models.jobs import Jobs, JobStatusEnum
from backend.repository.job_repository import JobRepository

# Test UUIDs (replace with actual values in production)
TEST_USER_ID = UUID("00000000-0000-0000-0000-000000000002")

async def run_ocr_pipeline(pdfs: list[UploadFile]) -> JobResponse:
    """
    Runs OCR pipeline on the provided PDF files.

    Returns: JobResponse containing the classification results
    """
    try:
        async with get_db_session() as db_session:
            job_repo = JobRepository(db_session)
            job_id = await job_repo.createJob(
                user_id=TEST_USER_ID,
                year=2026,
                company_code="TEST_COMPANY"
            )
    except Exception as e:
        # TODO: logging
        print(f"Job creation failed: {e}")

        return JobResponse(
            data={},
            error=True,
            error_message="Failed to create job. Please try again"
        )
    
    object_keys: List[Tuple[str, str]] = []  # List of (pdf_name, object_key)
    failed_uploads: Dict[str, str] = {}  # Track upload failures
    for file in pdfs:
        # To be handled in the API layer
        file_name = Path(file.filename).name if file.filename else f"unknown{uuid4()}"
        file_size = file.size if file.size is not None else 0
        if not file_name.lower().endswith('.pdf') or file.content_type != "application/pdf":
            failed_uploads[file_name] = f"Invalid file type for {file_name}"
            continue
        
        try: 
            object_key = await create_image_object(
                file,
                job_id,
                file_name,
                file_size
            )
            object_keys.append((file_name, object_key))
        except Exception as e:
            # TODO: logging
            print(e)
            failed_uploads[file_name] = f"Failed to upload {file_name}"

    if not object_keys:
        # await updateJob(job_id=job_id, updates=Jobs(status=JobStatusEnum.FAILED))
        # TODO: Do we want to delete or update job? 
        # if we update, we need to implement a retry api
        async with get_db_session() as db_session:
            job_repo = JobRepository(db_session)
            await job_repo.deleteJob(job_id)
        return JobResponse(data={}, error=True, error_message="PDFs could not be uploaded")

    try:
        # Use ProcessPoolExecutor for parallel processing with isolation
        event_loop = asyncio.get_event_loop()
        result = await event_loop.run_in_executor(_process_pool_executor, create_job_service, object_keys, job_id)
        await updateJob(job_id=job_id, updates=Jobs(status=JobStatusEnum.COMPLETE))
    except Exception as e:
        # TODO: logging
        print(f"Error occurred in worker process: {str(e)}")
        await updateJob(job_id=job_id, updates=Jobs(status=JobStatusEnum.FAILED))
        result = JobResponse(data={}, job_id=job_id, error=True, error_message="Failed to process PDFs.")

    if failed_uploads:
        for file_name, error_msg in failed_uploads.items():
            result.data[file_name] = ClassifyPdfResponse(error=True, error_message=error_msg, retryable=True)

    return result

def create_job_service(object_keys: List[Tuple[str, str]], job_id: UUID) -> JobResponse:
    """
    Process PDFs from Object Storage. This runs in a worker process.

    Returns: JobResponse containing the classification results

    Args:
        object_keys: List of (pdf_name, object_key) tuples
        job_id: The job ID
    """
    # Recreate the S3 client in the worker process as globals aren't shared across processes
    worker_s3_client = boto3.client(
        "s3",
        endpoint_url=os.getenv("MINIO_ENDPOINT"),
        region_name="us-east-1",
        aws_access_key_id=os.getenv("MINIO_ACCESS_KEY"),
        aws_secret_access_key=os.getenv("MINIO_SECRET_KEY")
    )

    resp: Dict[str, ClassifyPdfResponse] = {}
    for pdf_name, object_key in object_keys:
        buffer = BytesIO()
        try:
            worker_s3_client.download_fileobj(
                Bucket="sdp13-test",
                Key=object_key,
                Fileobj=buffer
            )
            buffer.seek(0)  # Reset position for PyMuPDF to read from start

            res: ClassifyPdfResponse = process_file_from_bytes(buffer, pdf_name)
            resp[pdf_name] = res
            
        except Exception as e:
            resp[pdf_name] = ClassifyPdfResponse(
                error=True, 
                error_message=f"Failed to process {pdf_name}: {str(e)}",
                retryable=True
            )
        finally:
            buffer.close()

    return JobResponse(data=resp, job_id=job_id)

def process_file_from_bytes(pdf_source: BytesIO, pdf_name: str) -> ClassifyPdfResponse:
    """Process a PDF from bytes without writing to disk."""
    try:
        res = process_pdf(pdf_source)
        
        assert isinstance(res, dict), "Expected dict from process_pdf when pages=None"
        return ClassifyPdfResponse(info=res)
    except Exception as e:
        # universal retry for now
        return ClassifyPdfResponse(
            error=True,
            error_message=f"Processing failed for {pdf_name}: {str(e)}",
            retryable=True
        )


async def create_image_object(file: UploadFile, job_id: UUID, file_name: str, file_size: int) -> str:
    """
    Upload file to S3 and create database record.
    If DB write fails, cleans up S3 object before propagating exception.
    
    Returns:
        object_key: The S3 object key where the file was uploaded (needed for downstream processing)
        
    Raises:
        Exception: If upload or DB write fails
    """
    object_key = f"{job_id}/{file_name}"

    file_content = await file.read()
    file_stream = BytesIO(file_content)

    try:
        s3_client.upload_fileobj(
            file_stream,
            Bucket="sdp13-test",
            Key=object_key,
            ExtraArgs={"ContentType": file.content_type}
        ) 
    except Exception as e:
        raise Exception(f"Failed to upload {file_name} to Object Storage: {str(e)}")

    try:
        async with get_db_session() as db_session:
            await ImageObjectsRepository(db_session).createImageObject(
                job_id=job_id,
                pdf_name=file_name,
                size_bytes=file_size,
                uploaded_by=TEST_USER_ID,  # TODO: replace with actual user ID
                object_key=object_key,
                checksum="test"  # TODO: replace with actual checksum
            )
    except Exception as e:
        try:
            s3_client.delete_object(Bucket="sdp13-test", Key=object_key)
        except Exception as cleanup_error:
            # TODO: Logging
            print(f"Failed to cleanup S3 object {object_key}: {cleanup_error}")
        
        raise Exception(f"Failed to create image object for {file_name}: {str(e)}")
    finally:
        file_stream.close()

    return object_key

async def updateJob(job_id: UUID, updates: Jobs) -> None:
    """
    Updates existing job using JobRepository.
    """
    async with get_db_session() as db_session:
        await JobRepository(db_session).updateJob(job_id, updates)

async def getJobs(user_id: UUID) -> list[dict]:
    """
    Gets all Jobs pertaining to the user_id using FetchJobsFromUser.

    Args:
        - user_id: UUID of user

    Returns:
        - jobs: list of all Jobs created by user
    """
    async with get_db_session() as db_session:
        jobs = await FetchJobsFromUser(user_id, db_session).fetch()
        return jobs 
