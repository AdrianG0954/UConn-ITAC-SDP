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
    ClassifyPdfResponse, ParseBillResponse, ParsedBillData, JobResponse,
    BillInfo, BillType, BillInfoRequest, FilterBillResponse)
from backend.core.config import MAX_PDF_SIZE, MAX_UPLOAD_LIMIT


sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..')))

@pytest.fixture
def client():
    return TestClient(app)

@pytest.fixture
def mock_pdf_content():
    return b"%PDF-1.4\ntest content\n%%EOF"

class TestCreateJobEndpointHTTP:   
    def test_handles_file_upload_limit(self, client, mock_pdf_content):
        with patch('backend.endpoints.core_logic.run_ocr_pipeline', new_callable=AsyncMock) as mock_pipeline:
            # The return value does not matter here since when it reaches the /job endpoint method, an exception will be
            # triggered
            mock_pipeline.return_value = JobResponse(data={
                "file1.pdf": ClassifyPdfResponse(error=False, info={}),
                "file2.pdf": ClassifyPdfResponse(error=False, info={})

            })
            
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
                    ]
            )
            
            assert response.status_code == 400


    def test_handles_max_pdf_size(self, client, mock_pdf_content):
        with patch('backend.endpoints.core_logic.run_ocr_pipeline', new_callable=AsyncMock) as mock_pipeline:
            # The return value does not matter here since when it reaches the /job endpoint method, an exception will be
            # triggered
            mock_pipeline.return_value = JobResponse(data={
                "file1.pdf": ClassifyPdfResponse(error=False, info={}),
                "file2.pdf": ClassifyPdfResponse(error=False, info={})
            })
            
            beefy_mock_content = mock_pdf_content*900000
            response = client.post(
                "/job",
                files=[
                    ("files", ("file1.pdf", BytesIO(beefy_mock_content), "application/pdf"))
                ]
            )
            
            assert response.status_code == 413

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


class TestFilterEndpointHTTP:    
    def test_returns_207(self, client):
        request_data = {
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
        
        with patch('backend.endpoints.core_logic.start_filtering', new_callable=AsyncMock) as mock_start_filtering:
            mock_start_filtering.return_value = FilterBillResponse(data={})
            
            response = client.post(
                "/filter",
                json=request_data,
                headers={"Idempotency-Key": "test-parse-key-1"}
            )
            assert response.status_code == 207
    
    def test_returns_422_without_idempotency_key(self, client):
        request_data = {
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
        
        response = client.post("/filter", json=request_data)
        # FastAPI returns 422 for missing required header parameters
        assert response.status_code == 422
    
    def test_returns_500_with_detail(self, client):
        request_data = {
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
        
        with patch('backend.endpoints.core_logic.start_filtering', new_callable=AsyncMock) as mock_start_filtering:
            mock_start_filtering.side_effect = Exception("Test error")
            
            response = client.post(
                "/filter",
                json=request_data,
                headers={"Idempotency-Key": "test-parse-key-2"}
            )
            assert response.status_code == 500
            assert "detail" in response.json()