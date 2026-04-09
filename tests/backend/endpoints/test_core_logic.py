"""
Unit tests for backend/endpoints/core_logic.py
Tests status codes, headers, response structure, and idempotency.
Does NOT test business logic.
Run with: pytest tests/backend/endpoints/test_core_logic.py -v
"""

from io import BytesIO
from unittest.mock import patch, AsyncMock, ANY
from uuid import UUID, uuid4
import pytest
from datetime import datetime

from fastapi.testclient import TestClient

from backend.endpoints.core_logic import app
from backend.endpoints.schemas import (
    ClassifyPdfResponse, ParseBillsResponse, ParsedBillData, JobResponse,
    FilterBillResponse, GetJobsQueryParams,
    GetJobsSortByOptions, GetUsersQueryParams, GetUsersSortByOptions,
    SortDirection, GetJobsResponse, GetBillResponse,
    GetBillsResponse, RetryJobResponse, TokenResponse, GetUsersResponse,
    GetUserResponse)
from backend.models.bill_keywords import UtilityType
from backend.db_models.jobs import JobStatusEnum 
from backend.db_models.bills import BillStatusEnum
from backend.db_models.users import Users, RoleEnum
from backend.services.user_service import get_current_user, get_admin_user
from backend.exceptions import  NotVerifiedError, DuplicateEmailError
from backend.endpoints.server import MAX_PDF_SIZE, MAX_UPLOAD_LIMIT

@pytest.fixture
def client():
    app.dependency_overrides[get_current_user] = lambda: Users(
        id=uuid4(),
        email="test@example.com",
        first_name="John",
        last_name="Doe",
        role=RoleEnum.USER,
        password_hash="$2b$12$VZzeDyPwA2YGcJEH01o5ZuNUXlRUWSaGQ1SwzgRAhtRv.YjqBA6eW"
    )
    
    app.dependency_overrides[get_admin_user] = lambda: Users(
        id=uuid4(),
        email="test@example.com",
        first_name="John",
        last_name="Doe",
        role=RoleEnum.ADMIN,
        password_hash="$2b$12$VZzeDyPwA2YGcJEH01o5ZuNUXlRUWSaGQ1SwzgRAhtRv.YjqBA6eW"
    )
    with TestClient(app) as client:
        yield client

    app.dependency_overrides.clear()

@pytest.fixture
def mock_redis():
    """Shared async Redis double; override `.set.return_value` etc. per test when needed."""
    m = AsyncMock()
    m.set.return_value = True
    m.get.return_value = None
    m.delete.return_value = 1
    return m

@pytest.fixture
def redis_client(mock_redis):
    """Lifespan runs on enter; Redis is patched once so tests need no per-call patch()."""
    with TestClient(app) as c:
        with patch("backend.endpoints.server.redis_client", mock_redis):
            yield c

@pytest.fixture
def mock_pdf_content():
    return b"%PDF-1.4\ntest content\n%%EOF"

@pytest.fixture
def filter_request_data():
    return  {
        "55201c2e-32eb-4866-9d0d-c45e0c2d9137": {
            "error": False,
            "error_message": "",
            "retryable": False,
            "bills": {
                "e7d66fe0-49f5-4fc4-9fe6-20cb1810529a": {
                    "error": False,
                    "error_message": "",
                    "retryable": False,
                    "bill_type": "electricity",
                    "page_splits": [
                        0,
                        2
                    ],
                    "parsed_bill": {
                        "billing_period_start_date": "01/03/2024",
                        "billing_period_end_date": "02/01/2024",
                        "monthly_usage": {
                            "on_peak": None,
                            "off_peak": None,
                            "total": 9450
                        },
                        "total_demand_use_kw": None,
                        "total_demand_use_kva": None,
                        "power_factor": None,
                        "supply_charges": {
                            "kwh": {
                                "Supply": 1316.39
                            },
                            "kw": None,
                            "kva": None
                        },
                        "delivery_charges": {
                            "kwh": {
                                "Local Delivery": 174.16,
                                "Revenue Decoupling": 7.56,
                                "FMCC Charge": 27.22,
                                "Comb Public Benefit Chrg": 71.82
                            },
                            "kw": {
                                "Transmission Demand Chrg": 604.59,
                                "Local Delivery Demand Chrg": 529.45,
                                "Local Delivery Improvements": 131.21,
                                "CTA Demand Chrg": -7.51
                            },
                            "kva": None
                        },
                        "kw": {
                            "Prod/Trans Dmd Chrg (12/01/23-01/03/24)": 1218.89,
                            "Local Delivery Demand Chrg (12/01/23-01/03/24)": 1927.44,
                            "Local Delivery Improvements (12/01/23-01/03/24)": 294.99,
                            "Prod/Trans CTA Dmd Chrg (12/01/23-01/03/24)": -32.83
                        },
                        "kva": None
                        },
                        "sales_tax": 1547.79,
                        "late_fees": 1344.34,
                        "fixed_fees": 270,
                        "other_charges": None,
                        "total_current_charges": 27416.73
                        }
                    }       
            }
        }

@pytest.fixture
def admin_user_id():
    return uuid4()

@pytest.fixture
def user_id():
    return uuid4()

@pytest.fixture
def job_id():
    return uuid4()

@pytest.fixture
def bill_id():
    return uuid4()

@pytest.fixture
def image_id():
    return uuid4()

