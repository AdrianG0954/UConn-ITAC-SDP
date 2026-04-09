"""
Unit tests for backend/services/parse_service.py
Tests ParseService methods and OpenAI integration
Run with: pytest tests/backend/services/test_parse_service.py -v
"""

import pytest
from unittest.mock import Mock, patch, AsyncMock
from backend.services.parse_service import ParseService
from backend.models.schemas import ElectricityBill
from backend.models.prompts import ELECTRIC_LLM_TEMPLATE

class TestParseServiceOpenAI:
    """Test OpenAI integration in ParseService"""
    
    @pytest.mark.asyncio
    async def test_parse_bill_handles_openai_refusal(self):
        """Test that parse_bill raises ValueError when OpenAI refuses to parse"""
        # Mock database session
        mock_session = AsyncMock()
        parse_service = ParseService(mock_session)
        
        # Mock OpenAI client to return a refusal
        mock_output = Mock()
        mock_output.error = "Content policy violation"
        mock_output.data.json.return_value = "{}"
        
        mock_result = Mock()
        mock_result.output_parsed = mock_output
        
        with patch("backend.services.parse_service.get_openai_client") as mock_client:
            mock_client.return_value.responses.parse = AsyncMock(return_value=mock_result)
            
            # Should raise ValueError when OpenAI refuses
            with pytest.raises(ValueError, match="Content policy violation"):
                await parse_service.parse_bill(
                    "inappropriate content",
                    None,
                    ElectricityBill,
                    ELECTRIC_LLM_TEMPLATE,
                )
    
    @pytest.mark.asyncio
    async def test_parse_bill_returns_parsed_data(self):
        """Test that parse_bill returns data when successful"""
        mock_session = AsyncMock()
        parse_service = ParseService(mock_session)
        
        # Mock successful OpenAI response
        mock_data = Mock()
        mock_data.json.return_value = '{"billing_period_start_date": "2024-01-01"}'
        
        mock_output = Mock()
        mock_output.error = None
        mock_output.data = mock_data
        
        mock_result = Mock()
        mock_result.output_parsed = mock_output
        
        with patch("backend.services.parse_service.get_openai_client") as mock_client:
            mock_client.return_value.responses.parse = AsyncMock(return_value=mock_result)
            
            result = await parse_service.parse_bill(
                "valid bill text",
                None,
                ElectricityBill,
                ELECTRIC_LLM_TEMPLATE,
            )
            
            assert result == {"billing_period_start_date": "2024-01-01"}
            mock_client.assert_called_once()
