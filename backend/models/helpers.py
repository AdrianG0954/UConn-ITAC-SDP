import re

from backend.models.schemas import ElectricityBill, WaterBill, GasBill
from backend.models.prompts import (
    ELECTRIC_LLM_TEMPLATE,
    GAS_LLM_TEMPLATE,
    WATER_LLM_TEMPLATE,
)
from backend.models.bill_keywords import (
    UtilityType,
    electricity_bill_keywords,
    water_bill_keywords,
    gas_bill_keywords,
    fuel_bill_keywords,
)

# sorted keywords for faster matching
ELEC_KEYS = sorted(electricity_bill_keywords.keys(), key=len, reverse=True)
WATER_KEYS = sorted(water_bill_keywords.keys(), key=len, reverse=True)
GAS_KEYS = sorted(gas_bill_keywords.keys(), key=len, reverse=True)
FUEL_KEYS = sorted(fuel_bill_keywords.keys(), key=len, reverse=True)

def determine_bill_schema(billType: UtilityType) -> tuple:
    if billType == UtilityType.ELECTRICITY:
        return ElectricityBill, ELECTRIC_LLM_TEMPLATE
    elif billType == UtilityType.WATER:
        return WaterBill, WATER_LLM_TEMPLATE
    elif billType == UtilityType.GAS:
        return GasBill, GAS_LLM_TEMPLATE
    elif billType == UtilityType.FUEL:
        return GasBill, GAS_LLM_TEMPLATE
    else:
        raise ValueError("Unsupported bill type")

def determine_bill_type(page_text: str) -> tuple[UtilityType, float]:
    page_text = page_text.lower()
    elec_regex = "|".join([fr"\b{re.escape(keyword)}\b" for keyword in ELEC_KEYS])
    water_regex = "|".join([fr"\b{re.escape(keyword)}\b" for keyword in WATER_KEYS])
    gas_regex = "|".join([fr"\b{re.escape(keyword)}\b" for keyword in GAS_KEYS])
    fuel_regex = "|".join([fr"\b{re.escape(keyword)}\b" for keyword in FUEL_KEYS])

    cleaned_text = re.sub(r"[-·/]|[^a-z0-9\s]", " ", page_text)
    cleaned_text = re.sub(r"\s+", " ", cleaned_text).strip()

    elec_score = 0
    water_score = 0
    gas_score = 0
    fuel_score = 0

    # Text is already lowercase, so no need for re.IGNORECASE
    elec_matches = re.findall(elec_regex, cleaned_text)
    for match in elec_matches:
        elec_score += electricity_bill_keywords.get(match, 0)

    water_matches = re.findall(water_regex, cleaned_text)
    for match in water_matches:
        water_score += water_bill_keywords.get(match, 0)

    gas_matches = re.findall(gas_regex, cleaned_text)
    for match in gas_matches:
        gas_score += gas_bill_keywords.get(match, 0)

    fuel_matches = re.findall(fuel_regex, cleaned_text)
    for match in fuel_matches:
        fuel_score += fuel_bill_keywords.get(match, 0)

    scores = {
        UtilityType.ELECTRICITY: elec_score,
        UtilityType.WATER: water_score,
        UtilityType.GAS: gas_score,
        UtilityType.FUEL: fuel_score,
    }
    total_score = sum(scores.values())
    if total_score == 0:
        return UtilityType.UNKNOWN, 0.0

    max_score = max(scores.values())
    winners = [t for t, s in scores.items() if s == max_score]
    if len(winners) != 1:
        return UtilityType.UNKNOWN, 0.0
    return winners[0], max_score / total_score