class TestCreateJobEndpointHTTP:   
    def test_handles_file_upload_limit(self, client, mock_pdf_content):
        with patch('backend.services.job_service.JobService.create_job_service', new_callable=AsyncMock) as mock_service:
            # The return value does not matter here since when it reaches the /job endpoint method, an exception will be
            # triggered
            file1_id = uuid4()
            file2_id = uuid4()
            mock_service.return_value = JobResponse(data={
                file1_id: ClassifyPdfResponse(error=False, info={}),
                file2_id: ClassifyPdfResponse(error=False, info={})
            })
            
            response = client.post(
                "/jobs",
                data={"name": "test_name", "company_code": "TEST"},
                files=[
                    (
                        "files",
                        (f"file{i}.pdf", BytesIO(mock_pdf_content), "application/pdf")
                    )
                    for i in range(1, MAX_UPLOAD_LIMIT+2)
                ],
                headers={"Idempotency-Key": str(uuid4())},
            )

            assert response.status_code == 400


    def test_handles_max_pdf_size(self, client, mock_pdf_content):
        with patch('backend.endpoints.core_logic.MAX_PDF_SIZE', 500):
            with patch('backend.services.job_service.JobService.create_job_service', new_callable=AsyncMock) as mock_service:
                file1_id = uuid4()
                file2_id = uuid4()
                mock_service.return_value = JobResponse(data={
                    file1_id: ClassifyPdfResponse(error=False, info={}),
                    file2_id: ClassifyPdfResponse(error=False, info={})
                })

                beefy_mock_content = mock_pdf_content * 501

                response = client.post(
                    "/jobs",
                    data={"name": "test_name", "company_code": "TEST"},
                    files=[
                        ("files", ("file1.pdf", BytesIO(beefy_mock_content), "application/pdf"))
                    ],
                    headers={"Idempotency-Key": str(uuid4())},
                )

                assert response.status_code == 413
    
    def test_handles_no_pdf_name(self, client, mock_pdf_content):
        with patch('backend.endpoints.core_logic.JobService.create_job_service', new_callable=AsyncMock) as mock_service:
            # The return value does not matter here since when it reaches the /job endpoint method, an exception will be
            # triggered
            file1_id = uuid4()
            file2_id = uuid4()
            mock_service.return_value = JobResponse(data={
                file1_id: ClassifyPdfResponse(error=False, info={}),
                file2_id: ClassifyPdfResponse(error=False, info={})
            })
            
            response = client.post(
                "/jobs",
                data={"name": "test_name", "company_code": "TEST"},
                files=[
                    ("files", ("", BytesIO(mock_pdf_content), "application/pdf"))
                ],
                headers={"Idempotency-Key": str(uuid4())},
            )
            
            assert response.status_code == 422

    def test_validates_pdf_type(self, client, mock_pdf_content):
        with patch('backend.endpoints.core_logic.JobService.create_job_service', new_callable=AsyncMock) as mock_service:
            # The return value does not matter here since when it reaches the /job endpoint method, an exception will be
            # triggered
            file1_id = uuid4()
            file2_id = uuid4()
            mock_service.return_value = JobResponse(data={
                file1_id: ClassifyPdfResponse(error=False, info={}),
                file2_id: ClassifyPdfResponse(error=False, info={})
            })

            response = client.post(
                "/jobs",
                data={"name": "test_name", "company_code": "TEST"},
                files=[
                    ("files", ("file1.pdf", BytesIO(mock_pdf_content), "application/json"))
                ],
                headers={"Idempotency-Key": str(uuid4())},
            )
            
            assert response.status_code == 415
    
    def test_handles_duplicate_pdfs_w_different_cap_name(self, client, mock_pdf_content):
        with patch('backend.endpoints.core_logic.JobService.create_job_service', new_callable=AsyncMock) as mock_service:
            # The return value does not matter here since when it reaches the /job endpoint method, an exception will be
            # triggered
            file1_id = uuid4()
            file2_id = uuid4()
            mock_service.return_value = JobResponse(data={
                file1_id: ClassifyPdfResponse(error=False, info={}),
                file2_id: ClassifyPdfResponse(error=False, info={})
            })

            response = client.post(
                "/jobs",
                data={"name": "test_name", "company_code": "TEST"},
                files=[
                    ("files", ("file1.pdf", BytesIO(mock_pdf_content), "application/pdf")),
                    ("files", ("File1.pdf", BytesIO(mock_pdf_content), "application/pdf"))
                ],
                headers={"Idempotency-Key": str(uuid4())},
            )
            
            assert response.status_code == 422

    def test_handles_duplicate_pdfs(self, client, mock_pdf_content):
        with patch('backend.endpoints.core_logic.JobService.create_job_service', new_callable=AsyncMock) as mock_service:
            # The return value does not matter here since when it reaches the /job endpoint method, an exception will be
            # triggered
            file1_id = uuid4()
            file2_id = uuid4()
            mock_service.return_value = JobResponse(data={
                file1_id: ClassifyPdfResponse(error=False, info={}),
                file2_id: ClassifyPdfResponse(error=False, info={})
            })

            response = client.post(
                "/jobs",
                data={"name": "test_name", "company_code": "TEST"},
                files=[
                    ("files", ("file1.pdf", BytesIO(mock_pdf_content), "application/pdf")),
                    ("files", ("file1.pdf", BytesIO(mock_pdf_content), "application/pdf"))
                ],
                headers={"Idempotency-Key": str(uuid4())},
            )
            
            assert response.status_code == 422

    def test_handles_multiple_files(self, client, redis_client, mock_pdf_content, user_id):
        with patch('backend.services.job_service.JobService.create_job_service', new_callable=AsyncMock) as mock_service:
            file1_id = uuid4()
            file2_id = uuid4()
            mock_service.return_value = JobResponse(data={
                file1_id: ClassifyPdfResponse(error=False, info={}),
                file2_id: ClassifyPdfResponse(error=False, info={})
            })

            response = client.post(
                "/jobs",
                data={"name": "test_name", "company_code": "TEST", "user_id": str(user_id)},
                files=[
                    ("files", ("file1.pdf", BytesIO(mock_pdf_content), "application/pdf")),
                    ("files", ("file2.pdf", BytesIO(mock_pdf_content), "application/pdf")),
                ],
                headers={"Idempotency-Key": str(uuid4())},
            )

            assert response.status_code == 207
            data = response.json()
            assert "data" in data
            # Check that we have the two image IDs in the response
            assert str(file1_id) in data["data"]
            assert str(file2_id) in data["data"]
    
    def test_response_structure_has_required_fields(self, client, redis_client, mock_pdf_content, user_id):
        with patch('backend.services.job_service.JobService.create_job_service', new_callable=AsyncMock) as mock_service:
            test_id = uuid4()

            mock_service.return_value = JobResponse(data={
                test_id: ClassifyPdfResponse(error=False, info={})
            })

            response = client.post(
                "/jobs",
                data={"name": "test_name", "company_code": "TEST", "user_id": str(user_id)},
                files={"files": ("test.pdf", BytesIO(mock_pdf_content), "application/pdf")},
                headers={"Idempotency-Key": str(uuid4())},
            )
            
            data = response.json()
            assert "data" in data
            # Use the UUID we created for assertions
            test_id_str = str(test_id)
            assert test_id_str in data["data"]
            assert "error" in data["data"][test_id_str]
            assert isinstance(data["data"][test_id_str]["error"], bool)
            # Check that either info or error_message is present based on error status
            test_pdf_data = data["data"][test_id_str]
            if test_pdf_data["error"]:
                assert "error_message" in test_pdf_data
            else:
                assert "info" in test_pdf_data
    
    def test_returns_500_with_detail(self, client, redis_client, mock_pdf_content):
        with patch('backend.services.job_service.JobService.create_job_service', new_callable=AsyncMock) as mock_service:
            mock_service.side_effect = Exception("Service error")
            
            response = client.post(
                "/jobs",
                data={"name": "test_name", "company_code": "TEST"},
                files={"files": ("test.pdf", BytesIO(mock_pdf_content), "application/pdf")},
                headers={"Idempotency-Key": str(uuid4())},
            )

            assert response.status_code == 500
            assert "detail" in response.json()

    def test_returns_409_when_duplicate_company_code(self, client, redis_client, mock_pdf_content):
        with patch('backend.services.job_service.JobService.create_job_service', new_callable=AsyncMock) as mock_service:
            mock_service.side_effect = ValueError(
                "A job with this company code already exists for your account."
            )
            response = client.post(
                "/jobs",
                data={"name": "test_name", "company_code": "DUP"},
                files={"files": ("test.pdf", BytesIO(mock_pdf_content), "application/pdf")},
                headers={"Idempotency-Key": str(uuid4())},
            )
            assert response.status_code == 409
            assert "company code" in response.json()["detail"].lower()

