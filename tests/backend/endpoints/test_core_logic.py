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
from fastapi.testclient import TestClient

from backend.endpoints.core_logic import app
from backend.endpoints.schemas import (
    ClassifyPdfResponse, ParseBillResponse, ParsedBillData, JobResponse,
    BillInfo, BillType, BillInfoRequest
)

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..')))

@pytest.fixture
def client():
    return TestClient(app)

@pytest.fixture
def mock_pdf_content():
    return b"%PDF-1.4\ntest content\n%%EOF"

class TestCreateJobEndpointHTTP:        
    def test_handles_multiple_files(self, client, mock_pdf_content):
        with patch('backend.endpoints.core_logic.run_ocr_pipeline', new_callable=AsyncMock) as mock_pipeline:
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
        with patch('backend.endpoints.core_logic.run_ocr_pipeline', new_callable=AsyncMock) as mock_pipeline:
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
        with patch('backend.endpoints.core_logic.run_ocr_pipeline', new_callable=AsyncMock) as mock_pipeline:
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

class TestGetJobs:
    def test_get_jobs_success(self, client):
        """Test /jobs/{user_id} endpoint returns list of jobs when user_id exists"""
        user_id = "42349368-bdad-4a9b-8775-2039d3228c99"

        with patch('backend.endpoints.core_logic.getJobs', new_callable=AsyncMock) as mock_getJobs:
            mock_getJobs.return_value = [
                {
                "job_id": "42349368-bdad-4a9b-8775-2039d3228c99",
                "year": 2026,
                "company_code": "CMP",
                "status": "classifying",
                "created_at": "2026-02-13T19:41:10.674771+00:00",
                "updated_at": "2026-02-13T19:41:10.674771+00:00"
                },
                {
                "job_id": "7a580aba-20d5-49c5-b7c4-c0afda9b4c6e",
                "year": 2026,
                "company_code": "CMP2",
                "status": "classifying",
                "created_at": "2026-02-14T01:42:54.804605+00:00",
                "updated_at": "2026-02-14T01:42:54.804605+00:00"
                }
            ]

            response = client.get(f"/jobs/{user_id}")
            assert response.status_code==200

    def test_get_jobs_failure(self, client):
        """Test /jobs/{user_id} endpoint returns an error when user_id does not exist"""
        user_id = "42349368-bdad-4a9b-8775-2039d3228c98"

        with patch('backend.endpoints.core_logic.getJobs', new_callable=AsyncMock) as mock_getJobs:
            mock_getJobs.side_effect = ValueError(f"User {user_id} not found")

            response = client.get(f"/jobs/{user_id}")
            assert response.status_code==500
