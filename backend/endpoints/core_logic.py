from uuid import UUID
from typing import List, Annotated
import bcrypt

from fastapi import UploadFile, HTTPException, Header, Form, Depends, Query
from fastapi.responses import JSONResponse, Response
from sqlalchemy.ext.asyncio import AsyncSession

import backend.endpoints.server as endpoint_server
from backend.endpoints.server import (
    app, MAX_PDF_SIZE, MAX_UPLOAD_LIMIT,
    PARSE_IDEMPOTENCY_REDIS_PREFIX, request_db_session,
    CLASSIFY_IDEMPOTENCY_REDIS_PREFIX, IDEMPOTENCY_LOCK_TTL_SEC,
)
from backend.services.user_service import UserService, get_current_user, get_admin_user
from backend.services.parse_service import ParseService
from backend.services.job_service import JobService
from backend.services.bill_service import BillService
from backend.services.image_service import ImageService
from backend.services.filter_service import FilterService
from backend.services.analysis_service import AnalysisService
from backend.repository.analysis_repository import AnalysisRepository
from backend.exceptions import  NotVerifiedError, DuplicateEmailError
import backend.config as app_config
from backend.endpoints.schemas import (
    TokenResponse, CreateUserRequest, LoginRequest, GetUsersResponse, GetUsersQueryParams, GetUserResponse, 
    UpdateUserProfileRequest, UpdateUserPasswordRequest, ForgotPasswordRequest, ResetPasswordRequest, 
    JobResponse, RetryJobResponse, ParseBillsRequest, ParseBillsResponse, GetJobsQueryParams, GetJobsResponse, 
    UpdateBillRequest, UpdateJobRequest, GetBillsResponse, GetBillResponse, AddBillRequest, JobAnalysisResponse, 
    JobAnalysisResponseHelper
)


@app.get("/health", status_code=200)
async def health_check():
    """
    Simple Health check endpoint
    """
    return JSONResponse(content={"status": "ok"}, status_code=200)


@app.post("/user", status_code=201)
async def create_user(
    session: Annotated[AsyncSession, Depends(request_db_session)],
    req: CreateUserRequest
) -> JSONResponse:
    """
    Responsible for creating a user
    """
    if not req.email or not req.password or not req.first_name or not req.last_name:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    try:
        res = await UserService(session).create_user_service(req)
        return JSONResponse(content={"user_id": str(res)}, status_code=201)
    except DuplicateEmailError as dde:
        raise HTTPException(status_code=409, detail=str(dde))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/user/me", status_code=200)