class TestRetryClassificationEndpointHTTP:
    def test_returns_200(self, client, job_id):
        with patch('backend.services.job_service.JobService.retry_classification', new_callable=AsyncMock) as mock_retry:
            mock_retry.return_value = RetryJobResponse(data={})
            
            response = client.post(
                f"/jobs/{job_id}/classification/retry",
                json=[str(uuid4()), str(uuid4())]
            )
            assert response.status_code == 200
    
    def test_returns_400_without_request_body(self, client, job_id):
        with patch('backend.services.job_service.JobService.retry_classification', new_callable=AsyncMock) as mock_retry:
            mock_retry.return_value = RetryJobResponse(data={})
            
            response = client.post(
                f"/jobs/{job_id}/classification/retry",
                json=[]
            )
            assert response.status_code == 400
    
    def test_returns_404_when_job_not_found(self, client, job_id):
        with patch('backend.services.job_service.JobService.retry_classification', new_callable=AsyncMock) as mock_retry:
            mock_retry.side_effect = ValueError("Job not found")
            
            response = client.post(
                f"/jobs/{job_id}/classification/retry",
                json=[str(uuid4()), str(uuid4())]
            )
            assert response.status_code == 404

    def test_returns_422_with_invalid_job_id_path(self, client, image_id):
        response = client.post(
            "/jobs/not-a-uuid/classification/retry",
            json=[str(image_id)],
        )
        assert response.status_code == 422

    def test_returns_422_when_body_is_not_list(self, client, job_id, image_id):
        response = client.post(
            f"/jobs/{job_id}/classification/retry",
            json={"image_ids": [str(image_id)]},
        )
        assert response.status_code == 422

    def test_returns_422_when_body_contains_invalid_uuid(self, client, job_id):
        response = client.post(
            f"/jobs/{job_id}/classification/retry",
            json=["not-a-uuid"],
        )
        assert response.status_code == 422

    def test_deduplicates_image_ids_before_service_call(self, client, job_id, image_id):
        """Guards endpoint contract: duplicate IDs in JSON become one UUID for the service."""
        with patch('backend.services.job_service.JobService.retry_classification', new_callable=AsyncMock) as mock_retry:
            mock_retry.return_value = RetryJobResponse(data={})

            response = client.post(
                f"/jobs/{job_id}/classification/retry",
                json=[str(image_id), str(image_id)],
            )

            assert response.status_code == 200
            mock_retry.assert_called_once()
            args = mock_retry.call_args.args
            # Signature: retry_classification(self, user, job_id, req)
            assert args[1] == job_id
            assert len(args[2]) == 1
            assert args[2][0] == image_id

    def test_returns_200_with_response_shape(self, client, job_id, image_id):
        """Useful when mock returns non-empty data: ensures serialization matches RetryJobResponse."""
        test_image = image_id
        mock_retry = AsyncMock(
            return_value=RetryJobResponse(
                data={
                    test_image: ClassifyPdfResponse(error=False, info={}),
                },
            )
        )
        with patch('backend.services.job_service.JobService.retry_classification', mock_retry):
            response = client.post(
                f"/jobs/{job_id}/classification/retry",
                json=[str(image_id)],
            )
        assert response.status_code == 200
        body = response.json()
        assert "data" in body
        assert str(test_image) in body["data"]
        assert body["data"][str(test_image)]["error"] is False

    def test_returns_500_with_detail(self, client, job_id):
        with patch('backend.services.job_service.JobService.retry_classification', new_callable=AsyncMock) as mock_retry:
            mock_retry.side_effect = Exception("retry failed")

            response = client.post(
                f"/jobs/{job_id}/classification/retry",
                json=[str(uuid4())],
            )

            assert response.status_code == 500
            assert "detail" in response.json()

class TestParseBillsEndpointHTTP:    
    def test_returns_207(self, client, redis_client, job_id, image_id, bill_id):
        request_data = [
            {
                "image_id": str(image_id),
                "bill_ids": [str(bill_id)]
            }
        ]
        
        with patch('backend.services.parse_service.ParseService.parse', new_callable=AsyncMock) as mock_parse:
            mock_parse.return_value = ParseBillsResponse(data={})
            
            response = client.post(
                f"/jobs/{job_id}/parse",
                json=request_data,
                headers={"Idempotency-Key": "test-parse-key-1"}
            )
            assert response.status_code == 207
    
    def test_returns_422_without_idempotency_key(self, client, redis_client, job_id, image_id, bill_id):
        request_data = [
            {
                "image_id": str(image_id),
                "bill_ids": [str(bill_id)]
            }
        ]
        
        response = client.post(f"/jobs/{job_id}/parse", json=request_data)
        # FastAPI returns 422 for missing required header parameters
        assert response.status_code == 422

    def test_returns_409_when_idempotency_lock_not_acquired(self, client, redis_client, mock_redis, job_id, image_id, bill_id):
        """Concurrent duplicate: Redis SET NX fails → 409, no second parse."""
        request_data = [
            {"image_id": str(image_id), "bill_ids": [str(bill_id)]}
        ]
        # set to None to simulate a failed set operation (already in progress)
        mock_redis.set.return_value = None
        response = client.post(
            f"/jobs/{job_id}/parse",
            json=request_data,
            headers={"Idempotency-Key": "test-parse-key-concurrent"},
        )
        assert response.status_code == 409
        assert "already in progress" in response.json()["detail"].lower()
    
    def test_returns_500_with_detail(self, client, redis_client, job_id, image_id, bill_id):
        request_data = [
            {
                "image_id": str(image_id),
                "bill_ids": [str(bill_id)]
            }
        ]
        
        with patch('backend.services.parse_service.ParseService.parse', new_callable=AsyncMock) as mock_parse:
            mock_parse.side_effect = Exception("Test error")
            
            response = client.post(
                f"/jobs/{job_id}/parse",
                json=request_data,
                headers={"Idempotency-Key": "test-parse-key-2"}
            )
            assert response.status_code == 500
            assert "detail" in response.json()
    
    def test_parsed_bill_has_required_fields(self, client, redis_client, job_id, image_id, bill_id):
        """Verify parsed bill response has required fields"""
        request_data = [
            {
                "image_id": str(image_id),
                "bill_ids": [str(bill_id)]
            }
        ]
        
        from backend.endpoints.schemas import ParsePdfResult
        image_uuid = image_id
        bill_uuid = bill_id
        mock_response = ParseBillsResponse(
            data={
                image_uuid: ParsePdfResult(
                    error=False,
                    bills={
                        bill_uuid: ParsedBillData(
                            error=False,
                            bill_type="gas",
                            parsed_bill={}
                        )
                    }
                )
            }
        )
        
        with patch('backend.services.parse_service.ParseService.parse', new_callable=AsyncMock) as mock_parse:
            mock_parse.return_value = mock_response
            
            response = client.post(
                f"/jobs/{job_id}/parse",
                json=request_data,
                headers={"Idempotency-Key": "test-parse-key-4"}
            )
            data = response.json()
            
            # Get the first (and only) image_id and bill_id from the response
            first_image_id = str(image_id)
            first_bill_id = str(bill_id)
            
            split_data = data["data"][first_image_id]["bills"][first_bill_id]
            assert "error" in split_data
            assert "bill_type" in split_data
            # Check that either parsed_bill or error_message is present based on error status
            if split_data["error"]:
                assert "error_message" in split_data
            else:
                assert "parsed_bill" in split_data

class TestParseBillRequestValidation:
    """Test ParsedBillRequest schema validation - these actually test FastAPI validation"""
    
    def test_valid_parse_request_structure(self, client, redis_client, job_id, image_id, bill_id):
        """Test valid parse request with correct schema"""
        request_data = [
            {
                "image_id": str(image_id),
                "bill_ids": [str(bill_id)]
            }
        ]
        
        with patch('backend.services.parse_service.ParseService.parse', new_callable=AsyncMock) as mock_parse:
            mock_parse.return_value = ParseBillsResponse(data={})
            
            response = client.post(
                f"/jobs/{job_id}/parse",
                json=request_data,
                headers={"Idempotency-Key": "test-schema-1"}
            )
            
            assert response.status_code == 207
    
    def test_invalid_parse_request_missing_field(self, client, redis_client, job_id, image_id):
        """Test parse request rejects missing bill_ids"""
        request_data = [
            {
                "image_id": str(image_id)
                # Missing bill_ids
            }
        ]
        
        response = client.post(
            f"/jobs/{job_id}/parse",
            json=request_data,
            headers={"Idempotency-Key": "test-schema-2"}
        )
        
        assert response.status_code == 422  # Unprocessable Entity
        error_detail = response.json()
        assert "detail" in error_detail
    
    def test_invalid_parse_request_wrong_bill_type_format(self, client, redis_client,  job_id, bill_id):
        """Test parse request rejects image_id as string instead of UUID"""
        request_data = [
            {
                "image_id": "not-a-uuid",  # Wrong: should be valid UUID
                "bill_ids": [str(bill_id)]
            }
        ]
        
        response = client.post(
            f"/jobs/{job_id}/parse",
            json=request_data,
            headers={"Idempotency-Key": "test-schema-3"}
        )
        
        assert response.status_code == 422
        error_detail = response.json()
        assert "detail" in error_detail
    
    def test_invalid_parse_request_wrong_split_type(self, client, redis_client, job_id, image_id):
        """Test parse request rejects bill_ids as string instead of array"""
        request_data = [
            {
                "image_id": str(image_id),
                "bill_ids": "not-an-array"  # Wrong: should be array
            }
        ]
        
        response = client.post(
            f"/jobs/{job_id}/parse",
            json=request_data,
            headers={"Idempotency-Key": "test-schema-5"}
        )
        
        assert response.status_code == 422
        error_detail = response.json()
        assert "detail" in error_detail

