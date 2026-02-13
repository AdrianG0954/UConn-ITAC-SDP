import os
from pathlib import Path
from typing import Dict
import asyncio

from fastapi import UploadFile, HTTPException, Header
from fastapi.responses import FileResponse, Response

from backend.services.parse_service import multithread
from backend.services.job_service import run_ocr_pipeline, getJobs
from backend.endpoints.schemas import JobResponse, ParseBillResponse, ParsedBillRequest
from backend.config import DIRECTORY
from backend.endpoints.server import app

# TODO Delete after Users and helper functions are implemented
from backend.db_models.users import Users
from backend.repository.config import get_db_session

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
    try:
        res = await run_ocr_pipeline(files)
        return res
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/jobs/{user_id}", status_code=200)
async def get_jobs(user_id: UUID):
    """
    Args:
    - user_id (UUID): user's id assocated with the job
    - db_session (async_sessionmaker): Db session to connect to postgresql database
    
    Returns:
    - ParseBillResponse: Response containing parsed data or error message. 

    TODO:
    - Implement error handling
    """

    # validate user here so we can raise 404 exception 
    # Validate user    
    async with get_db_session() as db_session:
        user = await db_session.get(Users, user_id)
    if not user:
        raise HTTPException(status_code=404, detail= "User does not exist")
    
    try:
        jobs = await getJobs(user_id)
        return jobs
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
  