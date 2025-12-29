"""
Unit tests for API endpoints - HTTP functionality only
Tests status codes, headers, response structure, and idempotency.
Does NOT test business logic.
Run with: pytest tests/test_endpoints_fixed.py -v
"""

import os
import sys
import asyncio
from io import BytesIO
from unittest.mock import patch, MagicMock, AsyncMock
import pytest
from fastapi.testclient import TestClient

from backend.endpoints.core_logic import app
from backend.endpoints.schemas import ProcessPdfResponse, ParseBillResponse, ParsedBillData, ProcessJobResponse

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

@pytest.fixture
def client():
    """FastAPI test client"""
    return TestClient(app)


@pytest.fixture
def mock_pdf_content():
    """Mock PDF file content"""
    return b"%PDF-1.4\ntest content\n%%EOF"


class TestGetPdfEndpointHTTP:
    """Test GET /pdf/{pdf_name} - HTTP status codes only"""
    
    def test_returns_200_status_code(self, client):
        """Verify endpoint returns 200 when file exists"""
        with patch('backend.endpoints.core_logic.Path') as mock_path:
            mock_instance = MagicMock()
            mock_instance.exists.return_value = True
            mock_path.return_value = mock_instance
            
            response = client.get("/pdf/test.pdf")
            assert response.status_code == 200
    
    def test_returns_404_status_code(self, client):
        """Verify endpoint returns 404 when file doesn't exist"""
        with patch('backend.endpoints.core_logic.Path') as mock_path:
            mock_instance = MagicMock()
            mock_instance.exists.return_value = False
            mock_path.return_value = mock_instance
            
            response = client.get("/pdf/nonexistent.pdf")
            assert response.status_code == 404
    
    def test_404_response_structure(self, client):
        """Verify 404 response has correct structure with detail field"""
        with patch('backend.endpoints.core_logic.Path') as mock_path:
            mock_instance = MagicMock()
            mock_instance.exists.return_value = False
            mock_path.return_value = mock_instance
            
            response = client.get("/pdf/test.pdf")
            assert "detail" in response.json()
            assert isinstance(response.json()["detail"], str)


class TestCreateJobEndpointHTTP:    
    def test_returns_207_multi_status(self, client, mock_pdf_content):
        """Verify endpoint returns 207 Multi-Status"""
        with patch('backend.endpoints.core_logic.create_job_service') as mock_service:
            mock_service.return_value = ProcessJobResponse({"test.pdf": ProcessPdfResponse(error=False, data={})})
            
            response = client.post(
                "/job",
                files={"files": ("test.pdf", BytesIO(mock_pdf_content), "application/pdf")},
                headers={"Idempotency-Key": "test-key-123"}
            )
            
            assert response.status_code == 207
    
    def test_response_is_valid_json(self, client, mock_pdf_content):
        """Verify response is valid JSON"""
        with patch('backend.endpoints.core_logic.create_job_service') as mock_service:
            mock_service.return_value = ProcessJobResponse({"test.pdf": ProcessPdfResponse(error=False, data={})})
            
            response = client.post(
                "/job",
                files={"files": ("test.pdf", BytesIO(mock_pdf_content), "application/pdf")},
                headers={"Idempotency-Key": "test-key-456"}
            )
            
            data = response.json()
            assert isinstance(data, dict)
    
    def test_response_contains_filename_keys(self, client, mock_pdf_content):
        """Verify response contains keys for uploaded filenames"""
        with patch('backend.endpoints.core_logic.create_job_service') as mock_service:
            mock_service.return_value = ProcessJobResponse({"myfile.pdf": ProcessPdfResponse(error=False, data={})})
            
            response = client.post(
                "/job",
                files={"files": ("myfile.pdf", BytesIO(mock_pdf_content), "application/pdf")},
                headers={"Idempotency-Key": "test-key-789"}
            )
            
            data = response.json()
            assert "myfile.pdf" in data
    
    def test_handles_multiple_files(self, client, mock_pdf_content):
        """Verify endpoint handles multiple file uploads"""
        with patch('backend.endpoints.core_logic.create_job_service') as mock_service:
            mock_service.return_value = ProcessJobResponse({
                "file1.pdf": ProcessPdfResponse(error=False, data={}),
                "file2.pdf": ProcessPdfResponse(error=False, data={})
            })
            
            response = client.post(
                "/job",
                files=[
                    ("files", ("file1.pdf", BytesIO(mock_pdf_content), "application/pdf")),
                    ("files", ("file2.pdf", BytesIO(mock_pdf_content), "application/pdf")),
                ],
                headers={"Idempotency-Key": "test-key-multi"}
            )
            
            assert response.status_code == 207
            data = response.json()
            assert "file1.pdf" in data
            assert "file2.pdf" in data
    
    def test_response_structure_has_required_fields(self, client, mock_pdf_content):
        """Verify response has both 'error' and 'data' fields"""
        with patch('backend.endpoints.core_logic.create_job_service') as mock_service:
            mock_service.return_value = ProcessJobResponse({"test.pdf": ProcessPdfResponse(error=False, data={})})
            
            response = client.post(
                "/job",
                files={"files": ("test.pdf", BytesIO(mock_pdf_content), "application/pdf")},
                headers={"Idempotency-Key": "test-key-fields"}
            )
            
            data = response.json()
            assert "error" in data["test.pdf"]
            assert isinstance(data["test.pdf"]["error"], bool)
            assert "data" in data["test.pdf"]
    
    def test_returns_500_with_detail(self, client, mock_pdf_content):
        """Verify endpoint returns 500 with detail field on service exception"""
        with patch('backend.endpoints.core_logic.create_job_service') as mock_service:
            mock_service.side_effect = Exception("Service error")
            
            response = client.post(
                "/job",
                files={"files": ("test.pdf", BytesIO(mock_pdf_content), "application/pdf")},
                headers={"Idempotency-Key": "test-key-exception"}
            )
            
            assert response.status_code == 500
            assert "detail" in response.json()