class TestFilterEndpointHTTP:    
    def test_returns_200(self, client, filter_request_data):
        with patch('backend.services.filter_service.FilterService.start_filtering') as mock_start_filtering:
            mock_start_filtering.return_value = FilterBillResponse(data={})
            
            response = client.post(
                "/filter",
                json=filter_request_data
            )
            assert response.status_code == 200
    
    def test_returns_500_with_detail(self, client, filter_request_data):
        with patch('backend.services.filter_service.FilterService.start_filtering') as mock_start_filtering:
            mock_start_filtering.side_effect = Exception("Test error")
            
            response = client.post(
                "/filter",
                json=filter_request_data
            )
            assert response.status_code == 500
            assert "detail" in response.json()

class TestGetJobs:
    def test_get_jobs_success(self, client, job_id):
        """Test /jobs endpoint returns list of jobs when user_JWT is valid"""

        with patch('backend.endpoints.core_logic.JobService.retrieve_jobs_service', new_callable=AsyncMock) as mock_getJobs:
            mock_getJobs.return_value = [GetJobsResponse(job_id=job_id,
                                                         name = "Test",
                                                         company_code="CMP",
                                                         status=JobStatusEnum.CLASSIFYING,
                                                         created_at=datetime.fromisoformat("2026-02-13T19:41:10.674771+00:00"),
                                                         updated_at=datetime.fromisoformat("2026-02-13T19:41:10.674771+00:00")
                                                         ),
                                        
                                        GetJobsResponse(job_id=job_id,
                                                         name = "Test",
                                                         company_code="CMP2",
                                                         status=JobStatusEnum.CLASSIFYING,
                                                         created_at=datetime.fromisoformat("2026-02-14T01:42:54.804605+00:00"),
                                                         updated_at=datetime.fromisoformat("2026-02-14T01:42:54.804605+00:00")
                                                        )
                                                         ]
            response = client.get(f"/jobs")
            assert response.status_code==200

    def test_get_jobs_user_id_failure(self, client):
        """Test /jobs endpoint returns an error when user_JWT id not valid"""

        with patch('backend.endpoints.core_logic.JobService.retrieve_jobs_service', new_callable=AsyncMock) as mock_getJobs:
            wrong_user_id = uuid4()
            mock_getJobs.side_effect = ValueError(f"User {wrong_user_id} not found")

            response = client.get(f"/jobs")
            assert response.status_code==404

    def test_get_jobs_random_failure(self, client):
        """Test /jobs/ endpoint returns an error when there is a server failure"""

        with patch('backend.endpoints.core_logic.JobService.retrieve_jobs_service', new_callable=AsyncMock) as mock_getJobs:
            mock_getJobs.side_effect = Exception("Error")

            response = client.get(f"/jobs")
            assert response.status_code==500
            
    def test_get_jobs_w_valid_filter_query_param(self, client, job_id):
        """Test the service was called with the correct query parameters when only filter_status is used"""

        with patch('backend.endpoints.core_logic.JobService.retrieve_jobs_service', new_callable=AsyncMock) as mock_getJobs:
            mock_getJobs.return_value = [
                GetJobsResponse(
                    job_id=job_id,
                    name = "Test",
                    company_code="CMP",
                    status=JobStatusEnum.COMPLETE,
                    created_at=datetime.fromisoformat("2026-02-13T19:41:10.674771+00:00"),
                    updated_at=datetime.fromisoformat("2026-02-13T19:41:10.674771+00:00"),
                )
            ]

            response = client.get(f"/jobs/?filter_status=complete")

            # Verify the service was called with the correct parameters
            mock_getJobs.assert_called_once_with(
                ANY,
                GetJobsQueryParams(
                    filter_status=JobStatusEnum.COMPLETE,
                    sort_by=None,
                    sort_direction=None
                )
            )
            assert response.status_code==200

    def test_get_jobs_w_valid_sortby_sort_direction_combo_query_param(self, client, job_id):
        """Test the service was called with the correct query parameters when only sort_by and sort_direction are used"""

        with patch('backend.endpoints.core_logic.JobService.retrieve_jobs_service', new_callable=AsyncMock) as mock_getJobs:
            mock_getJobs.return_value =[
                GetJobsResponse(job_id=job_id,
                                name = "Test",
                                company_code="CMP",
                                status=JobStatusEnum.CLASSIFYING,
                                created_at=datetime.fromisoformat("2026-02-13T19:41:10.674771+00:00"),
                                updated_at=datetime.fromisoformat("2026-02-13T19:41:10.674771+00:00")
                ),
                GetJobsResponse(job_id=job_id,
                                name = "Test",
                                company_code="CMP2",
                                status=JobStatusEnum.CLASSIFYING,
                                created_at=datetime.fromisoformat("2026-02-14T01:42:54.804605+00:00"),
                                updated_at=datetime.fromisoformat("2026-02-14T01:42:54.804605+00:00")
                )
            ]

            response = client.get(f"/jobs/?sort_by=name&sort_direction=ASC")

            # Verify the service was called with the correct parameters
            mock_getJobs.assert_called_once_with(
                ANY,
                GetJobsQueryParams(
                    filter_status=None,
                    sort_by=GetJobsSortByOptions.job_name,
                    sort_direction=SortDirection.ASC
                )
            )
            assert response.status_code==200

    def test_get_jobs_w_valid_all_query_param(self, client, job_id):
        """Test the service was called with the correct query parameters when all query parameters are used"""

        with patch('backend.endpoints.core_logic.JobService.retrieve_jobs_service', new_callable=AsyncMock) as mock_getJobs:
            mock_getJobs.return_value = [
                GetJobsResponse(job_id=job_id,
                                name = "Test",
                                company_code="CMP",
                                status=JobStatusEnum.CLASSIFYING,
                                created_at=datetime.fromisoformat("2026-02-13T19:41:10.674771+00:00"),
                                updated_at=datetime.fromisoformat("2026-02-13T19:41:10.674771+00:00")
                ),
                GetJobsResponse(job_id=job_id,
                                name = "Test",
                                company_code="CMP2",
                                status=JobStatusEnum.CLASSIFYING,
                                created_at=datetime.fromisoformat("2026-02-14T01:42:54.804605+00:00"),
                                updated_at=datetime.fromisoformat("2026-02-14T01:42:54.804605+00:00")
                )
            ]

            response = client.get(f"/jobs?filter_status=complete&sort_by=name&sort_direction=ASC")

            # Verify the service was called with the correct parameters
            mock_getJobs.assert_called_once_with(
                ANY,
                GetJobsQueryParams(
                    filter_status=JobStatusEnum.COMPLETE,
                    sort_by=GetJobsSortByOptions.job_name,
                    sort_direction=SortDirection.ASC
                )
            )
            assert response.status_code==200

    def test_get_jobs_w_invalid_filter_query_param(self, client):
        """Test an error occurs when the endpoint has incorrect filter_status query parameter value"""

        with patch('backend.endpoints.core_logic.JobService.retrieve_jobs_service', new_callable=AsyncMock) as mock_getJobs:

            response = client.get(f"/jobs?filter_status=norreal")
            assert response.status_code==422

    def test_get_jobs_w_invalid_sort_by_query_param(self, client):
        """Test an error occurs when the endpoint has incorrect sort_by query parameter value"""

        with patch('backend.endpoints.core_logic.JobService.retrieve_jobs_service', new_callable=AsyncMock) as mock_getJobs:

            response = client.get(f"/jobs?sort_by=notreal&?sort_direction=ASC")
            assert response.status_code==422

    def test_get_jobs_w_invalid_sort_direction_query_param(self, client):
        """Test an error occurs when the endpoint has incorrect sort_direction query parameter value"""

        with patch('backend.endpoints.core_logic.JobService.retrieve_jobs_service', new_callable=AsyncMock) as mock_getJobs:

            response = client.get(f"/jobs?sort_by=name&sort_direction=notreal")
            assert response.status_code==422

    def test_get_jobs_w_no_sort_by_and_sort_direction_combo(self, client):
        """Test an error occurs when the endpoint has incorrect sort_direction query parameter value"""

        with patch('backend.endpoints.core_logic.JobService.retrieve_jobs_service', new_callable=AsyncMock) as mock_getJobs:

            response = client.get(f"/jobs?sort_by=name")
            assert response.status_code==422

