"""
Unit tests for backend/endpoints/core_logic.py
Tests status codes, headers, response structure, and idempotency.
Does NOT test business logic.
Run with: pytest tests/backend/endpoints/test_core_logic.py -v
"""

from io import BytesIO
from unittest.mock import patch, AsyncMock
from uuid import UUID, uuid4
import pytest
from datetime import datetime

from fastapi.testclient import TestClient

from backend.endpoints.core_logic import app
from backend.endpoints.schemas import (
    ClassifyPdfResponse, ParseBillsResponse, ParsedBillData, JobResponse,
    FilterBillResponse, GetJobsQueryParams,
    SortByOptions, SortDirection, GetJobsResponse, GetBillResponse,
    GetBillsResponse, RetryJobResponse
)
from backend.models.bill_keywords import UtilityType
from backend.db_models.jobs import JobStatusEnum 
from backend.db_models.bills import BillStatusEnum
from backend.endpoints.server import MAX_UPLOAD_LIMIT


@pytest.fixture
def mock_redis():
    """Shared async Redis double; override `.set.return_value` etc. per test when needed."""
    m = AsyncMock()
    m.set.return_value = True
    m.get.return_value = None
    m.delete.return_value = 1
    return m


@pytest.fixture
def client(mock_redis):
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
def user_id():
    return "42349368-bdad-4a9b-8775-2039d3228c98"

@pytest.fixture
def job_id():
    return "8e9d581e-f4dd-40fd-a886-7f8c0326f4ea"

@pytest.fixture
def bill_id():
    return "9f8d581e-f3ee-40fd-b836-2f8d0221f6ea"

