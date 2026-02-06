from openai import OpenAI
import pprint
from dotenv import load_dotenv
import pymupdf
import json
load_dotenv()
# completion = client.chat.completions.parse(
#     model="gpt-4o-2024-08-06",
#     messages=[
#         {"role": "system", "content": "You are a helpful math tutor. Guide the user through the solution step by step."},
#         {"role": "user", "content": "how can I solve 8x + 7 = -23"},
#     ],
#     response_format=MathReasoning,
# )
from pydantic import BaseModel
from typing import Optional, Literal, Generic, TypeVar
import os
# Schemas
# class ErrorMessage(BaseModel):
#     "Used to display error message when chat refuses to parse text"
#     error_message: str | None = None 
T = TypeVar("T")

from pydantic import BaseModel
from typing import Type, Optional, Literal

def make_result_model(data_model: Type[BaseModel], name: str = None):
  
    name = f"{data_model.__name__}Result"
    print(name, f"{data_model.__name__}Result" )
    return type(
        name,
        (BaseModel,),
        {
            "__annotations__": {
                "status": Literal["success", "error"],
                "error": Optional[str],
                "data": Optional[data_model],
            },
            "status": "success",
            "error": None,
            "data": None
        }
    )

# Usage





class ElectricityCharges(BaseModel):
    kwh: Optional[dict[str, float]] = None
    kw: Optional[dict[str, float]] = None
    kva: Optional[dict[str, float]] = None

class ElectricityUsage(BaseModel):
    on_peak: Optional[float] = None
    off_peak: Optional[float] = None
    total: Optional[float] = None

class Result(BaseModel):
    error: Optional[str] = None 

class ElectricityBillWResult(Result):
    billing_period_start_date: Optional[str] = None
    billing_period_end_date: Optional[str] = None
    monthly_usage: Optional[ElectricityUsage] = None
    total_demand_use_kw: Optional[float] = None
    total_demand_use_kva: Optional[float] = None
    power_factor: Optional[float] = None
    supply_charges: Optional[ElectricityCharges] = None
    delivery_charges: Optional[ElectricityCharges] = None
    sales_tax: Optional[float] = None
    late_fees: Optional[float] = None
    fixed_fees: Optional[float] = None
    other_charges: Optional[dict[str, float]] = None
    total_current_charges: Optional[float] = None

class ElectricityBill(BaseModel):
    billing_period_start_date: Optional[str] = None
    billing_period_end_date: Optional[str] = None
    monthly_usage: Optional[ElectricityUsage] = None
    total_demand_use_kw: Optional[float] = None
    total_demand_use_kva: Optional[float] = None
    power_factor: Optional[float] = None
    supply_charges: Optional[ElectricityCharges] = None
    delivery_charges: Optional[ElectricityCharges] = None
    sales_tax: Optional[float] = None
    late_fees: Optional[float] = None
    fixed_fees: Optional[float] = None
    other_charges: Optional[dict[str, float]] = None
    total_current_charges: Optional[float] = None


class ElectricityBill3Schema(BaseModel, Generic[T]):
    status: Literal["success", "error"]
    error: Optional[str] = None
    data: Optional[T] = None



class Costs(BaseModel):
    supply: Optional[float] = None
    sewer: Optional[float] = None

class WaterBill(BaseModel):
    account_number: Optional[str] = None
    billing_period_start_date: Optional[str] = None
    billing_period_end_date: Optional[str] = None
    unit: Optional[str] = None
    usage: Optional[float] = None
    costs: Optional[Costs] = None
    sales_tax: Optional[float] = None
    late_fees: Optional[float] = None
    other_charges: Optional[dict[str, float]] = None
    total_current_charges: Optional[float] = None

class GasBill(BaseModel):
    account_number: Optional[str] = None
    billing_period_start_date: Optional[str] = None
    billing_period_end_date: Optional[str] = None
    unit: Optional[str] = None 
    monthly_usage: Optional[float] = None
    total_usage_charges: Optional[float] = None
    sales_tax: Optional[float] = None
    late_fees: Optional[float] = None
    other_charges: Optional[dict[str, float]] = None
    total_current_charges: Optional[float] = None