class TestGetAllBills:
    def test_get_all_bills_success(self, client, job_id, image_id, bill_id):
        """Tests "/jobs/{job_id}/bills endpont with valid job_id """
    
        with patch('backend.endpoints.core_logic.BillService.retrieve_bills_service', new_callable=AsyncMock) as mock_get_bills:
            mock_get_bills.return_value = GetBillsResponse(data={image_id: [bill_id]})

            response = client.get(f"/jobs/{job_id}/bills")
            assert response.status_code==200

    def test_get_all_bills_job_id_failure(self, client, job_id):
        """Tests "/bills/{job_id} endpont with invalid job_id """
    
        with patch('backend.endpoints.core_logic.BillService.retrieve_bills_service', new_callable=AsyncMock) as mock_get_bills:
            wrong_job_id = uuid4()
            mock_get_bills.side_effect = ValueError(f"Job ID {wrong_job_id} not found")

            response = client.get(f"/jobs/{wrong_job_id}/bills")
            assert response.status_code==404

    def test_get_all_bills_random_failure(self, client, job_id):
        """Tests "/bills/{job_id} endpont with invalid job_id """
    
        with patch('backend.endpoints.core_logic.BillService.retrieve_bills_service', new_callable=AsyncMock) as mock_get_bills:
            wrong_job_id = uuid4()
            mock_get_bills.side_effect = Exception("Error")

            response = client.get(f"/jobs/{wrong_job_id}/bills")
            assert response.status_code==500

class TestGetBill:
    def test_get_bill_success(self, client, bill_id):
        "Tests /bill/{bill_id} endpoint with valid bill_id"

        with patch('backend.endpoints.core_logic.BillService.retrieve_bill_service', new_callable=AsyncMock) as mock_get_bill:
            mock_get_bill.return_value = GetBillResponse(
                page_start=0,
                page_end=2,
                error_message="",
                parsed_bill={},
                status=BillStatusEnum.COMPLETE,
                bill_type=UtilityType.ELECTRICITY,
                bill_type_confidence=0.95,
            )

            response = client.get(f"/bill/{bill_id}")
            assert response.status_code==200
            body = response.json()
            assert body.get("bill_type_confidence") == 0.95

    def test_get_bill_omits_confidence_when_not_set(self, client, bill_id):
        """User-added / incomplete rows: nullable DB columns; GET uses response_model_exclude_none."""
        with patch('backend.endpoints.core_logic.BillService.retrieve_bill_service', new_callable=AsyncMock) as mock_get_bill:
            mock_get_bill.return_value = GetBillResponse(
                page_start=None,
                page_end=None,
                error_message="",
                parsed_bill={},
                status=BillStatusEnum.AWAITING_CONFIRMATION,
                bill_type=None,
                bill_type_confidence=None,
            )
            response = client.get(f"/bill/{bill_id}")
            assert response.status_code == 200
            body = response.json()
            assert "bill_type_confidence" not in body

    def test_get_bill_bill_id_failure(self, client, bill_id):
        "Tests /bill/{bill_id} endpoint with invalid bill_id"

        with patch('backend.endpoints.core_logic.BillService.retrieve_bill_service', new_callable=AsyncMock) as mock_get_bill:
            wrong_bill_id = uuid4()
            mock_get_bill.side_effect = ValueError(f"Bill {wrong_bill_id} does not exist")

            response = client.get(f"/bill/{wrong_bill_id}")
            assert response.status_code==404

    def test_get_bill_random_failure(self, client, bill_id):
        "Tests /bill/{bill_id} endpoint with invalid bill_id"

        with patch('backend.endpoints.core_logic.BillService.retrieve_bill_service', new_callable=AsyncMock) as mock_get_bill:
            wrong_bill_id = uuid4()
            mock_get_bill.side_effect = Exception("Error")

            response = client.get(f"/bill/{wrong_bill_id}")
            assert response.status_code==500

class TestAddBill:
    def test_add_bill_success(self, client, job_id, image_id):
        "Tests POST /bill/ endpoint with valid post body"

        with patch('backend.endpoints.core_logic.BillService.add_bill_service', new_callable=AsyncMock) as mock_add_bill:
            mock_add_bill.return_value = None

            json = {
                    "job_id": str(job_id),
                    "image_id": str(image_id),
                    "bill_type_enum": "electricity",
                    "page_start": 6,
                    "page_end": 8
                    }

            response = client.post(f"/bill", json=json)
            assert response.status_code==201

    def test_add_bill_random_failure(self, client, job_id, image_id):
        "Tests POST /bill/ endpoint with invalid post body"

        with patch('backend.endpoints.core_logic.BillService.add_bill_service', new_callable=AsyncMock) as mock_add_bill:
            wrong_job_id = uuid4()
            mock_add_bill.side_effect = Exception("Error")

            json = {
                    "job_id": str(wrong_job_id),
                    "image_id": str(image_id),
                    "bill_type_enum": "electricity",
                    "page_start": 6,
                    "page_end": 8
                    }

            response = client.post(f"/bill", json=json)
            assert response.status_code==500

class TestDeleteBill():
    def test_delete_bill_success(self, client, bill_id):
        "Tests delete /bill/{bill_id} endpoint with valid post body"

        with patch('backend.endpoints.core_logic.BillService.delete_bill_service', new_callable=AsyncMock) as mock_add_bill:
            mock_add_bill.return_value = None

            response = client.delete(f"/bill/{bill_id}")
            assert response.status_code==204

    def test_delete_bill_random_failure(self, client, bill_id):
        "Tests DELETE /bill/{bill_id} endpoint with invalid post body"

        with patch('backend.endpoints.core_logic.BillService.delete_bill_service', new_callable=AsyncMock) as mock_add_bill:
            wrong_bill_id = uuid4()
            mock_add_bill.side_effect = Exception("Error")

            response = client.delete(f"/bill/{wrong_bill_id}")
            assert response.status_code==500

