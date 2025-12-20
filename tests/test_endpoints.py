import os
import sys
from io import BytesIO
from unittest.mock import patch, MagicMock
import pytest
from fastapi.testclient import TestClient

from backend.endpoints.core_logic import app
from backend.endpoints.schemas import ProcessPdfResponse, ParseBillResponse, ParsedBillData

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

@pytest.fixture
def client():
    return TestClient(app)

class TestCreateJobEndpointHTTP:
    def test_returns_207_multi_status(self, client):
        pdf_content = b"%PDF-1.4\ntest\n%%EOF"
        
        with patch('backend.endpoints.core_logic.process_file') as mock_process:
            mock_process.return_value = ProcessPdfResponse(error=False, data={})
            
            response = client.post(
                "/job",
                files={"files": ("test.pdf", BytesIO(pdf_content), "application/pdf")}
            )
            
            assert response.status_code == 207
    
    def test_response_is_valid_json(self, client):
        pdf_content = b"%PDF-1.4\ntest\n%%EOF"
        
        with patch('backend.endpoints.core_logic.process_file') as mock_process:
            mock_process.return_value = ProcessPdfResponse(error=False, data={})
            
            response = client.post(
                "/job",
                files={"files": ("test.pdf", BytesIO(pdf_content), "application/pdf")}
            )
            
            # Should not raise exception
            data = response.json()
            assert isinstance(data, dict)
    
    def test_response_contains_filename_keys(self, client):
        """Verify response contains keys for uploaded filenames"""
        pdf_content = b"%PDF-1.4\ntest\n%%EOF"
        
        with patch('backend.endpoints.core_logic.process_file') as mock_process:
            mock_process.return_value = ProcessPdfResponse(error=False, data={})
            
            response = client.post(
                "/job",
                files={"files": ("myfile.pdf", BytesIO(pdf_content), "application/pdf")}
            )
            
            data = response.json()
            assert "myfile.pdf" in data
    
    def test_handles_multiple_files(self, client):
        pdf_content = b"%PDF-1.4\ntest\n%%EOF"
        
        with patch('backend.endpoints.core_logic.process_file') as mock_process:
            mock_process.return_value = ProcessPdfResponse(error=False, data={})
            
            response = client.post(
                "/job",
                files=[
                    ("files", ("file1.pdf", BytesIO(pdf_content), "application/pdf")),
                    ("files", ("file2.pdf", BytesIO(pdf_content), "application/pdf")),
                ]
            )
            
            assert response.status_code == 207
            data = response.json()
            assert "file1.pdf" in data
            assert "file2.pdf" in data
    
    def test_response_structure_has_error_field(self, client):
        pdf_content = b"%PDF-1.4\ntest\n%%EOF"
        
        with patch('backend.endpoints.core_logic.process_file') as mock_process:
            mock_process.return_value = ProcessPdfResponse(error=False, data={})
            
            response = client.post(
                "/job",
                files={"files": ("test.pdf", BytesIO(pdf_content), "application/pdf")}
            )
            
            data = response.json()
            assert "error" in data["test.pdf"]
            assert isinstance(data["test.pdf"]["error"], bool)
    
    def test_response_structure_has_data_field(self, client):
        pdf_content = b"%PDF-1.4\ntest\n%%EOF"
        
        with patch('backend.endpoints.core_logic.process_file') as mock_process:
            mock_process.return_value = ProcessPdfResponse(error=False, data={})
            
            response = client.post(
                "/job",
                files={"files": ("test.pdf", BytesIO(pdf_content), "application/pdf")}
            )
            
            data = response.json()
            assert "data" in data["test.pdf"]
    
    def test_invalid_file_type_returns_207(self, client):
        response = client.post(
                "/job",
                files={"files": ("test.txt", b"not a pdf", "text/plain")}
        )
        
        assert response.status_code == 207
    
    def test_invalid_file_type_has_error_true(self, client):
        response = client.post(
                "/job",
                files={"files": ("test.txt", b"not a pdf", "text/plain")}
        )
        
        data = response.json()
        assert data["test.txt"]["error"] is True


class TestParseBillsEndpointHTTP:
    
    def test_returns_207_multi_status(self, client):
        request_data = {"file.pdf": {"split1": {}}}
        
        with patch('backend.endpoints.core_logic.multithread') as mock_multithread:
            mock_multithread.return_value = ParseBillResponse(data={})
            
            response = client.post("/parse", json=request_data)
            assert response.status_code == 207
    
    def test_returns_500_on_exception(self, client):
        request_data = {"file.pdf": {"split1": {}}}
        
        with patch('backend.endpoints.core_logic.multithread') as mock_multithread:
            mock_multithread.side_effect = Exception("Test error")
            
            response = client.post("/parse", json=request_data)
            assert response.status_code == 500
    
    def test_500_response_has_detail(self, client):
        request_data = {"file.pdf": {"split1": {}}}
        
        with patch('backend.endpoints.core_logic.multithread') as mock_multithread:
            mock_multithread.side_effect = Exception("Test error")
            
            response = client.post("/parse", json=request_data)
            assert "detail" in response.json()
    
    def test_response_structure_has_data_field(self, client):
        request_data = {"file.pdf": {"split1": {}}}
        
        with patch('backend.endpoints.core_logic.multithread') as mock_multithread:
            mock_multithread.return_value = ParseBillResponse(data={})
            
            response = client.post("/parse", json=request_data)
            data = response.json()
            assert "data" in data
    
    def test_accepts_empty_request(self, client):
        with patch('backend.endpoints.core_logic.multithread') as mock_multithread:
            mock_multithread.return_value = ParseBillResponse(data={})
            
            response = client.post("/parse", json={})
            assert response.status_code == 207
    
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

class TestResponseHeadersAndContentType:
    
    def test_post_job_accepts_multipart(self, client):
        pdf_content = b"%PDF-1.4\ntest\n%%EOF"
        
        with patch('backend.endpoints.core_logic.process_file') as mock_process:
            mock_process.return_value = ProcessPdfResponse(error=False, data={})
            
            # FastAPI test client handles multipart automatically with files parameter
            response = client.post(
                "/job",
                files={"files": ("test.pdf", BytesIO(pdf_content), "application/pdf")}
            )
            
            # If accepted, should not return 415 Unsupported Media Type
            assert response.status_code != 415
    
    def test_parse_accepts_json(self, client):
        with patch('backend.endpoints.core_logic.multithread') as mock_multithread:
            mock_multithread.return_value = ParseBillResponse(data={})
            
            response = client.post(
                "/parse",
                json={"file.pdf": {"split1": {}}},
                headers={"Content-Type": "application/json"}
            )
            
            # If accepted, should not return 415
            assert response.status_code != 415


class TestErrorResponseStructure:

    def test_500_error_structure(self, client):
        with patch('backend.endpoints.core_logic.multithread') as mock_multithread:
            mock_multithread.side_effect = Exception("Internal error")
            
            response = client.post("/parse", json={})
            
            assert response.status_code == 500
            error_data = response.json()
            assert "detail" in error_data
            assert isinstance(error_data["detail"], str)