class TestParseBillsEndpointHTTP:    
    def test_returns_207_multi_status(self, client):
        request_data = {"file.pdf": {"split1": {}}}
        
        with patch('backend.endpoints.core_logic.multithread') as mock_multithread:
            mock_multithread.return_value = ParseBillResponse(data={})
            
            response = client.post("/parse", json=request_data)
            assert response.status_code == 207
    
    def test_returns_500_with_detail(self, client):
        request_data = {"file.pdf": {"split1": {}}}
        
        with patch('backend.endpoints.core_logic.multithread') as mock_multithread:
            mock_multithread.side_effect = Exception("Test error")
            
            response = client.post("/parse", json=request_data)
            assert response.status_code == 500
            assert "detail" in response.json()
    
    def test_response_structure_has_data_field(self, client):
        request_data = {"file.pdf": {"split1": {}}}
        
        with patch('backend.endpoints.core_logic.multithread') as mock_multithread:
            mock_multithread.return_value = ParseBillResponse(data={})
            
            response = client.post("/parse", json=request_data)
            data = response.json()
            assert "data" in data
    
    def test_parsed_bill_has_required_fields(self, client):
        request_data = {"file.pdf": {"split1": {}}}
        
        mock_response = ParseBillResponse(
            data={
                "file.pdf": {
                    "split1": ParsedBillData(
                        error=False,
                        retryable=False,
                        parsed_bill={}
                    )
                }
            }
        )
        
        with patch('backend.endpoints.core_logic.multithread') as mock_multithread:
            mock_multithread.return_value = mock_response
            
            response = client.post("/parse", json=request_data)
            data = response.json()
            
            split_data = data["data"]["file.pdf"]["split1"]
            assert "error" in split_data
            assert "retryable" in split_data
            assert "parsed_bill" in split_data


class TestDeletePdfEndpointHTTP:    
    def test_returns_204_no_content(self, client):
        with patch('backend.endpoints.core_logic.Path') as mock_path:
            mock_instance = MagicMock()
            mock_instance.exists.return_value = True
            mock_instance.unlink = MagicMock()
            mock_path.return_value = mock_instance
            
            response = client.delete("/pdf/test.pdf")
            assert response.status_code == 204
    
    def test_idempotent_returns_204_when_not_exists(self, client):
        with patch('backend.endpoints.core_logic.Path') as mock_path:
            mock_instance = MagicMock()
            mock_instance.exists.return_value = False
            mock_path.return_value = mock_instance
            
            response = client.delete("/pdf/nonexistent.pdf")
            assert response.status_code == 204

class TestResponseHeadersAndContentType:    
    def test_post_job_accepts_multipart(self, client, mock_pdf_content):
        with patch('backend.endpoints.core_logic.create_job_service') as mock_service:
            mock_service.return_value = ProcessJobResponse({"test.pdf": ProcessPdfResponse(error=False, data={})})
            
            response = client.post(
                "/job",
                files={"files": ("test.pdf", BytesIO(mock_pdf_content), "application/pdf")},
                headers={"Idempotency-Key": "test-key-multipart"}
            )
            
            assert response.status_code == 207 
    
    def test_parse_accepts_json(self, client):
        with patch('backend.endpoints.core_logic.multithread') as mock_multithread:
            mock_multithread.return_value = ParseBillResponse(data={})
            
            response = client.post(
                "/parse",
                json={"file.pdf": {"split1": {}}},
                headers={"Content-Type": "application/json"}
            )
            
            assert response.status_code == 207  
