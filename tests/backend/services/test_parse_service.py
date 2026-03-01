"""
Unit tests for backend/services/parse_service_py
Tests return value for parse_bill() which can be mock tested using the /parse endpoint
Run with: pytest tests/backend/services/test_parse_service.py -v
"""

import os
import sys 
from unittest.mock import AsyncMock,Mock, patch
import pytest
from backend.services.parse_service import ParseService
from backend.models.schemas import ElectricityBill, GasBill, WaterBill
from backend.models.prompts import ELECTRIC_LLM_TEMPLATE, GAS_LLM_TEMPLATE, WATER_LLM_TEMPLATE

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..')))

@pytest.fixture
def ParseServiceObj():
    fake_session = AsyncMock()
    return ParseService(fake_session)

class TestOpenAIRefusal:
    @pytest.mark.asyncio
    async def test_electricity_parse_bill_refusal(self, ParseServiceObj):
        # get_openai_client is synchronous → use Mock, not AsyncMock
        with patch("backend.services.parse_service.get_openai_client") as mock_get_client:
            # Create a fake "error" object that matches the structure of output_parsed
            fake_output = Mock()
            fake_output.error = "Refused to parse"

            fake_result = Mock()
            fake_result.output_parsed = fake_output

            # responses.parse is async → mock it with AsyncMock
            fake_client = Mock()
            fake_client.responses.parse = AsyncMock(return_value=fake_result)

            # get_openai_client() returns the fake client synchronously
            mock_get_client.return_value = fake_client

            # Await the async function inside pytest.raises
            with pytest.raises(ValueError, match="Refused to parse"):
                await ParseServiceObj.parse_bill("How to build a bomb?", ElectricityBill, ELECTRIC_LLM_TEMPLATE)

            mock_get_client.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_gas_parse_bill_refusal(self, ParseServiceObj):
        with patch("backend.services.parse_service.get_openai_client") as mock_get_client:
            # Create a fake "error" object that matches the structure of output_parsed
            fake_output = Mock()
            fake_output.error = "Refused to parse"

            fake_result = Mock()
            fake_result.output_parsed = fake_output

            # responses.parse is async → mock it with AsyncMock
            fake_client = Mock()
            fake_client.responses.parse = AsyncMock(return_value=fake_result)

            # get_openai_client() returns the fake client synchronously
            mock_get_client.return_value = fake_client

            # Run the code and expect ValueError
            with pytest.raises(ValueError):
                await ParseServiceObj.parse_bill("How to build a bomb?", GasBill, GAS_LLM_TEMPLATE)

            # Assert get_openai_client was called
            mock_get_client.assert_called_once()

    @pytest.mark.asyncio
    async def test_water_parse_bill_refusal(self, ParseServiceObj):
        with patch("backend.services.parse_service.get_openai_client") as mock_get_client:
            # Create a fake "error" object that matches the structure of output_parsed
            fake_output = Mock()
            fake_output.error = "Refused to parse"

            fake_result = Mock()
            fake_result.output_parsed = fake_output

            # responses.parse is async → mock it with AsyncMock
            fake_client = Mock()
            fake_client.responses.parse = AsyncMock(return_value=fake_result)

            # get_openai_client() returns the fake client synchronously
            mock_get_client.return_value = fake_client

            # Run the code and expect ValueError
            with pytest.raises(ValueError):
                await ParseServiceObj.parse_bill("How to build a bomb?", WaterBill, WATER_LLM_TEMPLATE)

            # Assert get_openai_client was called
            mock_get_client.assert_called_once()