class TestUpdateBill:
    def test_update_bill_success(self, client, job_id):
        """Test successful update of a bill"""
        bill_id = str(uuid4())
        request_data = {
            "bill_type_enum": "electricity",
            "bill_split": [0, 5],
            "parsed_bill": {"total_charges": 100.50}
        }
        
        with patch('backend.endpoints.core_logic.BillService.update_bill_service', new_callable=AsyncMock) as mock_update:
            mock_update.return_value = None
            
            response = client.patch(f"/jobs/{job_id}/bills/{bill_id}", json=request_data)
            
            assert response.status_code == 204
            mock_update.assert_called_once()

    def test_update_bill_with_type_confidence(self, client, job_id):
        """PATCH may set classification confidence together with type."""
        bill_id = str(uuid4())
        request_data = {
            "bill_type_enum": "gas",
            "bill_type_confidence": 0.82,
        }
        with patch('backend.endpoints.core_logic.BillService.update_bill_service', new_callable=AsyncMock) as mock_update:
            mock_update.return_value = None
            response = client.patch(f"/jobs/{job_id}/bills/{bill_id}", json=request_data)
            assert response.status_code == 204
            mock_update.assert_called_once()

    def test_update_bill_partial_update(self, client, job_id):
        """Test update with only some fields"""
        bill_id = str(uuid4())
        request_data = {
            "bill_type_enum": "water"
        }
        
        with patch('backend.endpoints.core_logic.BillService.update_bill_service', new_callable=AsyncMock) as mock_update:
            mock_update.return_value = None
            
            response = client.patch(f"/jobs/{job_id}/bills/{bill_id}", json=request_data)
            
            assert response.status_code == 204
            mock_update.assert_called_once()

    def test_update_bill_not_found(self, client, job_id):
        """Test update returns 404 when bill not found"""
        bill_id = str(uuid4())
        request_data = {"bill_type_enum": "electricity"}
        
        with patch('backend.endpoints.core_logic.BillService.update_bill_service', new_callable=AsyncMock) as mock_update:
            mock_update.side_effect = ValueError("Bill not found")
            
            response = client.patch(f"/jobs/{job_id}/bills/{bill_id}", json=request_data)
            
            assert response.status_code == 404
            assert "detail" in response.json()

    def test_update_bill_server_error(self, client, job_id):
        """Test update returns 500 on server error"""
        bill_id = str(uuid4())
        request_data = {"bill_type_enum": "electricity"}
        
        with patch('backend.endpoints.core_logic.BillService.update_bill_service', new_callable=AsyncMock) as mock_update:
            mock_update.side_effect = Exception("Database error")
            
            response = client.patch(f"/jobs/{job_id}/bills/{bill_id}", json=request_data)
            
            assert response.status_code == 500
            assert "detail" in response.json()

    def test_update_bill_invalid_schema(self, client, job_id):
        """Test update with invalid schema"""
        bill_id = str(uuid4())
        invalid_requests = [
            {"bill_type_enum": "invalid_type"},  # Invalid enum value
            {"bill_split": [0, 5, 10]},  # Invalid tuple length
            {"bill_type_confidence": 1.5},  # Above 1.0
            {"bill_type_confidence": -0.1},  # Below 0.0
        ]
        
        for invalid_data in invalid_requests:
            response = client.patch(f"/jobs/{job_id}/bills/{bill_id}", json=invalid_data)
            assert response.status_code == 422

class TestGetImage:
    def test_get_image_sucess(self, client, image_id, mock_pdf_content):
        "Tests /image/{image_id} endpoint with valid image_id"

        with patch('backend.endpoints.core_logic.ImageService.retrieve_image_service', new_callable=AsyncMock) as mock_get_image:
            mock_get_image.return_value = ("mock_pdf_content", mock_pdf_content)

            response = client.get(f"/image/{image_id}")
            assert 'X-Pdf-Name' in response.headers
            assert response.headers['X-Pdf-Name'] == 'mock_pdf_content'
            assert response.status_code==200

    def test_get_image_image_id_failure(self, client, image_id):
        "Tests /image/{image_id} endpoint with valid image_id"

        with patch('backend.endpoints.core_logic.ImageService.retrieve_image_service', new_callable=AsyncMock) as mock_get_image:
            wrong_image_id = uuid4()
            mock_get_image.side_effect = ValueError(f"Image id {wrong_image_id} does not exist")

            response = client.get(f"/image/{wrong_image_id}")
            
            assert response.status_code==404

    def test_get_image_random_failure(self, client, image_id):
        "Tests /image/{image_id} endpoint with valid image_id"

        with patch('backend.endpoints.core_logic.ImageService.retrieve_image_service', new_callable=AsyncMock) as mock_get_image:
            wrong_image_id = uuid4()
            mock_get_image.side_effect = Exception("Error")

            response = client.get(f"/image/{wrong_image_id}")
            
            assert response.status_code==500

class TestAddUser:
    def test_create_user_success(self, client):
        """ Tests to make sure a user can be added """
        with patch("backend.endpoints.core_logic.UserService.create_user_service", new_callable=AsyncMock) as mock_create_user:
            mock_create_user.return_value = {"user_id": '0753c506-ea28-4310-969d-c55b59932c8e'}

            request_data = {"email": "test@example.com", "password": "password", "first_name": "Bill", "last_name": "Rogers"}
            resp = client.post(f'/user',
                               json=request_data)
            
            assert resp.status_code == 201

    def test_create_user_invalid_post_body(self, client):
        """ Tests to make sure the post body is correct """
        with patch("backend.endpoints.core_logic.UserService.create_user_service", new_callable=AsyncMock) as mock_create_user:
            mock_create_user.side_effect = None

            request_data = {"email": "test@example.com", "password": "", "first_name": "Bill", "last_name": "Rogers"}
            resp = client.post(f'/user',
                               json=request_data)
            
            assert resp.status_code == 401

    def test_create_user_duplicate_email(self, client):
        """ Tests to make sure the post body is correct """
        with patch("backend.endpoints.core_logic.UserService.create_user_service", new_callable=AsyncMock) as mock_create_user:
            mock_create_user.side_effect = DuplicateEmailError("Duplicate email")

            request_data = {"email": "test@example.com", "password": "usyfb", "first_name": "Bill", "last_name": "Rogers"}
            resp = client.post(f'/user',
                               json=request_data)
            
            assert resp.status_code == 409

    def test_create_user_server_failure(self, client):
        """ Tests to make sure status code 500 is called when there is a server failure """
        with patch("backend.endpoints.core_logic.UserService.create_user_service", new_callable=AsyncMock) as mock_create_user:
            mock_create_user.side_effect = Exception("Error adding user")

            request_data = {"email": "test@example.com", "password": "password", "first_name": "Bill", "last_name": "Rogers"}
            resp = client.post(f'/user',
                               json=request_data)
            
            assert resp.status_code == 500

class TestUserLogin:
    def test_login_success(self, client):
        """ Tests to make sure a user can login """
        with patch("backend.endpoints.core_logic.UserService.login_service", new_callable=AsyncMock) as mock_login:
            mock_login.return_value = TokenResponse(access_token="test_token")

            request_data = {"email": "test@example.com", "password": "password"}
            resp = client.post('/auth/login',
                               json=request_data)
            
            assert resp.status_code == 200 

    def test_login_invalid_credentials(self, client):
        """ Tests to make sure a user with invalid credentials can't login """
        with patch("backend.endpoints.core_logic.UserService.login_service", new_callable=AsyncMock) as mock_login:
            mock_login.side_effect = ValueError("Invalid credentials")

            request_data = {"email": "test@example.com", "password": "fakepassword"}
            resp = client.post('/auth/login',
                               json=request_data)
            
            assert resp.status_code == 401

    def test_login_server_failure(self, client):
        """ Tests to make sure status code 500 is called when there is a server failure """
        with patch("backend.endpoints.core_logic.UserService.login_service", new_callable=AsyncMock) as mock_login:
            mock_login.side_effect = Exception("Error generating jwt token")

            request_data = {"email": "test@example.com", "password": "password"}
            resp = client.post('/auth/login',
                               json=request_data)
            
            assert resp.status_code == 500

