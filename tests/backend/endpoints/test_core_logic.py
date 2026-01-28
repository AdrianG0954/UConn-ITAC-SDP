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
from backend.endpoints.schemas import ProcessPdfResponse, ParseBillResponse, ParsedBillData, ProcessJobResponse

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
            mock_pipeline.return_value = {
                "file1.pdf": {"error": False, "data": {}},
                "file2.pdf": {"error": False, "data": {}}
            }
            
            response = client.post(
                "/job",
                files=[
                    ("files", ("file1.pdf", BytesIO(mock_pdf_content), "application/pdf")),
                    ("files", ("file2.pdf", BytesIO(mock_pdf_content), "application/pdf")),
                ]
            )
            
            assert response.status_code == 207
            data = response.json()
            assert "file1.pdf" in data
            assert "file2.pdf" in data
    
    def test_response_structure_has_required_fields(self, client, mock_pdf_content):
        with patch('backend.endpoints.core_logic.run_ocr_pipeline', new_callable=AsyncMock) as mock_pipeline:
            mock_pipeline.return_value = {"test.pdf": {"error": False, "data": {}}}
            
            response = client.post(
                "/job",
                files={"files": ("test.pdf", BytesIO(mock_pdf_content), "application/pdf")}
            )
            
            data = response.json()
            assert "error" in data["test.pdf"]
            assert isinstance(data["test.pdf"]["error"], bool)
            assert "data" in data["test.pdf"]
    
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
                    "split": (0, 1),
                    "bill_type": {"name": "electricity", "confidence": 0.9}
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
                    "split": (0, 1),
                    "bill_type": {"name": "electricity", "confidence": 0.9}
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
                    "split": (0, 1),
                    "bill_type": {"name": "electricity", "confidence": 0.9}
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
                    "split": (0, 1),
                    "bill_type": {"name": "gas", "confidence": 0.85}
                }
            }
        }
        
        mock_response = ParseBillResponse(
            data={
                "gas":{
                "file.pdf": {
                    "Bill_0": ParsedBillData(
                        error=False,
                        bill_type="gas",
                        retryable=False,
                        parsed_bill={}
                    )
                }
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
            
            split_data = data["data"]["gas"]["file.pdf"]["Bill_0"]
            assert "error" in split_data
            assert "retryable" in split_data
            assert "parsed_bill" in split_data
