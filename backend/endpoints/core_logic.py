import os
from pathlib import Path
from typing import Dict
import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, UploadFile, HTTPException, Header
from fastapi.responses import FileResponse, Response

from backend.services.parse_service import multithread
from backend.services.job_service import run_ocr_pipeline
from backend.services.filter_serice import start_filtering
from backend.endpoints.schemas import JobResponse, ParseBillResponse, ParsedBillRequest, FilterBillRequest, FilterBillResponse
from backend.core.config import DIRECTORY, _process_pool_executor, MAX_PDF_SIZE, MAX_UPLOAD_LIMIT

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    yield
    # Shutdown
    _process_pool_executor.shutdown(wait=True)

app = FastAPI(lifespan=lifespan)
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

    # Do some guard checking first
    if len(files) > MAX_UPLOAD_LIMIT:
        raise HTTPException(status_code=400, detail = f"Upload limit of {MAX_UPLOAD_LIMIT} reached")
    for file in files:
        if file.size > MAX_PDF_SIZE:
            raise HTTPException(status_code=413, detail = f"{file.filename} exceeded Max pdf size of {MAX_PDF_SIZE}")

    try:
        res = await asyncio.create_task(run_ocr_pipeline(files))
        return res
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    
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

@app.post("/filter", response_model = FilterBillResponse, status_code=207)
async def filter_bills(parsed_bills: FilterBillRequest, idempotency_key: str = Header(alias="Idempotency-Key")):
    """
    Args:
    - parsed_bills (FilterBillRequest): Request contaning all parsed bills with no errors
    
    Returns:
    - FilteredBillResponse: Response containing filtered parsed data 

    TODO:
    - add idempotency key handling (same as above to handle duplicate requests)
    """

    if not idempotency_key:
        raise HTTPException(status_code=400, detail="Idempotency-Key header is required")

    async with lock:
        if idempotency_key not in idempotency_map:
            # Convert Pydantic model to dict for the filtering function
            task = asyncio.create_task(start_filtering(parsed_bills.model_dump()))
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
  