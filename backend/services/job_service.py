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

# Test UUIDs (replace with actual values in production)
TEST_JOB_ID = UUID("00000000-0000-0000-0000-000000000001")
TEST_USER_ID = UUID("00000000-0000-0000-0000-000000000002")

async def run_ocr_pipeline(pdfs: list[UploadFile], job_id: UUID = TEST_JOB_ID) -> JobResponse:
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
            # TODO: could expose information?
            failed_uploads[file_name] = f"Failed to upload: {str(e)}"
    
    if not object_keys:
        return JobResponse(
            data=None, 
            error=True, 
            error_message=f"All files failed to upload. Failures: {failed_uploads}"
        )

    # Run OCR (cpu intensive) in a child process to unblock the event loop
    event_loop = asyncio.get_event_loop()
    result = await event_loop.run_in_executor(
        _process_pool_executor, 
        create_job_service, 
        object_keys, 
        job_id
    )
    
    if failed_uploads:
        if result.data is None:
            result.data = {}
        for file_name, error_msg in failed_uploads.items():
            result.data[file_name] = ClassifyPdfResponse(error=True, error_message=error_msg)

    return result

def create_job_service(object_keys: List[Tuple[str, str]], job_id: UUID = TEST_JOB_ID) -> JobResponse:
    """
    Process PDFs from S3. This runs in a worker process.
    
    Args:
        object_keys: List of (pdf_name, object_key) tuples
        job_id: The job ID
    """
    # Re create the S3 client in the worker process as globals arent shared
    worker_s3_client = boto3.client(
        "s3",
        endpoint_url=os.getenv("MINIO_ENDPOINT"),
        region_name="us-east-1",
        aws_access_key_id=os.getenv("MINIO_ACCESS_KEY"),
        aws_secret_access_key=os.getenv("MINIO_SECRET_KEY")
    )
    
    resp: Dict[str, ClassifyPdfResponse] = {}

    for pdf_name, object_key in object_keys:
        try:
            # Download file from S3 directly to memory
            buffer = BytesIO()
            
            worker_s3_client.download_fileobj(
                Bucket="sdp13-test",
                Key=object_key,
                Fileobj=buffer
            )
            buffer.seek(0)  # Reset position for PyMuPDF to read from start

            res = process_file_from_bytes(buffer, pdf_name)
            resp[pdf_name] = res
            
        except Exception as e:
            resp[pdf_name] = ClassifyPdfResponse(
                error=True, 
                error_message=f"Failed to process {pdf_name}: {str(e)}"
            )

    return JobResponse(data=resp, job_id=job_id, error=False)

def process_file_from_bytes(pdf_source: BytesIO, pdf_name: str) -> ClassifyPdfResponse:
    """Process a PDF from bytes without writing to disk."""
    try:
        res = process_pdf(pdf_source)
        
        assert isinstance(res, dict), "Expected dict from process_pdf when pages=None"
        return ClassifyPdfResponse(error=False, info=res)
    except Exception as e:
        # TODO: cleanup on failure (S3 and DB?)
        return ClassifyPdfResponse(error=True, error_message=f"Processing failed for {pdf_name}: {str(e)}")


async def create_image_object(file: UploadFile, job_id: UUID, file_name: str, file_size: int) -> str:
    """
    Upload file to S3 and create database record.
    If DB write fails, cleans up S3 object before propagating exception.
    
    Returns:
        object_key: The S3 object key where the file was uploaded
        
    Raises:
        Exception: If upload or DB write fails
    """
    object_key = f"{job_id}/{file_name}"

    file_content = await file.read()
    file_stream = BytesIO(file_content)

    # Upload to S3
    s3_client.upload_fileobj(
        file_stream,
        Bucket="sdp13-test",
        Key=object_key,
        ExtraArgs={"ContentType": file.content_type}
    )

    # Write to DB - if this fails, cleanup S3
    try:
        async with get_db_session() as db_session:
            db_result = await ImageObjectsRepository(db_session).createImageObject(
                job_id=job_id,
                pdf_name=file_name,
                size_bytes=file_size,
                uploaded_by=TEST_USER_ID,  # TODO: replace with actual user ID
                object_key=object_key,
                checksum="test"  # TODO: replace with actual checksum
            )
            
            if db_result is None:
                raise Exception("Database write returned None")
            
    except Exception as db_error:
        try:
            s3_client.delete_object(Bucket="sdp13-test", Key=object_key)
        except Exception as cleanup_error:
            # Log cleanup failure but don't mask DB error
            print(f"Failed to cleanup S3 object {object_key}: {cleanup_error}")
        raise db_error

    return object_key
