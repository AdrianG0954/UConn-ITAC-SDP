"""
Unit tests for backend/endpoints/core_logic.py
Tests status codes, headers, response structure, and idempotency.
Does NOT test business logic.
Run with: pytest tests/backend/endpoints/test_core_logic.py -v
"""

import os
import sys
from io import BytesIO
from unittest.mock import patch, AsyncMock
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from backend.endpoints.core_logic import app
from backend.endpoints.schemas import (
    ClassifyPdfResponse, ParseBillsResponse, ParsedBillData, JobResponse,
    FilterBillResponse, JobQueryParams,
    SortByOptions, SortDirection, GetJobsResponse, GetBillsResponse,
    GetBillsID)
from backend.db_models.jobs import JobStatusEnum 
from uuid import UUID

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..')))

@pytest.fixture
def client():
    return TestClient(app)

@pytest.fixture
def mock_pdf_content():
    return b"%PDF-1.4\ntest content\n%%EOF"

@pytest.fixture
def filter_request_data():
    return  {
            "file.pdf": {
                "Bill_0": {
                        "error": False,
                        "error_message": None,
                        "retryable": False,
                        "bill_type": "electricity",
                        "parsed_bill": {
                            "billing_period_start_date": "12/01/2023",
                            "billing_period_end_date": "01/03/2024",
                            "monthly_usage": {
                                "on_peak": 30960,
                                "off_peak": 95040,
                                "total": 126000
                            },
                            "total_demand_use_kw": 205.2,
                            "total_demand_use_kva": None,
                            "power_factor": None,
                            "supply_charges": {
                                "kwh": {
                                "Supply (12/01/23-01/03/24)": 17551.8
                            },
                            "kw": None,
                            "kva": None
                        },
                        "delivery_charges": {
                        "kwh": {
                            "Transmission Peak (12/01/23-01/03/24)": 1162.55,
                            "Transmission Off-Peak (12/01/23-01/03/24)": 800.24,
                            "Revenue Decoupling Peak (12/01/23-01/03/24)": 24.77,
                            "Revenue Decoupling Off-Peak (12/01/23-01/03/24)": 76.03,
                            "FMCC Charge Peak (12/01/23-01/03/24)": 184.52,
                            "FMCC Charge Off-Peak (12/01/23-01/03/24)": 126.4,
                            "Comb Public Benefit Chrg (12/01/23-01/03/24)": 919.8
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

class TestCreateJobEndpointHTTP:   
    def test_handles_file_upload_limit(self, client, mock_pdf_content):
        with patch('backend.endpoints.core_logic.create_job_service', new_callable=AsyncMock) as mock_pipeline:
            # The return value does not matter here since when it reaches the /job endpoint method, an exception will be
            # triggered
            mock_pipeline.return_value = None
            data = {
                    "company_code": "CMP",
                    "year": 2026
                    }
            response = client.post(
                "/job",
                files=[
                    ("files", ("file1.pdf", BytesIO(mock_pdf_content), "application/pdf")),
                    ("files", ("file2.pdf", BytesIO(mock_pdf_content), "application/pdf")),
                    ("files", ("file3.pdf", BytesIO(mock_pdf_content), "application/pdf")),
                    ("files", ("file4.pdf", BytesIO(mock_pdf_content), "application/pdf")),
                    ("files", ("file5.pdf", BytesIO(mock_pdf_content), "application/pdf")),
                    ("files", ("file6.pdf", BytesIO(mock_pdf_content), "application/pdf")),
                    ("files", ("file7.pdf", BytesIO(mock_pdf_content), "application/pdf")),
                    ("files", ("file8.pdf", BytesIO(mock_pdf_content), "application/pdf")),
                    ("files", ("file9.pdf", BytesIO(mock_pdf_content), "application/pdf")),
                    ("files", ("file10.pdf", BytesIO(mock_pdf_content), "application/pdf")),
                    ("files", ("file11.pdf", BytesIO(mock_pdf_content), "application/pdf")),
                    ("files", ("file12.pdf", BytesIO(mock_pdf_content), "application/pdf")),
                    ("files", ("file13.pdf", BytesIO(mock_pdf_content), "application/pdf")),
                    ("files", ("file14.pdf", BytesIO(mock_pdf_content), "application/pdf")),
                    ("files", ("file15.pdf", BytesIO(mock_pdf_content), "application/pdf")),
                    ("files", ("file16.pdf", BytesIO(mock_pdf_content), "application/pdf")),
                    ("files", ("file17.pdf", BytesIO(mock_pdf_content), "application/pdf")),
                    ("files", ("file18.pdf", BytesIO(mock_pdf_content), "application/pdf")),
                    ("files", ("file19.pdf", BytesIO(mock_pdf_content), "application/pdf")),
                    ("files", ("file20.pdf", BytesIO(mock_pdf_content), "application/pdf")),
                    ("files", ("file21.pdf", BytesIO(mock_pdf_content), "application/pdf")),
                    ("files", ("file22.pdf", BytesIO(mock_pdf_content), "application/pdf")),
                    ("files", ("file23.pdf", BytesIO(mock_pdf_content), "application/pdf"))
                    ], data=data
            )
            
            assert response.status_code == 400

    def test_handles_max_pdf_size(self, client, mock_pdf_content):
        with patch('backend.endpoints.core_logic.create_job_service', new_callable=AsyncMock) as mock_pipeline:
            # The return value does not matter here since when it reaches the /job endpoint method, an exception will be
            # triggered
            mock_pipeline.return_value = None
            
            beefy_mock_content = mock_pdf_content*900000
            data = {
                    "company_code": "CMP",
                    "year": 2026
                }
            response = client.post(
                "/job",
                files=[
                    ("files", ("file1.pdf", BytesIO(beefy_mock_content), "application/pdf"), data=data)
                ]
            )
            
            assert response.status_code == 413
    
    def test_handles_no_pdf_name(self, client, mock_pdf_content):
        with patch('backend.endpoints.core_logic.create_job_service', new_callable=AsyncMock) as mock_pipeline:
            # The return value does not matter here since when it reaches the /job endpoint method, an exception will be
            # triggered
            mock_pipeline.return_value = None
            
            response = client.post(
                "/job",
                files=[
                    ("files", ("", BytesIO(mock_pdf_content), "application/pdf"))
                ]
            )
            
            assert response.status_code == 422

    def test_validates_pdf_type(self, client, mock_pdf_content):
        with patch('backend.endpoints.core_logic.create_job_service', new_callable=AsyncMock) as mock_pipeline:
            # The return value does not matter here since when it reaches the /job endpoint method, an exception will be
            # triggered
            mock_pipeline.return_value = None

            response = client.post(
                "/job",
                files=[
                    ("files", ("file1.pdf", BytesIO(mock_pdf_content), "application/json"))
                ]
            )
            
            assert response.status_code == 415
    
    def test_handles_duplicate_pdfs_w_different_cap_name(self, client, mock_pdf_content):
        with patch('backend.endpoints.core_logic.create_job_service', new_callable=AsyncMock) as mock_pipeline:
            # The return value does not matter here since when it reaches the /job endpoint method, an exception will be
            # triggered
            mock_pipeline.return_value = None

            response = client.post(
                "/job",
                files=[
                    ("files", ("file1.pdf", BytesIO(mock_pdf_content), "application/pdf")),
                    ("files", ("File1.pdf", BytesIO(mock_pdf_content), "application/pdf"))
                ]
            )
            
            assert response.status_code == 422

    def test_handles_duplicate_pdfs(self, client, mock_pdf_content):
        with patch('backend.endpoints.core_logic.create_job_service', new_callable=AsyncMock) as mock_pipeline:
            # The return value does not matter here since when it reaches the /job endpoint method, an exception will be
            # triggered
            mock_pipeline.return_value = None

            response = client.post(
                "/job",
                files=[
                    ("files", ("file1.pdf", BytesIO(mock_pdf_content), "application/pdf")),
                    ("files", ("file1.pdf", BytesIO(mock_pdf_content), "application/pdf"))
                ]
            )
            
            assert response.status_code == 422

    def test_handles_multiple_files(self, client, mock_pdf_content):
        with patch('backend.endpoints.core_logic.create_job_service', new_callable=AsyncMock) as mock_pipeline:
            mock_pipeline.return_value = JobResponse(data={
                "file1.pdf": ClassifyPdfResponse(error=False, info={}),
                "file2.pdf": ClassifyPdfResponse(error=False, info={})
            })
            
            response = client.post(
                "/job",
                files=[
                    ("files", ("file1.pdf", BytesIO(mock_pdf_content), "application/pdf")),
                    ("files", ("file2.pdf", BytesIO(mock_pdf_content), "application/pdf")),
                ]
            )
            
            assert response.status_code == 207
            data = response.json()
            assert "data" in data
            assert "file1.pdf" in data["data"]
            assert "file2.pdf" in data["data"]
    
    def test_response_structure_has_required_fields(self, client, mock_pdf_content):
        with patch('backend.endpoints.core_logic.create_job_service', new_callable=AsyncMock) as mock_pipeline:
            mock_pipeline.return_value = JobResponse(data={
                "test.pdf": ClassifyPdfResponse(error=False, info={})
            })
            
            response = client.post(
                "/job",
                files={"files": ("test.pdf", BytesIO(mock_pdf_content), "application/pdf")}
            )
            
            data = response.json()
            assert "data" in data
            assert "error" in data["data"]["test.pdf"]
            assert isinstance(data["data"]["test.pdf"]["error"], bool)
            # Check that either info or error_message is present based on error status
            test_pdf_data = data["data"]["test.pdf"]
            if test_pdf_data["error"]:
                assert "error_message" in test_pdf_data
            else:
                assert "info" in test_pdf_data
    
    def test_returns_500_with_detail(self, client, mock_pdf_content):
        with patch('backend.endpoints.core_logic.create_job_service', new_callable=AsyncMock) as mock_pipeline:
            mock_pipeline.side_effect = Exception("Service error")
            
            response = client.post(
                "/job",
                files={"files": ("test.pdf", BytesIO(mock_pdf_content), "application/pdf")}
            )
            
            assert response.status_code == 500
            assert "detail" in response.json()

class TestParseBillsEndpointHTTP:    
    def test_returns_207(self, client):
        request_data = {
            "file.pdf": {
                "Bill_0": {
                    "split": [0, 1],
                    "bill_type": "electricity"
                }
            }
        }
        
        with patch('backend.endpoints.core_logic.multithread', new_callable=AsyncMock) as mock_multithread:
            mock_multithread.return_value = ParseBillResponse(data={})
            
            response = client.post(
                "/parse",
                json=request_data,
                headers={"Idempotency-Key": "test-parse-key-1"}
            )
            assert response.status_code == 207
    
    def test_returns_422_without_idempotency_key(self, client):
        request_data = {
            "file.pdf": {
                "Bill_0": {
                    "split": [0, 1],
                    "bill_type": "electricity"
                }
            }
        }
        
        response = client.post("/parse", json=request_data)
        # FastAPI returns 422 for missing required header parameters
        assert response.status_code == 422
    
    def test_returns_500_with_detail(self, client):
        request_data = {
            "file.pdf": {
                "Bill_0": {
                    "split": [0, 1],
                    "bill_type": "electricity"
                }
            }
        }
        
        with patch('backend.endpoints.core_logic.multithread', new_callable=AsyncMock) as mock_multithread:
            mock_multithread.side_effect = Exception("Test error")
            
            response = client.post(
                "/parse",
                json=request_data,
                headers={"Idempotency-Key": "test-parse-key-2"}
            )
            assert response.status_code == 500
            assert "detail" in response.json()
    
    def test_parsed_bill_has_required_fields(self, client):
        """Verify parsed bill response has required fields"""
        request_data = {
            "file.pdf": {
                "Bill_0": {
                    "split": [0, 1],
                    "bill_type": "gas"
                }
            }
        }
        
        mock_response = ParseBillResponse(
            data={
                "file.pdf": {
                    "Bill_0": ParsedBillData(
                        error=False,
                        retryable=False,
                        bill_type="gas",
                        parsed_bill={}
                    )
                }
            }
        )
        
        with patch('backend.endpoints.core_logic.multithread', new_callable=AsyncMock) as mock_multithread:
            mock_multithread.return_value = mock_response
            
            response = client.post(
                "/parse",
                json=request_data,
                headers={"Idempotency-Key": "test-parse-key-4"}
            )
            data = response.json()
            
            split_data = data["data"]["file.pdf"]["Bill_0"]
            assert "error" in split_data
            assert "retryable" in split_data
            assert "bill_type" in split_data
            # Check that either parsed_bill or error_message is present based on error status
            if split_data["error"]:
                assert "error_message" in split_data
            else:
                assert "parsed_bill" in split_data

class TestParseBillRequestValidation:
    """Test ParsedBillRequest schema validation - these actually test FastAPI validation"""
    
    def test_valid_parse_request_structure(self, client):
        """Test valid parse request with correct schema"""
        request_data = {
            "file.pdf": {
                "Bill_0": {
                    "split": [0, 2],
                    "bill_type": "electricity"
                }
            }
        }
        
        with patch('backend.endpoints.core_logic.multithread', new_callable=AsyncMock) as mock_multithread:
            mock_multithread.return_value = ParseBillResponse(data={})
            
            response = client.post(
                "/parse",
                json=request_data,
                headers={"Idempotency-Key": "test-schema-1"}
            )
            
            assert response.status_code == 207
    
    def test_invalid_parse_request_missing_field(self, client):
        """Test parse request rejects missing bill_type"""
        request_data = {
            "file.pdf": {
                "Bill_0": {
                    "split": [0, 2]
                    # Missing bill_type
                }
            }
        }
        
        response = client.post(
            "/parse",
            json=request_data,
            headers={"Idempotency-Key": "test-schema-2"}
        )
        
        assert response.status_code == 422  # Unprocessable Entity
        error_detail = response.json()
        assert "detail" in error_detail
    
    def test_invalid_parse_request_wrong_bill_type_format(self, client):
        """Test parse request rejects bill_type as object instead of string"""
        request_data = {
            "file.pdf": {
                "Bill_0": {
                    "split": [0, 2],
                    "bill_type": {"name": "electricity", "confidence": 1.0}  # Wrong: should be string
                }
            }
        }
        
        response = client.post(
            "/parse",
            json=request_data,
            headers={"Idempotency-Key": "test-schema-3"}
        )
        
        assert response.status_code == 422
        error_detail = response.json()
        assert "detail" in error_detail
    
    def test_invalid_parse_request_wrong_split_type(self, client):
        """Test parse request rejects split as string instead of array"""
        request_data = {
            "file.pdf": {
                "Bill_0": {
                    "split": "0-2",  # Wrong: should be array
                    "bill_type": "electricity"
                }
            }
        }
        
        response = client.post(
            "/parse",
            json=request_data,
            headers={"Idempotency-Key": "test-schema-5"}
        )
        
        assert response.status_code == 422
        error_detail = response.json()
        assert "detail" in error_detail

class TestFilterEndpointHTTP:    
    def test_returns_200(self, client, filter_request_data):
        with patch('backend.endpoints.core_logic.start_filtering') as mock_start_filtering:
            mock_start_filtering.return_value = FilterBillResponse(data={})
            
            response = client.post(
                "/filter",
                json=filter_request_data
            )
            assert response.status_code == 200
    
    def test_returns_500_with_detail(self, client, filter_request_data):
        with patch('backend.endpoints.core_logic.start_filtering') as mock_start_filtering:
            mock_start_filtering.side_effect = Exception("Test error")
            
            response = client.post(
                "/filter",
                json=filter_request_data
            )
            assert response.status_code == 500
            assert "detail" in response.json()

class TestGetJobs:
    def test_get_jobs_success(self, client, user_id):
        """Test /jobs/{user_id} endpoint returns list of jobs when user_id exists"""

        with patch('backend.endpoints.core_logic.retrieve_jobs', new_callable=AsyncMock) as mock_getJobs:
            mock_getJobs.return_value = [GetJobsResponse(job_id="42349368-bdad-4a9b-8775-2039d3228c99",
                                                         year=2026,
                                                         company_code="CMP",
                                                         status="classifying",
                                                         created_at="2026-02-13T19:41:10.674771+00:00",
                                                         updated_at="2026-02-13T19:41:10.674771+00:00"),
                                        
                                        GetJobsResponse(job_id="7a580aba-20d5-49c5-b7c4-c0afda9b4c6e",
                                                         year=2026,
                                                         company_code="CMP2",
                                                         status="classifying",
                                                         created_at="2026-02-14T01:42:54.804605+00:00",
                                                         updated_at="2026-02-14T01:42:54.804605+00:00"),
                                                         ]

            response = client.get(f"/jobs/{user_id}")
            assert response.status_code==200

    def test_get_jobs_failure(self, client, user_id):
        """Test /jobs/{user_id} endpoint returns an error when user_id does not exist"""

        with patch('backend.endpoints.core_logic.retrieve_jobs', new_callable=AsyncMock) as mock_getJobs:
            mock_getJobs.side_effect = ValueError(f"User {user_id} not found")

            response = client.get(f"/jobs/{user_id}")
            assert response.status_code==500
            
    def test_get_jobs_w_valid_filter_query_param(self, client, user_id):
        """Test the service was called with the correct query parameters when only filter_status is used"""

        with patch('backend.endpoints.core_logic.retrieve_jobs', new_callable=AsyncMock) as mock_getJobs:
            mock_getJobs.return_value = [
                GetJobsResponse(
                    job_id="42349368-bdad-4a9b-8775-2039d3228c99",
                    year=2026,
                    company_code="CMP",
                    status="complete",
                    created_at="2026-02-13T19:41:10.674771+00:00",
                    updated_at="2026-02-13T19:41:10.674771+00:00",
                )
            ]

            response = client.get(f"/jobs/{user_id}?filter_status=complete")

            # Verify the service was called with the correct parameters
            mock_getJobs.assert_called_once_with(
                UUID(user_id), 
                JobQueryParams(
                    filter_status=JobStatusEnum.COMPLETE,
                    sort_by=None,
                    sort_direction=None
                )
            )
            assert response.status_code==200

    def test_get_jobs_w_valid_sortby_sort_direction_combo_query_param(self, client, user_id):
        """Test the service was called with the correct query parameters when only sort_by and sort_direction are used"""

        with patch('backend.endpoints.core_logic.retrieve_jobs', new_callable=AsyncMock) as mock_getJobs:
            mock_getJobs.return_value [
                GetJobsResponse(job_id="42349368-bdad-4a9b-8775-2039d3228c99",
                                year=2026,
                                company_code="CMP",
                                status="classifying",
                                created_at="2026-02-13T19:41:10.674771+00:00",
                                updated_at="2026-02-13T19:41:10.674771+00:00"
                ),
                GetJobsResponse(job_id="7a580aba-20d5-49c5-b7c4-c0afda9b4c6e",
                                year=2027,
                                company_code="CMP2",
                                status="classifying",
                                created_at="2026-02-14T01:42:54.804605+00:00",
                                updated_at="2026-02-14T01:42:54.804605+00:00"
                )
            ]

            response = client.get(f"/jobs/{user_id}?sort_by=year&sort_direction=ASC")

            # Verify the service was called with the correct parameters
            mock_getJobs.assert_called_once_with(
                UUID(user_id), 
                JobQueryParams(
                    filter_status=None,
                    sort_by=SortByOptions.year,
                    sort_direction=SortDirection.ASC
                )
            )
            assert response.status_code==200

    def test_get_jobs_w_valid_all_query_param(self, client, user_id):
        """Test the service was called with the correct query parameters when all query parameters are used"""

        with patch('backend.endpoints.core_logic.retrieve_jobs', new_callable=AsyncMock) as mock_getJobs:
            mock_getJobs.return_value [
                GetJobsResponse(job_id="42349368-bdad-4a9b-8775-2039d3228c99",
                                year=2026,
                                company_code="CMP",
                                status="classifying",
                                created_at="2026-02-13T19:41:10.674771+00:00",
                                updated_at="2026-02-13T19:41:10.674771+00:00"
                ),
                GetJobsResponse(job_id="7a580aba-20d5-49c5-b7c4-c0afda9b4c6e",
                                year=2027,
                                company_code="CMP2",
                                status="classifying",
                                created_at="2026-02-14T01:42:54.804605+00:00",
                                updated_at="2026-02-14T01:42:54.804605+00:00"
                )
            ]

            response = client.get(f"/jobs/{user_id}?filter_status=complete&sort_by=year&sort_direction=ASC")

            # Verify the service was called with the correct parameters
            mock_getJobs.assert_called_once_with(
                UUID(user_id), 
                JobQueryParams(
                    filter_status=JobStatusEnum.COMPLETE,
                    sort_by=SortByOptions.year,
                    sort_direction=SortDirection.ASC
                )
            )
            assert response.status_code==200

    def test_get_jobs_w_invalid_filter_query_param(self, client, user_id):
        """Test an error occurs when the endpoint has incorrect filter_status query parameter value"""

        with patch('backend.endpoints.core_logic.retrieve_jobs', new_callable=AsyncMock) as mock_getJobs:
            mock_getJobs.side_effect = ValueError("Invalid JobStatusEnum value")

            response = client.get(f"/jobs/{user_id}?filter_status=norreal")
            assert response.status_code==422

    def test_get_jobs_w_invalid_sort_by_query_param(self, client, user_id):
        """Test an error occurs when the endpoint has incorrect sort_by query parameter value"""

        with patch('backend.endpoints.core_logic.retrieve_jobs', new_callable=AsyncMock) as mock_getJobs:
            mock_getJobs.side_effect = ValueError("Invalid SortByOptions value")

            response = client.get(f"/jobs/{user_id}?sort_by=notreal&?sort_direction=ASC")
            assert response.status_code==422

    def test_get_jobs_w_invalid_sort_direction_query_param(self, client, user_id):
        """Test an error occurs when the endpoint has incorrect sort_direction query parameter value"""

        with patch('backend.endpoints.core_logic.retrieve_jobs', new_callable=AsyncMock) as mock_getJobs:
            mock_getJobs.side_effect = ValueError("Invalid SortDirection value")

            response = client.get(f"/jobs/{user_id}?sort_by=year&sort_direction=notreal")
            assert response.status_code==422

    def test_get_jobs_w_no_sort_by_and_sort_direction_combo(self, client, user_id):
        """Test an error occurs when the endpoint has incorrect sort_direction query parameter value"""

        with patch('backend.endpoints.core_logic.retrieve_jobs', new_callable=AsyncMock) as mock_getJobs:
            mock_getJobs.side_effect = ValueError("Invalid SortDirection value")

            response = client.get(f"/jobs/{user_id}?sort_by=year")
            assert response.status_code==422

class TestGetParsedBillStatuses:
    def test_get_parsed_bill_statuses_success(self, client, job_id):
        """Tests "/bills/{job_id} endpont with valid job_id """
    
        with patch('backend.endpoints.core_logic.retrieve_bills', new_callable=AsyncMock) as mock_get_bill_statuses:
            mock_get_bill_statuses.return_value = GetBillsResponse(bills={"14de4ab7-1fb0-46f3-8ae0-e1063e2a08d7": [GetParsedBillsID(bill_id="13de4ab6-1fb0-46f3-8ae0-e1063e2a07d7")]})

            response = client.get(f"/bills/{job_id}")
            assert response.status_code==200

    def test_get_parsed_bill_statuses_failure(self, client, job_id):
        """Tests "/bills/{job_id} endpont with invalid job_id """
    
        with patch('backend.endpoints.core_logic.retrieve_bills', new_callable=AsyncMock) as mock_get_bill_statuses:
            mock_get_bill_statuses.side_effect = ValueError("Job id is not found")
            response = client.get(f"/bills/{job_id}")
            assert response.status_code==500
