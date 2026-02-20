import os
from pathlib import Path
from typing import Dict
import asyncio

from fastapi import UploadFile, HTTPException, Header
from fastapi.responses import FileResponse, Response

from backend.services.parse_service import multithread
from backend.services.job_service import create_job_service
from backend.endpoints.schemas import JobResponse, ParseBillResponse, ParsedBillRequest
from backend.endpoints.server import app

lock = asyncio.Lock()
idempotency_map: Dict[str, asyncio.Task] = {}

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
        res = await create_job_service(files)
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
            