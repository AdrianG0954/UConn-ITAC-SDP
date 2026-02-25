import asyncio
from uuid import UUID
from typing import Dict, List, Annotated

from fastapi import UploadFile, HTTPException, Header, Form, Query
from fastapi.responses import Response

from backend.endpoints.server import app
from backend.services.parse_service import parse_service
from backend.services.job_service import create_job_service, retrieve_jobs_service
from backend.services.filter_service import start_filtering
from backend.services.bill_service import confirm_bills_service, retrieve_bills_service, retrieve_bill_service
from backend.services.image_sevice import retrieve_image_service
from backend.endpoints.schemas import (JobResponse, ParseBillsRequest, ParseBillsResponse, ConfirmedBillInfo, 
                                       FilterBillRequest, FilterBillResponse, JobQueryParams, GetJobsResponse,
                                       GetBillsResponse, GetBillResponse)
from backend.services.filter_service import start_filtering
from backend.config import MAX_PDF_SIZE, MAX_UPLOAD_LIMIT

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
        res = await create_job_service(file_metadata, year, company_code)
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
        jobs = await retrieve_jobs_service(user_id, query_params)
        return jobs
    except ValueError as ve:
        raise HTTPException(status_code=404, detail= str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail= str(e))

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


@app.get("/bills/{job_id}", status_code=200)
async def get_bills(job_id: UUID) -> GetBillsResponse:
    """
    Args:
    - job_id (UUID): Specific Job UUID 

    Returns:
    - GetBillsResponse: A list of all bill ids grouped by image_id
    """
    try:
        parsed_bill_ids_and_statuses = await retrieve_bills_service(job_id)
        return parsed_bill_ids_and_statuses
    except ValueError as ve:
        raise HTTPException(status_code=404, detail= str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail= str(e))

@app.get("/bill/{bill_id}", status_code=200)
async def get_bill(bill_id: UUID) -> GetBillResponse:
    """
    Args:
    - bill_id (UUID): Specific Job UUID 

    Returns:
    - GetBillResponse: Grabs page_start, page_end, error_message, and parsed_bill column values for the specific bill
    """
    try:
        bill = await retrieve_bill_service(bill_id)
        return bill
    except ValueError as ve:
        raise HTTPException(status_code=404, detail= str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail= str(e))

@app.get("/image/{image_id}", status_code=200)
async def get_image(image_id: UUID) -> Response:
    """
    Args:
    - image_id (UUID): Specific image id
    
    Returns
    - Response: The pdf in bytes and the pdf name as a custom header
    """
    try:
        pdf_name, pdf = await retrieve_image_service(image_id)
        headers = {"X-Pdf-Name": pdf_name}

        return Response(pdf, media_type="application/pdf", headers=headers)
    except ValueError as ve:
        raise HTTPException(status_code=404, detail= str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
