import os
from pathlib import Path
from typing import Dict, Annotated
import asyncio

from fastapi import UploadFile, HTTPException, Header, Query
from fastapi.responses import FileResponse, Response

from backend.services.parse_service import multithread, retrieve_parsed_bill_statuses
from backend.services.job_service import create_job_service, retrieve_jobs
from backend.services.filter_service import start_filtering
from backend.endpoints.schemas import (JobResponse, ParseBillResponse, ParsedBillRequest, FilterBillRequest, FilterBillResponse,
                                       JobQueryParams, GetJobsResponse, GetJobBillStatusesResponse)
from backend.config import DIRECTORY, _process_pool_executor, MAX_PDF_SIZE, MAX_UPLOAD_LIMIT
from backend.endpoints.server import app

from uuid import UUID

lock = asyncio.Lock()
idempotency_map: Dict[str, asyncio.Task] = {}

@app.get("/pdf/{pdf_name}")
def get_pdf(pdf_name: str):
    """
    retrieves a pdf from mock object storage (local directory)
    TODO:
    - replace with real object storage retrieval
    """
    file_path = Path(os.path.join(DIRECTORY, pdf_name))
    if file_path.exists():
        return FileResponse(path=file_path, filename=pdf_name, media_type='application/pdf', status_code=200)
    raise HTTPException(status_code=404, detail=f"File {pdf_name} not found")

@app.post("/job", response_model=JobResponse, status_code=207)
async def create_job(files: list[UploadFile]) -> JobResponse:
    """
    responsible for creating a new job upon pdfs being uploaded.
    We are not yet storing any job info; that is after LLM parsing.

    Returns:
    - each name of the uploaded pdf (as key)
    - value containing proposed page splits for that pdf and billtype for each split
    """
    file_metadata = []
    # Check upload count doesn't exceed MAX_UPLOAD_LIMIT
    if len(files) > MAX_UPLOAD_LIMIT:
        raise HTTPException(status_code=400, detail = f"Upload limit of {MAX_UPLOAD_LIMIT} reached")
    # Traverse files for some more guarding
    filename_set = set()
    for file in files:
        # Check to make sure a pdf was uploaded
        if file.content_type != "application/pdf":
            raise HTTPException(status_code=415, detail = f"Invalid file type for {file.filename}")
        # Check for duplicates
        normalized_name = file.filename.lower()
        if normalized_name in filename_set:
            raise HTTPException(status_code=422, detail = "Found duplicate pdf file")
        filename_set.add(normalized_name)
        # Check to make sure file has a name
        if not file.filename:
            raise HTTPException(status_code=422, detail=f"No filename is provided")
        # Check file size doesn't exceed MAX_PDF_SIZE
        file.file.seek(0,2)
        size = file.file.tell()
        if size > MAX_PDF_SIZE:
            raise HTTPException(status_code=413, detail="File too large")
        await file.seek(0)
        
        file_metadata.append({"file": file,
                              "size": size}
                            )

    try:
        res = await asyncio.create_task(create_job_service(file_metadata))
        return res
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/jobs/{user_id}", status_code=200)
async def get_jobs(user_id: UUID, query_params: Annotated[JobQueryParams, Query()]) -> list[GetJobsResponse]:
    """
    Args:
    - user_id (UUID): user's UUID assocated with the job
    - query_params (JobQueryParams): Contains all query params for filtering and sorting Jobs table

    Returns:
    - list[GetJobsResponse]: A list of all Jobs created by user
    """
    try:
        jobs = await retrieve_jobs(user_id, query_params)
        return jobs
    except Exception as e:
        raise HTTPException(status_code=500, detail= str(e))
    
@app.get("/parsed-bills-statuses/{job_id}", status_code=200)
async def get_parsed_bill_statuses(job_id: UUID) -> list[GetJobBillStatusesResponse]:
    """
    Args:
    - job_id (UUID): Specific Job UUID 

    Returns:
    - list[GetJobBillStatusesResponse]: A list of all bill ids and their statuses
    """
    try:
        parsed_bill_ids_and_statuses = await retrieve_parsed_bill_statuses(job_id)
        return parsed_bill_ids_and_statuses
    except Exception as e:
        raise HTTPException(status_code=500, detail= str(e))

@app.post("/parse", response_model=ParseBillResponse, status_code=207)
async def parse_bills(req: ParsedBillRequest, idempotency_key: str = Header(alias="Idempotency-Key")) -> ParseBillResponse:
    """
    Args:
    - req (ParsedBillRequest): Request containing files to be parsed.
    
    Returns:
    - ParseBillResponse: Response containing parsed data or error message. 

    TODO:
    - add idempotency key handling (same as above to handle duplicate requests)
    """
    if not idempotency_key:
        raise HTTPException(status_code=400, detail="Idempotency-Key header is required")

    async with lock:
        if idempotency_key not in idempotency_map:
            # Convert Pydantic model to dict for the multithread function
            task = asyncio.create_task(multithread(req.model_dump()))
            idempotency_map[idempotency_key] = task
    try:
        res = await idempotency_map[idempotency_key]
        return res
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        async with lock:
            idempotency_map.pop(idempotency_key, None)

@app.post("/filter", response_model = FilterBillResponse, status_code=200)
def filter_bills(parsed_bills: FilterBillRequest):
    """
    Args:
    - parsed_bills (FilterBillRequest): Request contaning all parsed bills with no errors
    
    Returns:
    - FilterBillResponse: Response containing filtered parsed data 
    """
    try:
        return start_filtering(parsed_bills.model_dump())
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/pdf/{pdf_name}")
def delete_pdf(pdf_name: str):
    """
    deletes a pdf from mock object storage (local directory for now)

    TODO:
    - replace with real object storage deletion
    """
    file_path = Path(DIRECTORY) / pdf_name
    if file_path.exists():
        file_path.unlink()
    
    return Response(status_code=204)
  