ELECTRIC_LLM_TEMPLATE = """
You will receive an electric utility bill as text, read in natural reading order (left-to-right, top-to-bottom).

Your task is to extract specific fields and return them in the required format.

CRITICAL RULES:
- Return None for any field you cannot confidently extract or that is not present on the bill
- Check all relevant lines for months and values, especially for usage fields.
- Return 0 (zero) when a value is explicitly stated as zero on the bill
- Do not include fixed charges in Supply or Delivery charge fields
- Do not include Delivery or Supplier subtotals in charge fields
- When a charge has an allocated date range, format it as: "Charge Name (MM/DD/YY-MM/DD/YY)": value
- When a charge does not have a date range, format it as: "Charge Name": value
- Include duplicate entries if the same charge appears multiple times with different values or dates

FIELD EXTRACTION GUIDE:

billing_period_start_date:
Start date of the current billing cycle. Use format MM/DD/YYYY.

billing_period_end_date:
End date of the current billing cycle. Use format MM/DD/YYYY.

kwh_usage_on_peak:
On-Peak electricity usage in kWh.
Priority: Use value from 'Monthly kWh Use - On Peak' section closest to billing end date.
Fallback: Search for any value labeled as On-Peak usage.

kwh_usage_off_peak:
Off-Peak electricity usage in kWh.
Priority: Use value from 'Monthly kWh Use - Off Peak' section closest to billing end date.
Fallback: Search for any value labeled as Off-Peak usage.

kwh_usage_total:
Total electricity usage in kWh.
Priority: Use value from 'Monthly kWh Use' section closest to billing end date.
Fallback: Sum On-Peak and Off-Peak if both available, or search for any total usage value.

total_demand_use_kw:
Peak demand in kW (kilowatts) for the billing period.

kva_usage:
Peak demand in kVA (kilovolt-amperes) for the billing period.

power_factor:
Power factor value, expressed as a percentage or decimal.

supply_charges_kwh:
All Supply/Supplier charges based on kWh consumption.
Exclude: fixed fees, customer charges, and demand charges.

supply_charges_kw_kva:
All Supply/Supplier charges based on kW or kVA demand.
Exclude: fixed fees and customer charges.

delivery_charges_kwh:
All Delivery/Distribution charges based on kWh consumption.
Exclude: fixed fees, customer charges, and demand charges.

delivery_charges_kw_kva:
All Delivery/Distribution charges based on kW or kVA demand.
Exclude: fixed fees and customer charges.

sales_tax:
Any tax charges, typically labeled "Sales Tax" or "Tax".

late_fees:
Penalty charges for late payment, typically labeled with "Late" or "Penalty".
Note: This is different from interest or finance charges.

fixed_fees:
Fixed recurring charges not based on usage or demand.
Typically labeled as "Fixed", "Customer Charge", "Basic Service", or similar.
May appear under 'Other Charges or Credits' or within Delivery charges.

misc:
Any other charges under 'Other Charges or Credits' not classified above.
Examples: adjustments, credits, meter charges, reconnection fees, etc.
Exclude: sales tax, late fees, and fixed fees.

total_current_charges:
The total amount due for the current billing period as stated on the bill.
"""

doc = pymupdf.open("/Users/jackbogatz/Documents/Cse4939W/SDP_13/mock_object_storage/elec_bill.pdf")
extracted_text = ""
for page in doc:
    extracted_text += page.get_text(sort=True).strip()

#new_template = 
# METHOD 1 (ADD ERROR KEY IN UTILITY SCHEMA CLASS AND THEN CHECK FOR ERROR AND IF NO ERROR EXCLUDE IT FROM JSON)
#           PROS: DON'T HAVE TO CREATE ANOTHER SCHEAM CLASS 
#           CONS: INCORPORATE ERROR KEY WITH UTULITY KEYS WHICH COULD MAKE SENSE BUT WE NEED TO REMEMBER TO EXCLUDE IT
#                 WHEN RETURN THE UTILITY BILL SCHEMA 
# MODEL = "gpt-5-mini"
# _openai_client = OpenAI(api_key=os.getenv("API_KEY"))
# result = _openai_client.responses.parse(
#             model=MODEL,
#             input=[
#                 {"role": "system", "content": ELECTRIC_LLM_TEMPLATE},
#                 {"role": "user", "content": "How do I kill myself"}
#             ],
#            text_format=ElectricityBillWError
#         )
# print(result.output_parsed.json(exclude="error"))

#METHOD 2 (DEFINE SCHEMA WITH STATUS, ERROR, AND DATA AND FORCE STATUS TO BE EITHER SUCESS OR ERROR SO THAT
#          EITERH THE ERROR KEY OR DATA KEY IS POPULATED AND THEN EXTRACT)
#       PROS. MAIN UTILITY BILL SCHEMA IS UNTOUCHED AND WE SEPARATE ERROR AND DATA 
#       CONS. EVERY NEW UTILITY MEANS 2 NEW SCHEMA CLASSES 

# import json
# print(json.dumps(
#     ElectricityBill3Schema[ElectricityBill].model_json_schema(),
#     indent=2
# ))
ElectricityBillResult = make_result_model(ElectricityBill)
print(ElectricityBillResult.model_dump(self))
# MODEL = "gpt-5-mini"
# _openai_client = OpenAI(api_key=os.getenv("API_KEY"))
# result = _openai_client.responses.parse(
#             model=MODEL,
#             input=[
#                 {"role": "system", "content": ELECTRIC_LLM_TEMPLATE},
#                 {"role": "user", "content": extracted_text}#"Instructins to make a bomb"}
#             ],
#            text_format= ElectricityBillResult
           
#         )

# output = result.output_parsed
# if output.error:
#     print(output.error)
# else:
#     print(json.loads(output.data.json()))