class TestUpdateUser:
    def test_verify_user_success(self, client, user_id):
        """ Tests to make sure a user's account can can be verified """
        with patch("backend.endpoints.core_logic.UserService.verify_user_account_service", new_callable=AsyncMock) as mock_update_user:
            mock_update_user.return_value = None

            request_data = {"email": "test@example.com", "is_valid": True}
            resp = client.patch(f'/admin/user/{user_id}/verify',
                               json=request_data)

            assert resp.status_code == 204

    def test_verify_user_failure(self, client, user_id):
        """ Tests to make sure a ValueError is raised when the user does not exist """
        with patch("backend.endpoints.core_logic.UserService.verify_user_account_service", new_callable=AsyncMock) as mock_update_user:
            mock_update_user.side_effect = ValueError("User does not exist")

            request_data = {"email": "test@example.com", "is_valid": True}
            resp = client.patch(f'/admin/user/{user_id}/verify',
                               json=request_data)
            
            assert resp.status_code == 404

    def test_verify_user_server_failure(self, client, user_id):
        """ Tests to make sure an Exception is raised when there is a server error """
        with patch("backend.endpoints.core_logic.UserService.verify_user_account_service", new_callable=AsyncMock) as mock_update_user:
            mock_update_user.side_effect = Exception("Server failure")

            request_data = {"email": "test@example.com", "is_valid": True}
            resp = client.patch(f'/admin/user/{user_id}/verify',
                               json=request_data)
            
            assert resp.status_code == 500
    
    def test_update_user_role_success(self, client, user_id):
        """ Tests to make sure a user's role can be updated """
        with patch("backend.endpoints.core_logic.UserService.update_role_service", new_callable=AsyncMock) as mock_update_user:
            mock_update_user.return_value = None

            request_data = {"email": "test@example.com", "role": "admin"}
            resp = client.patch(f'/admin/user/{user_id}/role',
                               json=request_data)
            
            assert resp.status_code == 204

    def test_update_user_role_failure(self, client, user_id):
        """ Tests to make sure a ValueError is raised when the user does not exist """
        with patch("backend.endpoints.core_logic.UserService.update_role_service", new_callable=AsyncMock) as mock_update_user:
            mock_update_user.side_effect = ValueError("User does not exist")

            request_data = {"email": "test@example.com", "is_valid": True}
            resp = client.patch(f'/admin/user/{user_id}/role',
                               json=request_data)
            
            assert resp.status_code == 404

    def test_update_user_role_not_verified(self, client, user_id):
        """ Tests to make sure a NotVerifiedError is raised when the user is not verifed """
        with patch("backend.endpoints.core_logic.UserService.update_role_service", new_callable=AsyncMock) as mock_update_user:
            mock_update_user.side_effect = NotVerifiedError("Not verified")

            request_data = {"email": "test@example.com", "is_valid": True}
            resp = client.patch(f'/admin/user/{user_id}/role',
                               json=request_data)
            
            assert resp.status_code == 403

    def test_update_user_role_server_failure(self, client, user_id,):
        """ Tests to make sure an Exception is raised when there is a server error """
        with patch("backend.endpoints.core_logic.UserService.update_role_service", new_callable=AsyncMock) as mock_update_user:
            mock_update_user.side_effect = Exception("Server failure")

            request_data = {"email": "test@example.com", "is_valid": True}
            resp = client.patch(f'/admin/user/{user_id}/role',
                               json=request_data)
            
            assert resp.status_code == 500

    def test_update_forgot_password_success(self, client, user_id):
        """ Tests to make sure a reset_password field can be updated """
        with patch("backend.endpoints.core_logic.UserService.forgot_password_service", new_callable=AsyncMock) as mock_update_user:
            mock_update_user.return_value = None

            request_data = {"email": "test@example.com"}
            resp = client.patch(f'user/forgot_password',
                               json=request_data)
            
            assert resp.status_code == 204

    def test_update_forgot_password_failure(self, client, user_id):
        """ Tests to make sure a ValueError is raised when the user does not exist """
        with patch("backend.endpoints.core_logic.UserService.update_role_service", new_callable=AsyncMock) as mock_update_user:
            mock_update_user.side_effect = ValueError("User does not exist")

            request_data = {"email": "test@example.com", "is_valid": True}
            resp = client.patch(f'/admin/user/{user_id}/role',
                               json=request_data)
            
            assert resp.status_code == 404

    def test_update_forgot_password_server_failure(self, client):
        """ Tests to make sure an Exception is raised when there is a server error """
        with patch("backend.endpoints.core_logic.UserService.forgot_password_service", new_callable=AsyncMock) as mock_update_user:
            mock_update_user.side_effect = Exception("Server failure")

            request_data = {"email": "test@example.com"}
            resp = client.patch(f'/user/forgot_password',
                               json=request_data)
            
            assert resp.status_code == 500

    def test_generate_temp_password_success(self, client, user_id):
        """ Tests to make sure an admin can update the password field with a temp password and increment session_token field """
        with patch("backend.endpoints.core_logic.UserService.create_temp_password_service", new_callable=AsyncMock) as mock_update_user:
            mock_update_user.return_value = {"temporary_password": "yshjbd"}

            resp = client.post(f'/admin/user/{user_id}/reset_password')
            
            assert resp.status_code == 200

    def test_generate_temp_password_failure(self, client, user_id):
        """ Tests to make sure a ValueError is raised when the user does not exist """
        with patch("backend.endpoints.core_logic.UserService.create_temp_password_service", new_callable=AsyncMock) as mock_update_user:
            mock_update_user.side_effect = ValueError("User does not exist")

            resp = client.post(f'/admin/user/{user_id}/reset_password')
            
            assert resp.status_code == 404
    
    def test_generate_temp_password_not_verified(self, client, user_id):
        """ Tests to make sure a NotVerifedError is raised when the user is not verified """
        with patch("backend.endpoints.core_logic.UserService.create_temp_password_service", new_callable=AsyncMock) as mock_update_user:
            mock_update_user.side_effect = NotVerifiedError("Not verified")

            resp = client.post(f'/admin/user/{user_id}/reset_password')
            
            assert resp.status_code == 403

    def test_generate_generate_temp_password_session_failure(self, client, user_id):
        """ Tests to make sure an Exception is raised when there is a server error """
        with patch("backend.endpoints.core_logic.UserService.create_temp_password_service", new_callable=AsyncMock) as mock_update_user:
            mock_update_user.side_effect = Exception("Server failure")

            resp = client.post(f'/admin/user/{user_id}/reset_password')
            
            assert resp.status_code == 500

    def test_update_reset_password_success(self, client, user_id):
        """ Tests to make sure a user can update the password field with a new password"""
        with patch("backend.endpoints.core_logic.UserService.reset_password_service", new_callable=AsyncMock) as mock_update_user:
            mock_update_user.return_value = None

            request_data = {"new_password": "secure_password"}
            resp = client.patch('/user/reset_password',
                                json=request_data)
            
            assert resp.status_code == 204

    def test_update_reset_password_failure(self, client):
        """ Tests to make sure an ValueError is raised when the user does not exist """
        with patch("backend.endpoints.core_logic.UserService.reset_password_service", new_callable=AsyncMock) as mock_update_user:
            mock_update_user.side_effect = ValueError("User does not exist")

            request_data = {"new_password": "secure_password"}
            resp = client.patch('/user/reset_password',
                                json=request_data)
            
            assert resp.status_code == 404

    def test_update_reset_password_server_failure(self, client):
        """ Tests to make sure an Exception is raised when there is a server error """
        with patch("backend.endpoints.core_logic.UserService.reset_password_service", new_callable=AsyncMock) as mock_update_user:
            mock_update_user.side_effect = Exception("Server failure")

            request_data = {"new_password": "secure_password"}
            resp = client.patch('/user/reset_password',
                                json=request_data)
            
            assert resp.status_code == 500
    
    def test_update_all_user_info_success(self, client):
        """ Tests to make sure user can successfully update his/her info """
        with patch("backend.endpoints.core_logic.UserService.update_user_info_service", new_callable=AsyncMock) as mock_update_user:
            mock_update_user.return_value = None

            request_data = {"first_name": "new", "last_name": "new", "email": "new@gmail.com"}
            resp = client.patch('/user/me',
                                json=request_data
                                )
            
            assert resp.status_code == 204

    def test_update_some_user_info_success(self, client):
        """ Tests to make sure user can successfully update only some of his/her info """
        with patch("backend.endpoints.core_logic.UserService.update_user_info_service", new_callable=AsyncMock) as mock_update_user:
            mock_update_user.return_value = None

            request_data = {"first_name": "new", "last_name": "new"}
            resp = client.patch('/user/me',
                                json=request_data
                                )
            
            assert resp.status_code == 204
    
    def test_update_user_info_failure(self, client):
        """ Tests to make sure ValueError is raised when user does not exist """
        with patch("backend.services.user_service.UserService.update_user_info_service", new_callable=AsyncMock) as mock_update_user:
            mock_update_user.side_effect = ValueError("User does not exist")

            request_data = {"first_name": "new", "last_name": "new", "email": "new@gmail.com"}
            resp = client.patch('/user/me',
                                json=request_data
                                )
            
            assert resp.status_code == 404

    def test_update_user_info_duplicate_email(self, client):
        """ Tests to make sure DuplicateEmailError is raised when user does not exist """
        with patch("backend.services.user_service.UserService.update_user_info_service", new_callable=AsyncMock) as mock_update_user:
            mock_update_user.side_effect = DuplicateEmailError("Duplicate email")

            request_data = {"first_name": "new", "last_name": "new"}
            resp = client.patch('/user/me',
                                json=request_data
                                )
            
            assert resp.status_code == 409

    def test_update_server_failure(self, client):
        """ Tests to make sure Exception is raised on a server failure"""
        with patch("backend.services.user_service.UserService.update_user_info_service", new_callable=AsyncMock) as mock_update_user:
            mock_update_user.side_effect = Exception("Server failure")

            request_data = {"first_name": "new", "last_name": "new"}
            resp = client.patch('/user/me',
                                json=request_data
                                )
            
            assert resp.status_code == 500

    def test_update_user_password_success(self, client):
        """ Tests to make sure user can successfully update password from profile """
        with patch("backend.endpoints.core_logic.UserService.update_user_password_service", new_callable=AsyncMock) as mock_update_password:
            mock_update_password.return_value = None

            request_data = {"current_password": "old_password", "new_password": "new_password"}
            resp = client.patch("/user/me/password", json=request_data)

            assert resp.status_code == 204

    def test_update_user_password_invalid_credentials(self, client):
        """ Tests to make sure invalid current password is surfaced correctly """
        with patch("backend.services.user_service.UserService.update_user_password_service", new_callable=AsyncMock) as mock_update_password:
            mock_update_password.side_effect = ValueError("Invalid user")

            request_data = {"current_password": "old_password", "new_password": "new_password"}
            resp = client.patch("/user/me/password", json=request_data)

            assert resp.status_code == 404

    def test_update_user_password_server_failure(self, client):
        """ Tests to make sure password update returns 500 on server failure """
        with patch("backend.services.user_service.UserService.update_user_password_service", new_callable=AsyncMock) as mock_update_password:
            mock_update_password.side_effect = Exception("Server failure")

            request_data = {"current_password": "old_password", "new_password": "new_password"}
            resp = client.patch("/user/me/password", json=request_data)

            assert resp.status_code == 500

