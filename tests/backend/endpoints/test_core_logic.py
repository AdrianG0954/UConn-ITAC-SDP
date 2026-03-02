"""
Unit tests for backend/endpoints/core_logic.py
Tests status codes, headers, response structure, and idempotency.
Does NOT test business logic.
Run with: pytest tests/backend/endpoints/test_core_logic.py -v
"""

from io import BytesIO
from unittest.mock import patch, AsyncMock
from uuid import uuid4
import pytest
from fastapi.testclient import TestClient

from backend.endpoints.core_logic import app
from backend.endpoints.schemas import (
    ClassifyPdfResponse, ParseBillsResponse, ParsedBillData, JobResponse,
    FilterBillResponse)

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
                        "error_message": "",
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
                "/job",
                data={"company_code": "TEST", "year": 2024},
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
                    ]
            )
            
            assert response.status_code == 400


    def test_handles_max_pdf_size(self, client, mock_pdf_content):
        with patch('backend.services.job_service.JobService.create_job_service', new_callable=AsyncMock) as mock_service:
            # The return value does not matter here since when it reaches the /job endpoint method, an exception will be
            # triggered
            file1_id = uuid4()
            file2_id = uuid4()
            mock_service.return_value = JobResponse(data={
                file1_id: ClassifyPdfResponse(error=False, info={}),
                file2_id: ClassifyPdfResponse(error=False, info={})
            })
            
            beefy_mock_content = mock_pdf_content*900000
            response = client.post(
                "/job",
                data={"company_code": "TEST", "year": 2024},
                files=[
                    ("files", ("file1.pdf", BytesIO(beefy_mock_content), "application/pdf"))
                ]
            )
            
            assert response.status_code == 413

    def test_handles_multiple_files(self, client, mock_pdf_content):
        with patch('backend.services.job_service.JobService.create_job_service', new_callable=AsyncMock) as mock_service:
            file1_id = uuid4()
            file2_id = uuid4()
            mock_service.return_value = JobResponse(data={
                file1_id: ClassifyPdfResponse(error=False, info={}),
                file2_id: ClassifyPdfResponse(error=False, info={})
            })
            
            response = client.post(
                "/job",
                data={"company_code": "TEST", "year": 2024},
                files=[
                    ("files", ("file1.pdf", BytesIO(mock_pdf_content), "application/pdf")),
                    ("files", ("file2.pdf", BytesIO(mock_pdf_content), "application/pdf")),
                ]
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
                "/job",
                data={"company_code": "TEST", "year": 2024},
                files={"files": ("test.pdf", BytesIO(mock_pdf_content), "application/pdf")}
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
                "/job",
                data={"company_code": "TEST", "year": 2024},
                files={"files": ("test.pdf", BytesIO(mock_pdf_content), "application/pdf")}
            )
            
            assert response.status_code == 500
            assert "detail" in response.json()

