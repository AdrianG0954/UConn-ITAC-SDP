import re

from backend.models.bill_keywords import UtilityType
from backend.models.schemas import ElectricityBill, GasBill, WaterBill
from backend.models.prompts import ELECTRIC_LLM_TEMPLATE, GAS_LLM_TEMPLATE, WATER_LLM_TEMPLATE
from backend.models.bill_keywords import (
    UtilityType,
    electricity_bill_keywords,
    water_bill_keywords,
    gas_bill_keywords,
)

def determine_bill_schema(billType: UtilityType) -> tuple:
    if billType == UtilityType.ELECTRICITY:
        return ElectricityBill, ELECTRIC_LLM_TEMPLATE
    elif billType == UtilityType.WATER:
        return WaterBill, WATER_LLM_TEMPLATE
    elif billType == UtilityType.GAS:
        return GasBill, GAS_LLM_TEMPLATE
    else:
        raise ValueError("Unsupported bill type")

def determine_bill_type(page_text: str) -> tuple[UtilityType, float]:
    elec_regex = "|".join([fr"\b{re.escape(keyword)}\b" for keyword in sorted(electricity_bill_keywords.keys(), key=len, reverse=True)])
    water_regex = "|".join([fr"\b{re.escape(keyword)}\b" for keyword in sorted(water_bill_keywords.keys(), key=len, reverse=True)])
    gas_regex = "|".join([fr"\b{re.escape(keyword)}\b" for keyword in sorted(gas_bill_keywords.keys(), key=len, reverse=True)])

    # "clean" the text for matching: remove - newlines, extra spaces, etc.
    cleaned_text = re.sub(r"[-·/]|[^a-z0-9\s]", " ", page_text)
    cleaned_text = re.sub(r"\s+", " ", cleaned_text).strip()

    elec_score = 0
    water_score = 0
    gas_score = 0

    elec_matches = re.findall(elec_regex, cleaned_text, re.IGNORECASE)
    for match in elec_matches:
        elec_score += electricity_bill_keywords.get(match, 0)

    water_matches = re.findall(water_regex, cleaned_text, re.IGNORECASE)
    for match in water_matches:
        water_score += water_bill_keywords.get(match, 0)

    gas_matches = re.findall(gas_regex, cleaned_text, re.IGNORECASE)
    for match in gas_matches:
        gas_score += gas_bill_keywords.get(match, 0)

    total_score = elec_score + water_score + gas_score
    if total_score == 0:
        return UtilityType.UNKNOWN, 0.0

    if elec_score > water_score and elec_score > gas_score:
        return UtilityType.ELECTRICITY, elec_score / total_score
    elif water_score > gas_score:
        return UtilityType.WATER, water_score / total_score
    else:
        return UtilityType.GAS, gas_score / total_score