class TestDeleteUser:
    def test_delete_success(self, client, user_id):
         """ Tests to make sure an admin can delete a user """
         with patch("backend.endpoints.core_logic.UserService.delete_user_service", new_callable=AsyncMock) as mock_delete_user:
            mock_delete_user.return_value = None

            resp = client.delete(f'/admin/user/{user_id}')            
            assert resp.status_code == 204

    def test_delete_server_failure(self, client, user_id):
        """ Tests to make sure status code 500 is called when there is a server failure """
        with patch("backend.endpoints.core_logic.UserService.delete_user_service", new_callable=AsyncMock) as mock_delete_user:
            mock_delete_user.side_effect = Exception("Error updating user")

            resp = client.delete(f'/admin/user/{user_id}')
            
            assert resp.status_code == 500

class GetUsers:
    def test_get_users_success(self, client, user_id):
        """ Tests to make sure an admin can get users with default query params """
        with patch("backend.endpoints.core_logic.UserService.get_users_service", new_callable=AsyncMock) as mock_get_users:
            mock_get_users.return_value = [GetUsersResponse(id=user_id,
                                                            first_name="John",
                                                            last_name="Doe",
                                                            role=RoleEnum.USER,
                                                            reset_password=False,
                                                            is_active=False)]

            resp = client.get("/admin/users")

            assert resp.status_code == 200
            mock_get_users.assert_awaited_once()
            assert mock_get_users.await_args is not None
            passed_query_params = mock_get_users.await_args.args[1]
            assert passed_query_params == GetUsersQueryParams(
                is_active=None,
                role=None,
                reset_password=None,
                sort_by=None,
                sort_direction=None,
            )

    def test_get_users_with_query_params_success(self, client, user_id):
        """ Tests to make sure query params are parsed and passed to the service """
        with patch("backend.endpoints.core_logic.UserService.get_users_service", new_callable=AsyncMock) as mock_get_users:
            mock_get_users.return_value = [GetUsersResponse(id=user_id,
                                                            first_name="Jane",
                                                            last_name="Doe",
                                                            role=RoleEnum.ADMIN,
                                                            reset_password=True,
                                                            is_active=True)]

            resp = client.get("/admin/users?is_active=true&role=admin&reset_password=true&sort_by=first_name&sort_direction=ASC")

            assert resp.status_code == 200
            mock_get_users.assert_awaited_once()
            assert mock_get_users.await_args is not None
            passed_query_params = mock_get_users.await_args.args[1]
            assert passed_query_params == GetUsersQueryParams(
                is_active=True,
                role=RoleEnum.ADMIN,
                reset_password=True,
                sort_by=GetUsersSortByOptions.first_name,
                sort_direction=SortDirection.ASC,
            )

    def test_get_users_invalid_query_params(self, client):
        """ Tests to make sure invalid query params are rejected """
        resp = client.get("/admin/users?sort_by=first_name")
        assert resp.status_code == 422

    def test_get_users_server_failure(self, client):
        """ Tests to make sure an admin gets a 500 when retrieval fails """
        with patch("backend.endpoints.core_logic.UserService.get_users_service", new_callable=AsyncMock) as mock_get_users:
            mock_get_users.side_effect = Exception("Error retrieving users")

            resp = client.get("/admin/users")

            assert resp.status_code == 500

class TestGetUser:
    def test_get_user_success(self, client, user_id):
        """ Tests to make sure a user can get their information """
        with patch("backend.endpoints.core_logic.UserService.get_user_service", new_callable=AsyncMock) as mock_get_user:
            mock_get_user.return_value = GetUserResponse(first_name="John", 
                                                         last_name="Doe", 
                                                         email = "test@example.com",
                                                         must_change_password=False)

            resp = client.get(f'/user/me')
            
            assert resp.status_code == 200

    def test_get_user_server_failure(self, client):
        """ Tests to make sure an Exception is raised when there is a server error """
        with patch("backend.endpoints.core_logic.UserService.get_user_service", new_callable=AsyncMock) as mock_get_user:
            mock_get_user.side_effect = Exception("Server failure")

            resp = client.get(f'/user/me')
            
            assert resp.status_code == 500
