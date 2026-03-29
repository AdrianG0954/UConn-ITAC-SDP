from uuid import UUID
from typing import List, Annotated

from fastapi import UploadFile, HTTPException, Header, Form, Depends, Query
from fastapi.responses import JSONResponse, Response
from sqlalchemy.ext.asyncio import AsyncSession

import backend.endpoints.server as endpoint_server
from backend.endpoints.server import (
    app, MAX_PDF_SIZE, MAX_UPLOAD_LIMIT,
    PARSE_IDEMPOTENCY_REDIS_PREFIX, request_db_session,
    CLASSIFY_IDEMPOTENCY_REDIS_PREFIX, IDEMPOTENCY_LOCK_TTL_SEC, IDEMPOTENCY_RESULT_TTL_SEC,
)
from backend.services.parse_service import ParseService
from backend.services.job_service import JobService
from backend.services.bill_service import BillService
from backend.services.image_service import ImageService
from backend.services.filter_service import FilterService
from backend.endpoints.schemas import (
    JobResponse, ParseBillsRequest, ParseBillsResponse, ConfirmClassifiedBillRequest,
    ConfirmParsedBillRequest, FilterBillRequest, FilterBillResponse, GetJobsQueryParams,
    GetJobsResponse, GetBillsResponse, GetBillResponse, AddBillRequest, RetryJobResponse,
)


@app.get("/health", status_code=200)
async def health_check():
    """
    Simple Health check endpoint
    """
    return JSONResponse(content={"status": "ok"}, status_code=200)

@app.post("/jobs", status_code=207, response_model=JobResponse, response_model_exclude_none=True)
async def create_job(
    session: Annotated[AsyncSession, Depends(request_db_session)], 
    files: list[UploadFile], 
    name: Annotated[str, Form()], 
    company_code: Annotated[str, Form()], 
    year: Annotated[int, Form()],
    idempotency_key: Annotated[str, Header(alias="Idempotency-Key")]
) -> JobResponse:
    """
    Create a job from uploaded PDFs and return per-PDF classification splits/types.

    Idempotency-Key: concurrent duplicates get 409 while work is in flight. After success, the
    same key replays the cached JobResponse until that cache entry expires. Same key
    with a different payload is not detected (client must use a fresh key per logical upload).
    """
    if not idempotency_key:
        raise HTTPException(status_code=400, detail="Idempotency-Key header is required")

    file_metadata = []
    # Check upload count doesn't exceed MAX_UPLOAD_LIMIT
    if len(files) > MAX_UPLOAD_LIMIT:
        raise HTTPException(status_code=400, detail = f"Upload limit of {MAX_UPLOAD_LIMIT} reached")
    # Traverse files for some more guarding
    filename_set = set()
    for file in files:  
        # Check to make sure file has a name
        if not file.filename:
            raise HTTPException(status_code=422, detail=f"No filename is provided")

        normalized_name = file.filename.lower()

         # Check to make sure a pdf was uploaded
        if file.content_type != "application/pdf":
            raise HTTPException(status_code=415, detail = f"Invalid file type for {normalized_name}")
        
        # Check for duplicates
        if normalized_name in filename_set:
            raise HTTPException(status_code=422, detail = "Found duplicate pdf file")
        filename_set.add(normalized_name)
        
        # Check file size doesn't exceed MAX_PDF_SIZE
        file.file.seek(0,2)
        size = file.file.tell()
        if size > MAX_PDF_SIZE:
            raise HTTPException(status_code=413, detail=f"File: {normalized_name} is too large. Maximum size is {MAX_PDF_SIZE} bytes.")
        file.file.seek(0)
        
        file_metadata.append(
            {
                "file": file,
                "size": size,
            }
        )

    redis_key = f"{CLASSIFY_IDEMPOTENCY_REDIS_PREFIX}{idempotency_key}"
    is_set = await endpoint_server.redis_client.set(
        redis_key,
        "in_progress",
        nx=True,
        ex=IDEMPOTENCY_LOCK_TTL_SEC,
    )
    if not is_set:
        present = await endpoint_server.redis_client.get(redis_key)
        if present and present != "in_progress":
            return JobResponse.model_validate_json(present)
        raise HTTPException(status_code=409, detail="A create-job request with this Idempotency-Key is already in progress.")

    try:
        res = await JobService(session).create_job_service(file_metadata, name, year, company_code)
        if not res.error:
            await endpoint_server.redis_client.set(
                redis_key,
                res.model_dump_json(),
                ex=IDEMPOTENCY_RESULT_TTL_SEC,
            )
        return res
    except Exception as e:
        await endpoint_server.redis_client.delete(redis_key)
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/jobs/{job_id}/classification/retry", status_code=200, response_model=RetryJobResponse, response_model_exclude_none=True)
async def retry_classification(
    session: Annotated[AsyncSession, Depends(request_db_session)],
    job_id: UUID,
    req: List[UUID]
) -> RetryJobResponse:
    """
    Retry the classification of the bills for a specific job.
    """
    # remove duplicates
    req = list(set(req))
    if not req:
        raise HTTPException(status_code=400, detail="Request body must contain a non-empty list of unique image IDs.")

    try:
        return await JobService(session).retry_classification(req, job_id)
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/jobs/{user_id}", status_code=200)
async def get_jobs(
    session: Annotated[AsyncSession, Depends(request_db_session)],
    user_id: UUID,
    query_params: Annotated[GetJobsQueryParams, Query()]
) -> list[GetJobsResponse]:
    """
    Get all jobs for a specific user.
    """
    try:
        jobs = await JobService(session).retrieve_jobs_service(user_id, query_params)
        return jobs
    except ValueError as ve:
        raise HTTPException(status_code=404, detail= str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail= str(e))