@pytest.fixture
def image_id():
    return "2f4d411d-d4ff-00dd-c936-4a8c0001f6aa"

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
                data={"name": "test_name", "company_code": "TEST", "year": 2024},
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
                    data={"name": "test_name", "company_code": "TEST", "year": 2024},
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
                data={"name": "test_name", "company_code": "TEST", "year": 2024},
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
                data={"name": "test_name", "company_code": "TEST", "year": 2024},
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
                data={"name": "test_name", "company_code": "TEST", "year": 2024},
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
                data={"name": "test_name", "company_code": "TEST", "year": 2024},
                files=[
                    ("files", ("file1.pdf", BytesIO(mock_pdf_content), "application/pdf")),
                    ("files", ("file1.pdf", BytesIO(mock_pdf_content), "application/pdf"))
                ],
                headers={"Idempotency-Key": str(uuid4())},
            )
            
            assert response.status_code == 422

    def test_handles_multiple_files(self, client, mock_pdf_content):
        with patch('backend.services.job_service.JobService.create_job_service', new_callable=AsyncMock) as mock_service:
            file1_id = uuid4()
            file2_id = uuid4()
            mock_service.return_value = JobResponse(data={
                file1_id: ClassifyPdfResponse(error=False, info={}),
                file2_id: ClassifyPdfResponse(error=False, info={})
            })

            response = client.post(
                "/jobs",
                data={"name": "test_name", "company_code": "TEST", "year": 2024},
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

    def test_response_structure_has_required_fields(self, client, mock_pdf_content):
        with patch('backend.services.job_service.JobService.create_job_service', new_callable=AsyncMock) as mock_service:
            test_id = uuid4()
            mock_service.return_value = JobResponse(data={
                test_id: ClassifyPdfResponse(error=False, info={})
            })
            
            response = client.post(
                "/jobs",
                data={"name": "test_name", "company_code": "TEST", "year": 2024},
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
    
    def test_returns_500_with_detail(self, client, mock_pdf_content):
        with patch('backend.services.job_service.JobService.create_job_service', new_callable=AsyncMock) as mock_service:
            mock_service.side_effect = Exception("Service error")
            
            response = client.post(
                "/jobs",
                data={"name": "test_name", "company_code": "TEST", "year": 2024},
                files={"files": ("test.pdf", BytesIO(mock_pdf_content), "application/pdf")},
                headers={"Idempotency-Key": str(uuid4())},
            )
            
            assert response.status_code == 500
            assert "detail" in response.json()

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
            json=[image_id],
        )
        assert response.status_code == 422

    def test_returns_422_when_body_is_not_list(self, client, job_id, image_id):
        response = client.post(
            f"/jobs/{job_id}/classification/retry",
            json={"image_ids": [image_id]},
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
                json=[image_id, image_id],
            )

            assert response.status_code == 200
            mock_retry.assert_called_once()
            args = mock_retry.call_args.args
            assert len(args[0]) == 1
            assert args[0][0] == UUID(image_id)
            assert args[1] == UUID(job_id)

    def test_returns_200_with_response_shape(self, client, job_id, image_id):
        """Useful when mock returns non-empty data: ensures serialization matches RetryJobResponse."""
        test_image = UUID(image_id)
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
                json=[image_id],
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
    def test_returns_207(self, client, job_id, image_id, bill_id):
        request_data = [
            {
                "image_id": image_id,
                "bill_ids": [bill_id]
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
    
    def test_returns_422_without_idempotency_key(self, client, job_id, image_id, bill_id):
        request_data = [
            {
                "image_id": image_id,
                "bill_ids": [bill_id]
            }
        ]
        
        response = client.post(f"/jobs/{job_id}/parse", json=request_data)
        # FastAPI returns 422 for missing required header parameters
        assert response.status_code == 422

    def test_returns_409_when_idempotency_lock_not_acquired(self, client, mock_redis, job_id, image_id, bill_id):
        """Concurrent duplicate: Redis SET NX fails → 409, no second parse."""
        request_data = [
            {"image_id": image_id, "bill_ids": [bill_id]}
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
    
    def test_returns_500_with_detail(self, client, job_id, image_id, bill_id):
        request_data = [
            {
                "image_id": image_id,
                "bill_ids": [bill_id]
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
    
    def test_parsed_bill_has_required_fields(self, client, job_id, image_id, bill_id):
        """Verify parsed bill response has required fields"""
        request_data = [
            {
                "image_id": image_id,
                "bill_ids": [bill_id]
            }
        ]
        
        from backend.endpoints.schemas import ParsePdfResult
        image_uuid = UUID(image_id)
        bill_uuid = UUID(bill_id)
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
    
    def test_valid_parse_request_structure(self, client, job_id, image_id, bill_id):
        """Test valid parse request with correct schema"""
        request_data = [
            {
                "image_id": image_id,
                "bill_ids": [bill_id]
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
    
    def test_invalid_parse_request_missing_field(self, client, job_id, image_id):
        """Test parse request rejects missing bill_ids"""
        request_data = [
            {
                "image_id": image_id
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
    
    def test_invalid_parse_request_wrong_bill_type_format(self, client, job_id, bill_id):
        """Test parse request rejects image_id as string instead of UUID"""
        request_data = [
            {
                "image_id": "not-a-uuid",  # Wrong: should be valid UUID
                "bill_ids": [bill_id]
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
    
    def test_invalid_parse_request_wrong_split_type(self, client, job_id, image_id):
        """Test parse request rejects bill_ids as string instead of array"""
        request_data = [
            {
                "image_id": image_id,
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
    def test_get_jobs_success(self, client):
        """Test /jobs/{user_id} endpoint returns list of jobs when user_id exists"""
        user_id = "42349368-bdad-4a9b-8775-2039d3228c99"

        with patch('backend.endpoints.core_logic.JobService.retrieve_jobs_service', new_callable=AsyncMock) as mock_getJobs:
            mock_getJobs.return_value = [
                GetJobsResponse(
                    job_id=UUID("42349368-bdad-4a9b-8775-2039d3228c99"),
                    name="Test Job",
                    year=2026,
                    company_code="CMP",
                    status=JobStatusEnum.CLASSIFYING,
                    created_at=datetime.fromisoformat("2026-02-13T19:41:10.674771+00:00"),
                    updated_at=datetime.fromisoformat("2026-02-13T19:41:10.674771+00:00")
                ),
                GetJobsResponse(
                    job_id=UUID("7a580aba-20d5-49c5-b7c4-c0afda9b4c6e"),
                    name="Test Job 2",
                    year=2026,
                    company_code="CMP2",
                    status=JobStatusEnum.CLASSIFYING,
                    created_at=datetime.fromisoformat("2026-02-14T01:42:54.804605+00:00"),
                    updated_at=datetime.fromisoformat("2026-02-14T01:42:54.804605+00:00")
                )
            ]

            response = client.get(f"/jobs/{user_id}")
            assert response.status_code==200

    def test_get_jobs_failure(self, client):
        """Test /jobs/{user_id} endpoint returns an error when user_id does not exist"""
        user_id = "42349368-bdad-4a9b-8775-2039d3228c98"

        with patch('backend.endpoints.core_logic.JobService.retrieve_jobs_service', new_callable=AsyncMock) as mock_getJobs:
            wrong_user_id = user_id.replace('0', '1')
            mock_getJobs.side_effect = ValueError(f"User {wrong_user_id} not found")

            response = client.get(f"/jobs/{wrong_user_id}")
            assert response.status_code==404

    def test_get_jobs_random_failure(self, client, user_id):
        """Test /jobs/{user_id} endpoint returns an error when user_id does not exist"""

        with patch('backend.endpoints.core_logic.JobService.retrieve_jobs_service', new_callable=AsyncMock) as mock_getJobs:
            wrong_user_id = user_id.replace('0', '1')
            mock_getJobs.side_effect = Exception("Error")

            response = client.get(f"/jobs/{wrong_user_id}")
            assert response.status_code==500
            
    def test_get_jobs_w_valid_filter_query_param(self, client, user_id):
        """Test the service was called with the correct query parameters when only filter_status is used"""

        with patch('backend.endpoints.core_logic.JobService.retrieve_jobs_service', new_callable=AsyncMock) as mock_getJobs:
            mock_getJobs.return_value = [
                GetJobsResponse(
                    job_id=UUID("42349368-bdad-4a9b-8775-2039d3228c99"),
                    name="Test Job",
                    year=2026,
                    company_code="CMP",
                    status=JobStatusEnum.COMPLETE,
                    created_at=datetime.fromisoformat("2026-02-13T19:41:10.674771+00:00"),
                    updated_at=datetime.fromisoformat("2026-02-13T19:41:10.674771+00:00"),
                )
            ]

            response = client.get(f"/jobs/{user_id}?filter_status=complete")

            # Verify the service was called with the correct parameters
            mock_getJobs.assert_called_once_with(
                UUID(user_id), 
                GetJobsQueryParams(
                    filter_status=JobStatusEnum.COMPLETE,
                    sort_by=None,
                    sort_direction=None
                )
            )
            assert response.status_code==200

    def test_get_jobs_w_valid_sortby_sort_direction_combo_query_param(self, client, user_id):
        """Test the service was called with the correct query parameters when only sort_by and sort_direction are used"""

        with patch('backend.endpoints.core_logic.JobService.retrieve_jobs_service', new_callable=AsyncMock) as mock_getJobs:
            mock_getJobs.return_value [
                GetJobsResponse(
                    job_id=UUID("42349368-bdad-4a9b-8775-2039d3228c99"),
                    name="Test Job",
                    year=2026,
                    company_code="CMP",
                    status=JobStatusEnum.CLASSIFYING,
                    created_at=datetime.fromisoformat("2026-02-13T19:41:10.674771+00:00"),
                    updated_at=datetime.fromisoformat("2026-02-13T19:41:10.674771+00:00")
                ),
                GetJobsResponse(
                    job_id=UUID("7a580aba-20d5-49c5-b7c4-c0afda9b4c6e"),
                    name="Test Job 2",
                    year=2027,
                    company_code="CMP2",
                    status=JobStatusEnum.CLASSIFYING,
                    created_at=datetime.fromisoformat("2026-02-14T01:42:54.804605+00:00"),
                    updated_at=datetime.fromisoformat("2026-02-14T01:42:54.804605+00:00")
                )
            ]

            response = client.get(f"/jobs/{user_id}?sort_by=year&sort_direction=ASC")

            # Verify the service was called with the correct parameters
            mock_getJobs.assert_called_once_with(
                UUID(user_id), 
                GetJobsQueryParams(
                    filter_status=None,
                    sort_by=SortByOptions.year,
                    sort_direction=SortDirection.ASC
                )
            )
            assert response.status_code==200

    def test_get_jobs_w_valid_all_query_param(self, client, user_id):
        """Test the service was called with the correct query parameters when all query parameters are used"""

        with patch('backend.endpoints.core_logic.JobService.retrieve_jobs_service', new_callable=AsyncMock) as mock_getJobs:
            mock_getJobs.return_value = [
                GetJobsResponse(
                    job_id=UUID("42349368-bdad-4a9b-8775-2039d3228c99"),
                    name="Test Job",
                    year=2026,
                    company_code="CMP",
                    status=JobStatusEnum.CLASSIFYING,
                    created_at=datetime.fromisoformat("2026-02-13T19:41:10.674771+00:00"),
                    updated_at=datetime.fromisoformat("2026-02-13T19:41:10.674771+00:00")
                ),
                GetJobsResponse(
                    job_id=UUID("7a580aba-20d5-49c5-b7c4-c0afda9b4c6e"),
                    name="Test Job 2",
                    year=2027,
                    company_code="CMP2",
                    status=JobStatusEnum.CLASSIFYING,
                    created_at=datetime.fromisoformat("2026-02-14T01:42:54.804605+00:00"),
                    updated_at=datetime.fromisoformat("2026-02-14T01:42:54.804605+00:00")
                )
            ]

            response = client.get(f"/jobs/{user_id}?filter_status=complete&sort_by=year&sort_direction=ASC")

            # Verify the service was called with the correct parameters
            mock_getJobs.assert_called_once_with(
                UUID(user_id), 
                GetJobsQueryParams(
                    filter_status=JobStatusEnum.COMPLETE,
                    sort_by=SortByOptions.year,
                    sort_direction=SortDirection.ASC
                )
            )
            assert response.status_code==200

    def test_get_jobs_w_invalid_filter_query_param(self, client, user_id):
        """Test an error occurs when the endpoint has incorrect filter_status query parameter value"""

        with patch('backend.endpoints.core_logic.JobService.retrieve_jobs_service', new_callable=AsyncMock) as mock_getJobs:

            response = client.get(f"/jobs/{user_id}?filter_status=norreal")
            assert response.status_code==422

    def test_get_jobs_w_invalid_sort_by_query_param(self, client, user_id):
        """Test an error occurs when the endpoint has incorrect sort_by query parameter value"""

        with patch('backend.endpoints.core_logic.JobService.retrieve_jobs_service', new_callable=AsyncMock) as mock_getJobs:

            response = client.get(f"/jobs/{user_id}?sort_by=notreal&?sort_direction=ASC")
            assert response.status_code==422

    def test_get_jobs_w_invalid_sort_direction_query_param(self, client, user_id):
        """Test an error occurs when the endpoint has incorrect sort_direction query parameter value"""

        with patch('backend.endpoints.core_logic.JobService.retrieve_jobs_service', new_callable=AsyncMock) as mock_getJobs:

            response = client.get(f"/jobs/{user_id}?sort_by=year&sort_direction=notreal")
            assert response.status_code==422

    def test_get_jobs_w_no_sort_by_and_sort_direction_combo(self, client, user_id):
        """Test an error occurs when the endpoint has incorrect sort_direction query parameter value"""

        with patch('backend.endpoints.core_logic.JobService.retrieve_jobs_service', new_callable=AsyncMock) as mock_getJobs:

            response = client.get(f"/jobs/{user_id}?sort_by=year")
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
            wrong_job_id = job_id.replace('0', '1')
            mock_get_bills.side_effect = ValueError(f"Job id {wrong_job_id} is not found")

            response = client.get(f"/jobs/{wrong_job_id}/bills")
            assert response.status_code==404

    def test_get_all_bills_random_failure(self, client, job_id):
        """Tests "/bills/{job_id} endpont with invalid job_id """
    
        with patch('backend.endpoints.core_logic.BillService.retrieve_bills_service', new_callable=AsyncMock) as mock_get_bills:
            wrong_job_id = job_id.replace('0', '1')
            mock_get_bills.side_effect = Exception("Error")

            response = client.get(f"/jobs/{wrong_job_id}/bills")
            assert response.status_code==500

class TestGetBill:
    def test_get_bill_success(self, client, bill_id):
        "Tests /bill/{bill_id} endpoint with valid bill_id"

        with patch('backend.endpoints.core_logic.BillService.retrieve_bill_service', new_callable=AsyncMock) as mock_get_bill:
            mock_get_bill.return_value = GetBillResponse(page_start=0, page_end=2, error_message="",
                                                          parsed_bill={}, status=BillStatusEnum.COMPLETE, bill_type=UtilityType.ELECTRICITY)

            response = client.get(f"/bill/{bill_id}")
            assert response.status_code==200

    def test_get_bill_bill_id_failure(self, client, bill_id):
        "Tests /bill/{bill_id} endpoint with invalid bill_id"

        with patch('backend.endpoints.core_logic.BillService.retrieve_bill_service', new_callable=AsyncMock) as mock_get_bill:
            wrong_bill_id = bill_id.replace('0', '1')
            mock_get_bill.side_effect = ValueError(f"Bill {wrong_bill_id} does not exist")

            response = client.get(f"/bill/{wrong_bill_id}")
            assert response.status_code==404

    def test_get_bill_random_failure(self, client, bill_id):
        "Tests /bill/{bill_id} endpoint with invalid bill_id"

        with patch('backend.endpoints.core_logic.BillService.retrieve_bill_service', new_callable=AsyncMock) as mock_get_bill:
            wrong_bill_id = bill_id.replace('0', '1')
            mock_get_bill.side_effect = Exception("Error")

            response = client.get(f"/bill/{wrong_bill_id}")
            assert response.status_code==500

class TestAddBill:
    def test_add_bill_success(self, client, job_id, image_id):
        "Tests POST /bill/ endpoint with valid post body"

        with patch('backend.endpoints.core_logic.BillService.add_bill_service', new_callable=AsyncMock) as mock_add_bill:
            mock_add_bill.return_value = None

            json = {
                    "job_id": job_id,
                    "image_id": image_id,
                    "bill_type_enum": "electricity",
                    "page_start": 6,
                    "page_end": 8
                    }

            response = client.post(f"/bill", json=json)
            assert response.status_code==201

    def test_add_bill_random_failure(self, client, job_id, image_id):
        "Tests POST /bill/ endpoint with invalid post body"

        with patch('backend.endpoints.core_logic.BillService.add_bill_service', new_callable=AsyncMock) as mock_add_bill:
            wrong_job_id = job_id.replace('0', '1')
            mock_add_bill.side_effect = Exception("Error")

            json = {
                    "job_id": wrong_job_id,
                    "image_id": image_id,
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
            wrong_bill_id = bill_id.replace('0', '1')
            mock_add_bill.side_effect = Exception("Error")

            response = client.delete(f"/bill/{wrong_bill_id}")
            assert response.status_code==500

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
            wrong_image_id = image_id.replace("0", "1")
            mock_get_image.side_effect = ValueError(f"Image id {wrong_image_id} does not exist")

            response = client.get(f"/image/{wrong_image_id}")
            
            assert response.status_code==404

    def test_get_image_random_failure(self, client, image_id):
        "Tests /image/{image_id} endpoint with valid image_id"

        with patch('backend.endpoints.core_logic.ImageService.retrieve_image_service', new_callable=AsyncMock) as mock_get_image:
            wrong_image_id = image_id.replace("0", "1")
            mock_get_image.side_effect = Exception("Error")

            response = client.get(f"/image/{wrong_image_id}")
            
            assert response.status_code==500
class TestConfirmBillsEndpointHTTP:
    """Test /jobs/{job_id}/bills/confirm-classification endpoint - PATCH method"""
    
    def test_returns_204(self, client, job_id):
        """Test successful confirmation of multiple bills"""
        request_data = [
            {"bill_id": str(uuid4()), "pages": [0, 2], "bill_type": "electricity"},
            {"bill_id": str(uuid4()), "pages": [3, 5], "bill_type": "water"}
        ]
        
        with patch('backend.services.bill_service.BillService.confirm_bills_service', new_callable=AsyncMock) as mock_confirm:
            mock_confirm.return_value = {"status": "confirmed"}
            
            response = client.patch(f"/jobs/{job_id}/bills/confirm-classification", json=request_data)
            
            assert response.status_code == 204
            mock_confirm.assert_called_once()
    
    def test_returns_404_when_bill_not_found(self, client, job_id):
        """Test returns 404 for ValueError (bill not found)"""
        request_data = [{"bill_id": str(uuid4()), "pages": [0, 2], "bill_type": "electricity"}]
        
        with patch('backend.services.bill_service.BillService.confirm_bills_service', new_callable=AsyncMock) as mock_confirm:
            mock_confirm.side_effect = ValueError("Bill not found")
            
            response = client.patch(f"/jobs/{job_id}/bills/confirm-classification", json=request_data)
            
            assert response.status_code == 404
            assert "detail" in response.json()
    
    def test_returns_500_with_detail(self, client, job_id):
        """Test returns 500 on service error"""
        request_data = [{"bill_id": str(uuid4()), "pages": [0, 2], "bill_type": "electricity"}]
        
        with patch('backend.services.bill_service.BillService.confirm_bills_service', new_callable=AsyncMock) as mock_confirm:
            mock_confirm.side_effect = Exception("Database error")
            
            response = client.patch(f"/jobs/{job_id}/bills/confirm-classification", json=request_data)
            
            assert response.status_code == 500
            assert "detail" in response.json()
    
    def test_rejects_invalid_schema(self, client, job_id):
        """Test validation errors return 422 for various invalid inputs"""
        invalid_requests = [
            [{"bill_id": "not-a-uuid", "pages": [0, 2], "bill_type": "electricity"}],  # Invalid UUID
            [{"bill_id": str(uuid4()), "pages": [0, 2]}],  # Missing bill_type
            [{"bill_id": str(uuid4()), "pages": "0-2", "bill_type": "electricity"}],  # Invalid pages format
        ]
        
        for invalid_data in invalid_requests:
            response = client.patch(f"/jobs/{job_id}/bills/confirm-classification", json=invalid_data)
            assert response.status_code == 422
            assert "detail" in response.json()

class TestConfirmParsedBillsEndpointHTTP:
    """Test /jobs/{job_id}/bills/confirm-parse endpoint - PATCH method"""

    def test_returns_204(self, client, job_id):
        """Test successful confirmation of parsed bills"""
        request_data = [
            {"bill_id": str(uuid4()), "parsed_bill": {"total_charges": 100.50}},
            {"bill_id": str(uuid4()), "parsed_bill": {"total_charges": 200.75}}
        ]
        
        with patch('backend.services.bill_service.BillService.confirm_bills_service', new_callable=AsyncMock) as mock_confirm:
            mock_confirm.return_value = {"status": "confirmed"}
            
            response = client.patch(f"/jobs/{job_id}/bills/confirm-parse", json=request_data)

            assert response.status_code == 204
            mock_confirm.assert_called_once()
    
    def test_returns_404_when_bill_not_found(self, client, job_id):
        """Test returns 404 for ValueError (bill not found)"""
        request_data = [{"bill_id": str(uuid4()), "parsed_bill": {"total_charges": 100.50}}]
        
        with patch('backend.services.bill_service.BillService.confirm_bills_service', new_callable=AsyncMock) as mock_confirm:
            mock_confirm.side_effect = ValueError("Bill not found")
            
            response = client.patch(f"/jobs/{job_id}/bills/confirm-parse", json=request_data)
            
            assert response.status_code == 404
            assert "detail" in response.json()
    
    def test_returns_500_with_detail(self, client, job_id):
        """Test returns 500 on service error"""
        request_data = [{"bill_id": str(uuid4()), "parsed_bill": {"total_charges": 100.50}}]
        
        with patch('backend.services.bill_service.BillService.confirm_bills_service', new_callable=AsyncMock) as mock_confirm:
            mock_confirm.side_effect = Exception("Database error")
            
            response = client.patch(f"/jobs/{job_id}/bills/confirm-parse", json=request_data)
            
            assert response.status_code == 500
            assert "detail" in response.json()