async def get_user(
    session: Annotated[AsyncSession, Depends(request_db_session)],
    user=Depends(get_current_user)
) -> GetUserResponse:
    """
    Responsible for getting information about the logged in current user
    """
    try:
        res = await UserService(session).get_user_service(user)
        return res
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/auth/login", status_code=200)
async def login(
    session: Annotated[AsyncSession, Depends(request_db_session)],
    req: LoginRequest
) -> TokenResponse:
    """
    Responsible for logging a user in 
    """

    if not req.email or not req.password:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    try:
        resp = await UserService(session).login_service(req)
        return resp
    except ValueError as ve:
        raise HTTPException(status_code=401, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/admin/ocr/configure", status_code=200, dependencies=[Depends(get_admin_user)])
def configure_global_ocr(enable: Annotated[bool, Query(description="When false, all PDFs use embedded text only (no PaddleOCR)")]) -> JSONResponse:
    """
    Admin-only: set global OCR on/off for this API process. Affects all users' classify and parse jobs.
    """
    app_config.OCR_ENABLED = enable
    return JSONResponse(content={"ocr_enabled": enable}, status_code=200)


@app.get("/admin/ocr/status", status_code=200, dependencies=[Depends(get_admin_user)])
def get_global_ocr_status() -> JSONResponse:
    """Admin-only: current global OCR flag for this API process."""
    return JSONResponse(content={"ocr_enabled": bool(app_config.OCR_ENABLED)}, status_code=200)


@app.patch("/admin/user/{user_id}/verify", status_code=204, dependencies=[Depends(get_admin_user)])
async def verify_user(
    session: Annotated[AsyncSession, Depends(request_db_session)],
    user_id: UUID
) -> None:
    """
    Responsible for verifying user account
    """
    try:
        await UserService(session).verify_user_account_service(user_id)
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    

@app.patch("/admin/user/{user_id}/role", status_code=204, dependencies=[Depends(get_admin_user)])
async def update_user_role(
    session: Annotated[AsyncSession, Depends(request_db_session)],
    user_id: UUID
) -> None:
    """
    Responsible for updating a user's role to admin
    """
    try:
        await UserService(session).update_role_service(user_id)
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=str(ve))
    except NotVerifiedError as nve:
        raise HTTPException(status_code=403, detail=str(nve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    

@app.delete("/admin/user/{user_id}", status_code=204, dependencies=[Depends(get_admin_user)])
async def delete_user(
    session: Annotated[AsyncSession, Depends(request_db_session)],
    user_id: UUID
) -> None:
    """
    Responsible for deleting a user
    """
    try:
        await UserService(session).delete_user_service(user_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/admin/user/{user_id}/reset_password", status_code=200, dependencies=[Depends(get_admin_user)])
async def create_temp_password(
    session: Annotated[AsyncSession, Depends(request_db_session)],
    user_id: UUID
) -> JSONResponse:
    """
    Responsible for generating a temporary password for the user
    """
    try:
        res = await UserService(session).create_temp_password_service(user_id)
        return JSONResponse(content={"temporary_password": str(res)})
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=str(ve))
    except NotVerifiedError as nve:
        raise HTTPException(status_code=403, detail=str(nve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/admin/users", status_code=200)
async def get_users(
    session: Annotated[AsyncSession, Depends(request_db_session)],
    query_params: Annotated[GetUsersQueryParams, Query()],
    user= Depends(get_admin_user),
) -> list[GetUsersResponse]:
    """
    Resposible for getting all users besides logged in user
    """
    try:
        res = await UserService(session).get_users_service(user, query_params)
        return res 
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.patch("/user/forgot_password", status_code=204)
async def forgot_password(
    session: Annotated[AsyncSession, Depends(request_db_session)],
    req: ForgotPasswordRequest
) -> None:
    """ 
    Responsible for setting notification to admin that user forgot their password
    """
    try:
        await UserService(session).forgot_password_service(req)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.patch("/user/reset_password", status_code=204)
async def reset_password(
    session: Annotated[AsyncSession, Depends(request_db_session)],
    req: ResetPasswordRequest,
    user=Depends(get_current_user)
) -> None:
    """ 
    Responsible for resetting a user's password
    """
    try:
        await UserService(session).reset_password_service(req, user)
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail = str(e))
    

@app.patch("/user/me", status_code=204)
async def update_user_information(
    session: Annotated[AsyncSession, Depends(request_db_session)],
    req: UpdateUserProfileRequest,
    user = Depends(get_current_user)
) -> None:
    """
    Responsible for updating a user's profile
    """
    try:
        await UserService(session).update_user_info_service(req, user)
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=f'{str(ve)}')
    except DuplicateEmailError as dee:
        raise HTTPException(status_code=409, detail=str(dee))    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f'{str(e)}')


@app.patch("/user/me/password", status_code=204)
async def update_user_password(
    session: Annotated[AsyncSession, Depends(request_db_session)],
    req: UpdateUserPasswordRequest,
    user = Depends(get_current_user)
) -> None:
    """
    Responsible for updating a user's password in profile
    """
    if not bcrypt.checkpw(req.current_password.encode(), user.password_hash.encode()):
            raise HTTPException(status_code=401, detail="Invalid credentials")
    try:
        await UserService(session).update_user_password_service(req, user)
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=f'{str(ve)}')
    except Exception as e:
        raise HTTPException(status_code=500, detail=f'{str(e)}')


