from backend.models.schemas import ElectricityBill, GasBill, WaterBill
from backend.models.prompts import ELECTRIC_LLM_TEMPLATE, GAS_LLM_TEMPLATE, WATER_LLM_TEMPLATE
import pymupdf

# TODO: update with Ryans code
def determine_bill_type(billType):
    if billType == "Electric":
        bill_schema = ElectricityBill
        template = ELECTRIC_LLM_TEMPLATE
    elif billType == "Water":
        bill_schema = WaterBill
        template = WATER_LLM_TEMPLATE
    elif billType == "Gas":
        bill_schema = GasBill
        template = GAS_LLM_TEMPLATE
    else:
        # Would be for MISC/OTHER types
        # TODO: define a generic schema and template
        raise ValueError("Unsupported bill type")

    return bill_schema, template

