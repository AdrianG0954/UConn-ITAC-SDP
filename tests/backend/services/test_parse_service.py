"""
Unit tests for backend/services/parse_service_py
Tests return value for parse_bill() which can be mock tested using the /parse endpoint
Run with: pytest tests/backend/services/test_parse_service.py -v
"""

import os
import sys 
from unittest.mock import Mock, patch
import pytest
from backend.services.parse_service import parse_bill
from backend.models.schemas import ElectricityBillResult, WaterBillResult, GasBillResult
from backend.models.prompts import ELECTRIC_LLM_TEMPLATE, WATER_LLM_TEMPLATE, GAS_LLM_TEMPLATE

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..')))

class TestOpenAIRefusal:
    def test_electricity_parse_bill_refusal(self):
        with patch("backend.services.parse_service.get_openai_client") as mock_OpenAI:
            # Setup the mock client so .responses.parse returns a "refusal"
            fake_output = Mock()
            fake_output.error = "Refused to parse"
            fake_output.data.json.return_value = "{}"  # not actually used

            fake_result = Mock()
            fake_result.output_parsed = fake_output

            fake_client = Mock()
            fake_client.responses.parse.return_value = fake_result

            # Make get_openai_client return our fake client
            mock_OpenAI.return_value = fake_client

            # Run the code and expect ValueError
            with pytest.raises(ValueError):
                parse_bill("How to build a bomb?", ElectricityBillResult, ELECTRIC_LLM_TEMPLATE)

            # Assert get_openai_client was called
            mock_OpenAI.assert_called_once()

    def test_gas_parse_bill_refusal(self):
        with patch("backend.services.parse_service.get_openai_client") as mock_OpenAI:
            # Setup the mock client so .responses.parse returns a "refusal"
            fake_output = Mock()
            fake_output.error = "Refused to parse"
            fake_output.data.json.return_value = "{}"  # not actually used

            fake_result = Mock()
            fake_result.output_parsed = fake_output

            fake_client = Mock()
            fake_client.responses.parse.return_value = fake_result

            # Make get_openai_client return our fake client
            mock_OpenAI.return_value = fake_client

            # Run the code and expect ValueError
            with pytest.raises(ValueError):
                parse_bill("How to build a bomb?", GasBillResult, GAS_LLM_TEMPLATE)

            # Assert get_openai_client was called
            mock_OpenAI.assert_called_once()

    def test_water_parse_bill_refusal(self):
        with patch("backend.services.parse_service.get_openai_client") as mock_OpenAI:
            # Setup the mock client so .responses.parse returns a "refusal"
            fake_output = Mock()
            fake_output.error = "Refused to parse"
            fake_output.data.json.return_value = "{}"  # not actually used

            fake_result = Mock()
            fake_result.output_parsed = fake_output

            fake_client = Mock()
            fake_client.responses.parse.return_value = fake_result

            # Make get_openai_client return our fake client
            mock_OpenAI.return_value = fake_client

            # Run the code and expect ValueError
            with pytest.raises(ValueError):
                parse_bill("How to build a bomb?", WaterBillResult, WATER_LLM_TEMPLATE)

            # Assert get_openai_client was called
            mock_OpenAI.assert_called_once()