class TestParseBillsEndpointHTTP:    
    def test_returns_207(self, client):
        job_id = uuid4()
        image_id = uuid4()
        bill_id = uuid4()
        request_data = [
            {
                "image_id": str(image_id),
                "bill_ids": [str(bill_id)]
            }
        ]
        
        with patch('backend.services.parse_service.ParseService.parse', new_callable=AsyncMock) as mock_parse:
            mock_parse.return_value = ParseBillsResponse(data={})
            
            response = client.post(
                f"/parse/{job_id}",
                json=request_data,
                headers={"Idempotency-Key": "test-parse-key-1"}
            )
            assert response.status_code == 207
    
    def test_returns_422_without_idempotency_key(self, client):
        job_id = uuid4()
        image_id = uuid4()
        bill_id = uuid4()
        request_data = [
            {
                "image_id": str(image_id),
                "bill_ids": [str(bill_id)]
            }
        ]
        
        response = client.post(f"/parse/{job_id}", json=request_data)
        # FastAPI returns 422 for missing required header parameters
        assert response.status_code == 422
    
    def test_returns_500_with_detail(self, client):
        job_id = uuid4()
        image_id = uuid4()
        bill_id = uuid4()
        request_data = [
            {
                "image_id": str(image_id),
                "bill_ids": [str(bill_id)]
            }
        ]
        
        with patch('backend.services.parse_service.ParseService.parse', new_callable=AsyncMock) as mock_parse:
            mock_parse.side_effect = Exception("Test error")
            
            response = client.post(
                f"/parse/{job_id}",
                json=request_data,
                headers={"Idempotency-Key": "test-parse-key-2"}
            )
            assert response.status_code == 500
            assert "detail" in response.json()
    
    def test_parsed_bill_has_required_fields(self, client):
        """Verify parsed bill response has required fields"""
        job_id = uuid4()
        image_id = uuid4()
        bill_id = uuid4()
        request_data = [
            {
                "image_id": str(image_id),
                "bill_ids": [str(bill_id)]
            }
        ]
        
        from backend.endpoints.schemas import ParsePdfResult
        mock_response = ParseBillsResponse(
            data={
                image_id: ParsePdfResult(
                    error=False,
                    retryable=False,
                    bills={
                        bill_id: ParsedBillData(
                            error=False,
                            retryable=False,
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
                f"/parse/{job_id}",
                json=request_data,
                headers={"Idempotency-Key": "test-parse-key-4"}
            )
            data = response.json()
            
            # Get the first (and only) image_id and bill_id from the response
            first_image_id = str(image_id)
            first_bill_id = str(bill_id)
            
            split_data = data["data"][first_image_id]["bills"][first_bill_id]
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
        job_id = uuid4()
        image_id = uuid4()
        bill_id = uuid4()
        request_data = [
            {
                "image_id": str(image_id),
                "bill_ids": [str(bill_id)]
            }
        ]
        
        with patch('backend.services.parse_service.ParseService.parse', new_callable=AsyncMock) as mock_parse:
            mock_parse.return_value = ParseBillsResponse(data={})
            
            response = client.post(
                f"/parse/{job_id}",
                json=request_data,
                headers={"Idempotency-Key": "test-schema-1"}
            )
            
            assert response.status_code == 207
    
    def test_invalid_parse_request_missing_field(self, client):
        """Test parse request rejects missing bill_ids"""
        job_id = uuid4()
        image_id = uuid4()
        request_data = [
            {
                "image_id": str(image_id)
                # Missing bill_ids
            }
        ]
        
        response = client.post(
            f"/parse/{job_id}",
            json=request_data,
            headers={"Idempotency-Key": "test-schema-2"}
        )
        
        assert response.status_code == 422  # Unprocessable Entity
        error_detail = response.json()
        assert "detail" in error_detail
    
    def test_invalid_parse_request_wrong_bill_type_format(self, client):
        """Test parse request rejects image_id as string instead of UUID"""
        job_id = uuid4()
        bill_id = uuid4()
        request_data = [
            {
                "image_id": "not-a-uuid",  # Wrong: should be valid UUID
                "bill_ids": [str(bill_id)]
            }
        ]
        
        response = client.post(
            f"/parse/{job_id}",
            json=request_data,
            headers={"Idempotency-Key": "test-schema-3"}
        )
        
        assert response.status_code == 422
        error_detail = response.json()
        assert "detail" in error_detail
    
    def test_invalid_parse_request_wrong_split_type(self, client):
        """Test parse request rejects bill_ids as string instead of array"""
        job_id = uuid4()
        image_id = uuid4()
        request_data = [
            {
                "image_id": str(image_id),
                "bill_ids": "not-an-array"  # Wrong: should be array
            }
        ]
        
        response = client.post(
            f"/parse/{job_id}",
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

class TestConfirmBillsEndpointHTTP:
    """Test /jobs/{job_id}/bills/confirm endpoint - PATCH method"""
    
    def test_returns_200(self, client):
        """Test successful confirmation of multiple bills"""
        job_id = uuid4()
        request_data = [
            {"bill_id": str(uuid4()), "pages": [0, 2], "bill_type": "electricity"},
            {"bill_id": str(uuid4()), "pages": [3, 5], "bill_type": "water"}
        ]
        
        with patch('backend.services.bill_service.BillService.confirm_bills_service', new_callable=AsyncMock) as mock_confirm:
            mock_confirm.return_value = {"status": "confirmed"}
            
            response = client.patch(f"/jobs/{job_id}/bills/confirm", json=request_data)
            
            assert response.status_code == 200
            mock_confirm.assert_called_once()
    
    def test_returns_404_when_bill_not_found(self, client):
        """Test returns 404 for ValueError (bill not found)"""
        job_id = uuid4()
        request_data = [{"bill_id": str(uuid4()), "pages": [0, 2], "bill_type": "electricity"}]
        
        with patch('backend.services.bill_service.BillService.confirm_bills_service', new_callable=AsyncMock) as mock_confirm:
            mock_confirm.side_effect = ValueError("Bill not found")
            
            response = client.patch(f"/jobs/{job_id}/bills/confirm", json=request_data)
            
            assert response.status_code == 404
            assert "detail" in response.json()
    
    def test_returns_500_with_detail(self, client):
        """Test returns 500 on service error"""
        job_id = uuid4()
        request_data = [{"bill_id": str(uuid4()), "pages": [0, 2], "bill_type": "electricity"}]
        
        with patch('backend.services.bill_service.BillService.confirm_bills_service', new_callable=AsyncMock) as mock_confirm:
            mock_confirm.side_effect = Exception("Database error")
            
            response = client.patch(f"/jobs/{job_id}/bills/confirm", json=request_data)
            
            assert response.status_code == 500
            assert "detail" in response.json()
    
    def test_rejects_invalid_schema(self, client):
        """Test validation errors return 422 for various invalid inputs"""
        job_id = uuid4()
        invalid_requests = [
            [{"bill_id": "not-a-uuid", "pages": [0, 2], "bill_type": "electricity"}],  # Invalid UUID
            [{"bill_id": str(uuid4()), "pages": [0, 2]}],  # Missing bill_type
            [{"bill_id": str(uuid4()), "pages": "0-2", "bill_type": "electricity"}],  # Invalid pages format
        ]
        
        for invalid_data in invalid_requests:
            response = client.patch(f"/jobs/{job_id}/bills/confirm", json=invalid_data)
            assert response.status_code == 422
            assert "detail" in response.json()
