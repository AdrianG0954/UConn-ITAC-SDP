import asyncio
from uuid import UUID
from typing import Dict, List, Annotated

from fastapi import UploadFile, HTTPException, Header, Form

from backend.endpoints.server import app
from backend.services.parse_service import parse_service
from backend.services.job_service import create_job_service
from backend.services.bill_service import confirm_bills_service
from backend.endpoints.schemas import JobResponse, ParseBillsRequest, ParseBillsResponse, ConfirmedBillInfo

lock = asyncio.Lock()
idempotency_map: Dict[str, asyncio.Task] = {}

@app.post("/job", response_model=JobResponse, status_code=207)
async def create_job(files: list[UploadFile], company_code: Annotated[str, Form()], year: Annotated[int, Form()]) -> JobResponse:
    """
    responsible for creating a new job upon pdfs being uploaded.
    We are not yet storing any job info; that is after LLM parsing.

    Returns:
    - each name of the uploaded pdf (as key)
    - value containing proposed page splits for that pdf and billtype for each split
    """
    try:
        res = await create_job_service(files, year, company_code)
        return res
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/parse/{job_id}", response_model=ParseBillsResponse, status_code=207)
async def parse_bills(job_id: UUID, req: List[ParseBillsRequest], idempotency_key: Annotated[str, Header(alias="Idempotency-Key")]) -> ParseBillsResponse:
    """
    Args:
    - req (ParsedBillRequest): Request containing the PDF name and the IDs of the parsed bills to process for that PDF.
    
    Returns:
    - ParseBillResponse: Response containing parsed data or error message. 

    TODO:
    - check edge cases 
        - pdf name but no IDs
        - no pdf name but IDs
        - fake IDs
    """
    if not idempotency_key:
        raise HTTPException(status_code=400, detail="Idempotency-Key header is required")

    async with lock:
        if idempotency_key not in idempotency_map:
            task = asyncio.create_task(parse_service(job_id=job_id, jobs=req))
            idempotency_map[idempotency_key] = task
    try:
        res = await idempotency_map[idempotency_key]
        return res
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        async with lock:
            idempotency_map.pop(idempotency_key, None)

@app.patch("/bills/confirm", status_code=200)
async def confirm_bills(req: List[ConfirmedBillInfo]):
    """
    Confirm the classification(s) of the parsed bill(s). 
    Request contains each parsed bill's ID and its confirmed classification.
    """
    try:
        res = await confirm_bills_service(req)
        return res
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
