import asyncio
from uuid import UUID
from typing import Dict, List, Annotated

from fastapi import UploadFile, HTTPException, Header, Form, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from backend.endpoints.server import app, lock, MAX_PDF_SIZE, MAX_UPLOAD_LIMIT, request_db_session
from backend.services.parse_service import ParseService
from backend.services.job_service import JobService
from backend.services.bill_service import BillService
from backend.endpoints.schemas import JobResponse, ParseBillsRequest, ParseBillsResponse, ConfirmedBillInfo, FilterBillRequest, FilterBillResponse
from backend.services.filter_service import FilterService

idempotency_map: Dict[str, asyncio.Task] = {}

@app.post("/job", response_model=JobResponse, status_code=207)
async def create_job(
    session: Annotated[AsyncSession, Depends(request_db_session)], 
    files: list[UploadFile], 
    company_code: Annotated[str, Form()], 
    year: Annotated[int, Form()]
) -> JobResponse:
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
        res = await JobService(session).create_job_service(files, year, company_code)
        return res
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/parse/{job_id}", response_model=ParseBillsResponse, status_code=207)
async def parse_bills(
    session: Annotated[AsyncSession, Depends(request_db_session)], 
    job_id: UUID, 
    req: List[ParseBillsRequest], 
    idempotency_key: Annotated[str, Header(alias="Idempotency-Key")]
) -> ParseBillsResponse:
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
            parse_service = ParseService(session)
            task = asyncio.create_task(parse_service.parse(job_id=job_id, parse_requests=req))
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


@app.post("/filter", response_model = FilterBillResponse, status_code=200)
def filter_bills(parsed_bills: FilterBillRequest) -> FilterBillResponse:
    """
    Args:
    - parsed_bills (FilterBillRequest): Request contaning all parsed bills with no errors
    
    Returns:
    - FilterBillResponse: Response containing filtered parsed data 
    """
    try:
        return FilterService().start_filtering(parsed_bills.model_dump())
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# TODO: should this be a generic confirm endpoint? (for both parse and classify steps)
@app.patch("/jobs/{job_id}/bills/confirm", status_code=200)
async def confirm_bills(
    session: Annotated[AsyncSession, Depends(request_db_session)],
    job_id: UUID,
    req: List[ConfirmedBillInfo]):
    """
    Confirm the classification(s) of the parsed bill(s). 
    Request contains each parsed bill's ID and its confirmed classification.
    """
    try:
        res = await BillService(session).confirm_bills_service(job_id, req)
        return res
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
