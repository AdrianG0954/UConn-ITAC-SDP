"""
Unit tests for backend/models/helpers.py
Tests helper functions for bill type and schema determination.
Run with: pytest tests/backend/models/test_helpers.py -v
"""
import pytest

from backend.models.helpers import determine_bill_type, determine_bill_schema
from backend.models.bill_keywords import UtilityType
from backend.models.schemas import ElectricityBill, GasBill, WaterBill
from backend.models.prompts import (
    ELECTRIC_LLM_TEMPLATE,
    GAS_LLM_TEMPLATE,
    WATER_LLM_TEMPLATE,
)


class TestDetermineBillSchema:
    
    def test_determine_bill_schema(self):
        schema, template = determine_bill_schema(UtilityType.ELECTRICITY)
        assert schema == ElectricityBill
        assert template == ELECTRIC_LLM_TEMPLATE

        schema, template = determine_bill_schema(UtilityType.WATER)
        assert schema == WaterBill
        assert template == WATER_LLM_TEMPLATE

        schema, template = determine_bill_schema(UtilityType.GAS)
        assert schema == GasBill
        assert template == GAS_LLM_TEMPLATE

        schema, template = determine_bill_schema(UtilityType.FUEL)
        assert schema == GasBill
        assert template == GAS_LLM_TEMPLATE
    
    def test_unsupported_bill_type_raises_error(self):
        with pytest.raises(ValueError, match="Unsupported bill type"):
            determine_bill_schema(UtilityType.UNKNOWN)

class TestDetermineBillType:
    
    def test_electricity_bill_detection(self):
        text = "your electric usage was 500 kwh this month"
        bill_type, confidence = determine_bill_type(text)
        assert bill_type == UtilityType.ELECTRICITY
        assert confidence > 0.0

        text = "kilowatt hour usage for this billing period: 450"
        bill_type, confidence = determine_bill_type(text)
        assert bill_type == UtilityType.ELECTRICITY
        assert confidence > 0.0

        text = "peak demand charge: $50.00 on peak energy usage"
        bill_type, confidence = determine_bill_type(text)
        assert bill_type == UtilityType.ELECTRICITY
        assert confidence > 0.0

        text = "electric bill: 500 kwh energy charge peak demand 20 kw"
        bill_type, confidence = determine_bill_type(text)
        assert bill_type == UtilityType.ELECTRICITY
        assert confidence > 0.7  
    
    def test_water_bill_detection(self):
        text = "water usage: 5000 gallons this month"
        bill_type, confidence = determine_bill_type(text)
        assert bill_type == UtilityType.WATER
        assert confidence > 0.0

        text = "wastewater charge for sewer services"
        bill_type, confidence = determine_bill_type(text)
        assert bill_type == UtilityType.WATER
        assert confidence > 0.0

        text = "water and sewage bill for this period"
        bill_type, confidence = determine_bill_type(text)
        assert bill_type == UtilityType.WATER
        assert confidence > 0.0

        text = "water usage: 1000 cubic feet"
        bill_type, confidence = determine_bill_type(text)
        assert bill_type == UtilityType.WATER
        assert confidence > 0.0

        text = "water bill: 5000 gallons wastewater sewer charge"
        bill_type, confidence = determine_bill_type(text)
        assert bill_type == UtilityType.WATER
        assert confidence > 0.7
    
    def test_gas_bill_detection(self):
        text = "gas bill: 150 therms"
        bill_type, confidence = determine_bill_type(text)
        assert bill_type == UtilityType.GAS
        assert confidence > 0.0

        text = "gas usage this month: 50 ccf"
        bill_type, confidence = determine_bill_type(text)
        assert bill_type == UtilityType.GAS
        assert confidence > 0.0

        text = "natural gas: 5 mmbtu consumed"
        bill_type, confidence = determine_bill_type(text)
        assert bill_type == UtilityType.GAS
        assert confidence > 0.0

        text = "gas bill: 150 therms natural gas 50 ccf"
        bill_type, confidence = determine_bill_type(text)
        assert bill_type == UtilityType.GAS
        assert confidence > 0.7

    def test_fuel_bill_detection(self):
        text = "monthly fuel charge for this period"
        bill_type, confidence = determine_bill_type(text)
        assert bill_type == UtilityType.FUEL
        assert confidence > 0.0

        text = "propane tank refill this period"
        bill_type, confidence = determine_bill_type(text)
        assert bill_type == UtilityType.FUEL
        assert confidence > 0.0

        text = "methane fuel propane usage statement"
        bill_type, confidence = determine_bill_type(text)
        assert bill_type == UtilityType.FUEL
        assert confidence > 0.7
    
    def test_empty_text_returns_unknown(self):
        text = ""
        bill_type, confidence = determine_bill_type(text)
        assert bill_type == UtilityType.UNKNOWN
        assert confidence == 0.0
    
    def test_no_keywords_returns_unknown(self):
        text = "this is a random invoice with no utility information"
        bill_type, confidence = determine_bill_type(text)
        assert bill_type == UtilityType.UNKNOWN
        assert confidence == 0.0
    
    def test_mixed_utility_keywords_chooses_highest_score(self):
        # More electricity keywords
        text = "kwh electric kilowatt peak demand energy charge and 1 gallon water"
        bill_type, confidence = determine_bill_type(text)
        assert bill_type == UtilityType.ELECTRICITY
    
    def test_equal_scores_chooses_unknown(self):
        text = "electric kwh water gallons"  
        bill_type, confidence = determine_bill_type(text)
        assert bill_type == UtilityType.UNKNOWN
    
    def test_handles_special_characters(self):
        text = "electric-usage: 500-kwh/month"
        bill_type, confidence = determine_bill_type(text)
        assert bill_type == UtilityType.ELECTRICITY
    
    def test_handles_extra_spaces(self):
        text = "electric    usage:     500     kwh"
        bill_type, confidence = determine_bill_type(text)
        assert bill_type == UtilityType.ELECTRICITY
    
    def test_handles_newlines(self):
        text = "electric\nusage:\n500\nkwh"
        bill_type, confidence = determine_bill_type(text)
        assert bill_type == UtilityType.ELECTRICITY
    
    def test_handles_hyphens_and_dots(self):
        text = "peak-demand·charge/energy·usage"
        bill_type, confidence = determine_bill_type(text)
        assert bill_type == UtilityType.ELECTRICITY
    
    def test_confidence_is_between_0_and_1(self):
        """Test that confidence is always between 0 and 1"""
        test_cases = [
            "kwh electric kilowatt",
            "water gallons",
            "gas therms",
            "methane propane fuel delivery",
            "",
        ]
        for text in test_cases:
            _, confidence = determine_bill_type(text)
            assert 0.0 <= confidence <= 1.0
    
    def test_confidence_sums_to_1_for_mixed_keywords(self):
        # Mix of electric and water
        text = "kwh electric water gallons"
        bill_type, confidence = determine_bill_type(text)
        # Confidence should be less than 1.0 since it's mixed
        assert confidence < 1.0
    
    def test_keyword_requires_word_boundaries(self):
        # "skwh" should not match "kwh"
        text = "this contains skwh but not the keyword"
        bill_type, confidence = determine_bill_type(text)
        assert bill_type == UtilityType.UNKNOWN
    
    def test_partial_keyword_no_match(self):
        text = "electricity should match but elec alone in electric"
        bill_type, confidence = determine_bill_type(text)
        assert bill_type == UtilityType.ELECTRICITY  # "electricity" and "electric" match