@app.post("/jobs", status_code=207, response_model=JobResponse, response_model_exclude_none=True)
async def create_job(
    session: Annotated[AsyncSession, Depends(request_db_session)], 
    files: list[UploadFile], 
    name: Annotated[str, Form()], 
    company_code: Annotated[str, Form()], 
    idempotency_key: Annotated[str, Header(alias="Idempotency-Key")],
    user=Depends(get_current_user)
) -> JobResponse:
    """
    Create a job from uploaded PDFs and return per-PDF classification splits/types.

    Idempotency-Key: concurrent duplicates get 409 while work is in flight.
    After completion we delete the key so it is not replayed later.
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
        res = await JobService(session).create_job_service(file_metadata, name, company_code, user)
        return res
    except ValueError as ve:
        raise HTTPException(status_code=409, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        await endpoint_server.redis_client.delete(redis_key)


@app.patch("/jobs/{job_id}", status_code=204)
async def update_job(
    session: Annotated[AsyncSession, Depends(request_db_session)],
    job_id: UUID,
    req: UpdateJobRequest,
    user=Depends(get_current_user),
) -> None:
    """
    Update a job's metadata.
    """
    try:
        await JobService(session).update_job_service(user, job_id, req)
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/jobs/{job_id}/classification/retry", status_code=200, response_model=RetryJobResponse, response_model_exclude_none=True)
async def retry_classification(
    session: Annotated[AsyncSession, Depends(request_db_session)],
    job_id: UUID,
    req: List[UUID],
    user=Depends(get_current_user)
) -> RetryJobResponse:
    """
    Retry the classification of the bills for a specific job.
    """
    # remove duplicates
    req = list(set(req))
    if not req:
        raise HTTPException(status_code=400, detail="Request body must contain a non-empty list of unique image IDs.")

    try:
        return await JobService(session).retry_classification(user, job_id, req)
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/jobs", status_code=200, response_model_exclude_none=True)
async def get_jobs(
    session: Annotated[AsyncSession, Depends(request_db_session)],
    query_params: Annotated[GetJobsQueryParams, Query()],
    user=Depends(get_current_user),
) -> list[GetJobsResponse]:
    """
    Args:
    - query_params (JobQueryParams): Contains all query params for filtering and sorting Jobs table

    Returns:
    - list[GetJobsResponse]: A list of all Jobs created by user
    """
    try:
        jobs = await JobService(session).retrieve_jobs_service(user, query_params)
        return jobs
    except ValueError as ve:
        raise HTTPException(status_code=404, detail= str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail= str(e))


@app.delete("/jobs/{job_id}", status_code=204)
async def delete_job(
    session: Annotated[AsyncSession, Depends(request_db_session)], 
    job_id: UUID,
    user=Depends(get_current_user)
) -> None:
    """
    Deletes a job and clears any associated data.
    """
    try:
        await JobService(session).delete_job(user=user, job_id=job_id)
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) 


@app.post("/jobs/{job_id}/parse", status_code=207, response_model=ParseBillsResponse, response_model_exclude_none=True)
async def parse_bills(
    session: Annotated[AsyncSession, Depends(request_db_session)], 
    job_id: UUID, 
    req: List[ParseBillsRequest], 
    idempotency_key: Annotated[str, Header(alias="Idempotency-Key")],
    user=Depends(get_current_user)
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
        res = await ParseService(session).parse(user=user, job_id=job_id, parse_requests=req)
        return res
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        await endpoint_server.redis_client.delete(redis_key)

@app.post("/jobs/{job_id}/bills/filter", status_code=200)
async def filter_bills( 
    session: Annotated[AsyncSession, Depends(request_db_session)],
    job_id: UUID,
    user=Depends(get_current_user),
) -> List[UUID]:
    """
    Filter the bills for a specific job.
    """
    try:
        return await FilterService(session).start_filtering(user.id, job_id)
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.patch("/jobs/{job_id}/bills/{bill_id}", status_code=204, response_model_exclude_none=True)
async def update_bill(
    session: Annotated[AsyncSession, Depends(request_db_session)],
    job_id: UUID,
    bill_id: UUID,
    req: UpdateBillRequest,
    user=Depends(get_current_user),
) -> None:
    """
    Update a bill's data (bill type, page splits, and/or parsed data).
    Can be used to confirm classifications, confirm parsed data, or update any combination of fields.
    """
    try:
        await BillService(session).update_bill_service(user, job_id, bill_id, req)
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/jobs/{job_id}/analysis", response_model=JobAnalysisResponse, status_code=200)
async def get_job_analysis(
    session: Annotated[AsyncSession, Depends(request_db_session)],
    job_id: UUID
) -> JobAnalysisResponse:
    """
    Return stored aggregated analysis (rates and totals) per utility type for confirmed bills.
    """
    try:
        rows = await AnalysisRepository(session).get_analysis_by_job(job_id)
        data = {
            row.utility_type.value: JobAnalysisResponseHelper(**row.result)
            for row in rows
        }        
        return JobAnalysisResponse(data=data)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/jobs/{job_id}/analysis/run", response_model=JobAnalysisResponse, status_code=200)
async def run_job_analysis(
    session: Annotated[AsyncSession, Depends(request_db_session)],
    job_id: UUID,
    bill_ids: list[UUID],
    user=Depends(get_current_user),
) -> JobAnalysisResponse:
    """
    Recompute and persist utility analysis from all confirmed bills with parsed data.
    """
    try:
        results = await AnalysisService(session).run(job_id, user.id, bill_ids)
        return results
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/jobs/{job_id}/bills", status_code=200, response_model=GetBillsResponse, response_model_exclude_none=True)
async def get_bills(
    session: Annotated[AsyncSession, Depends(request_db_session)],
    job_id: UUID,
    user=Depends(get_current_user),
) -> GetBillsResponse:
    """
    Get all bills for a specific job.
    """
    try:
        bills = await BillService(session).retrieve_bills_service(user, job_id)
        return bills
    except ValueError as ve:
        raise HTTPException(status_code=404, detail= str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail= str(e))


@app.get("/bill/{bill_id}", status_code=200, response_model=GetBillResponse, response_model_exclude_none=True)
async def get_bill(
    session: Annotated[AsyncSession, Depends(request_db_session)],
    bill_id: UUID,
    user=Depends(get_current_user),
) -> GetBillResponse:
    """
    Get a specific bill.
    """
    try:
        bill = await BillService(session).retrieve_bill_service(user, bill_id)
        return bill
    except ValueError as ve:
        raise HTTPException(status_code=404, detail= str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail= str(e))


@app.post('/bill', status_code=201, response_model_exclude_none=True)
async def add_bill(
    session: Annotated[AsyncSession, Depends(request_db_session)],
    req: AddBillRequest,
    user=Depends(get_current_user),
) -> JSONResponse:
    """
    Add a bill to bills table
    """
    try:
        res = await BillService(session).add_bill_service(user, req)
        return JSONResponse(content={"bill_id": str(res)}, status_code=201)
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail= str(e))
    

@app.delete('/bill/{bill_id}', status_code=204)
async def delete_bill(
    session: Annotated[AsyncSession, Depends(request_db_session)],
    bill_id: UUID,
    user=Depends(get_current_user),
) -> None:
    """
    Remove a bill with bill_id from bills table
    """
    try:
        res = await BillService(session).delete_bill_service(user, bill_id)
        return res
    except Exception as e:
        raise HTTPException(status_code=500, detail= str(e))


@app.get("/image/{image_id}", status_code=200, response_model_exclude_none=True)
async def get_image(session: Annotated[AsyncSession, Depends(request_db_session)], image_id: UUID, user=Depends(get_current_user)) -> Response:
    """
    Get a specific image.
    """
    try:
        pdf_name, pdf_bytes = await ImageService(session).retrieve_image_service(user=user, image_id=image_id)
        headers = {"X-Pdf-Name": pdf_name}

        return Response(pdf_bytes, media_type="application/pdf", headers=headers)
    except ValueError as ve:
        raise HTTPException(status_code=404, detail= str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