@app.delete("/jobs/{job_id}", status_code=204)
async def delete_job(session: Annotated[AsyncSession, Depends(request_db_session)], job_id: UUID) -> None:
    """
    Deletes a job and clears any associated data.
    """
    try:
        await JobService(session).delete_job(job_id)
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) 

@app.post("/jobs/{job_id}/parse", status_code=207, response_model=ParseBillsResponse, response_model_exclude_none=True)
async def parse_bills(
    session: Annotated[AsyncSession, Depends(request_db_session)], 
    job_id: UUID, 
    req: List[ParseBillsRequest], 
    idempotency_key: Annotated[str, Header(alias="Idempotency-Key")]
) -> ParseBillsResponse:
    """
    Parses the bills for a specific job.

    Idempotency-Key prevents overlapping parses for the same key only. It does not cache
    the response: after this request finishes, the same key may be sent again to run parse again.
    """
    if not idempotency_key:
        raise HTTPException(status_code=400, detail="Idempotency-Key header is required")

    redis_key = f"{PARSE_IDEMPOTENCY_REDIS_PREFIX}{idempotency_key}"
    # expire in 24 hours keys are orphaned 
    is_set = await endpoint_server.redis_client.set(
        name=redis_key, value="in_progress", nx=True, ex=IDEMPOTENCY_LOCK_TTL_SEC
    )
    if not is_set:
        raise HTTPException(
            status_code=409,
            detail="A parse request with this Idempotency-Key is already in progress.",
        )

    try:
        res = await ParseService(session).parse(job_id=job_id, parse_requests=req)
        return res
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        await endpoint_server.redis_client.delete(redis_key)

@app.post("/filter", status_code=200, response_model=FilterBillResponse, response_model_exclude_none=True)
def filter_bills(parsed_bills: FilterBillRequest) -> FilterBillResponse:
    """
    Filter the bills for a specific job.
    """
    try:
        return FilterService().start_filtering(parsed_bills.model_dump())
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.patch("/jobs/{job_id}/bills/confirm-classification", status_code=204)
async def confirm_bills(
    session: Annotated[AsyncSession, Depends(request_db_session)],
    job_id: UUID,
    req: List[ConfirmClassifiedBillRequest]
) -> None:
    """
    Confirm the classification(s) of the parsed bill(s). 
    Request contains each parsed bill's ID and its confirmed classification.
    """
    try:
        await BillService(session).confirm_bills_service(job_id, req)
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.patch("/jobs/{job_id}/bills/confirm-parse", status_code=204)
async def confirm_parsed_bills(
    session: Annotated[AsyncSession, Depends(request_db_session)],
    job_id: UUID,
    req: List[ConfirmParsedBillRequest]
) -> None:
    """
    Confirm the parsed data of the bill(s). 
    Request contains each bill's ID and its confirmed parsed_bill data.
    """
    try:
        await BillService(session).confirm_bills_service(job_id, req)
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/jobs/{job_id}/bills", status_code=200, response_model=GetBillsResponse, response_model_exclude_none=True)
async def get_bills(session: Annotated[AsyncSession, Depends(request_db_session)], job_id: UUID) -> GetBillsResponse:
    """
    Get all bills for a specific job.
    """
    try:
        bills = await BillService(session).retrieve_bills_service(job_id)
        return bills
    except ValueError as ve:
        raise HTTPException(status_code=404, detail= str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail= str(e))

@app.get("/bill/{bill_id}", status_code=200, response_model=GetBillResponse, response_model_exclude_none=True)
async def get_bill(session: Annotated[AsyncSession, Depends(request_db_session)], bill_id: UUID) -> GetBillResponse:
    """
    Get a specific bill.
    """
    try:
        bill = await BillService(session).retrieve_bill_service(bill_id)
        return bill
    except ValueError as ve:
        raise HTTPException(status_code=404, detail= str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail= str(e))

@app.post('/bill', status_code=201, response_model_exclude_none=True)
async def add_bill(session: Annotated[AsyncSession, Depends(request_db_session)], req: AddBillRequest) -> JSONResponse:
    """
    Add a bill to bills table
    """
    try:
        res = await BillService(session).add_bill_service(req)
        return JSONResponse(content={"bill_id": str(res)}, status_code=201)
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail= str(e))
    
@app.delete('/bill/{bill_id}', status_code=204)
async def delete_bill(session: Annotated[AsyncSession, Depends(request_db_session)], bill_id: UUID) -> None:
    """
    Remove a bill with bill_id from bills table
    """
    try:
        res = await BillService(session).delete_bill_service(bill_id)
        return res
    except Exception as e:
        raise HTTPException(status_code=500, detail= str(e))

@app.get("/image/{image_id}", status_code=200)
async def get_image(session: Annotated[AsyncSession, Depends(request_db_session)], image_id: UUID) -> Response:
    """
    Get a specific image.
    """
    try:
        pdf_name, pdf_bytes = await ImageService(session).retrieve_image_service(image_id)
        headers = {"X-Pdf-Name": pdf_name}

        return Response(pdf_bytes, media_type="application/pdf", headers=headers)
    except ValueError as ve:
        raise HTTPException(status_code=404, detail= str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
