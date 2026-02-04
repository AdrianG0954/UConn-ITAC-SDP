from pydantic import BaseModel
from typing import Optional, Literal

# Schemas
class ElectricityCharges(BaseModel):
    kwh: Optional[dict[str, float]] = None
    kw: Optional[dict[str, float]] = None
    kva: Optional[dict[str, float]] = None

class ElectricityUsage(BaseModel):
    on_peak: Optional[float] = None
    off_peak: Optional[float] = None
    total: Optional[float] = None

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

class ElectricityBillResult(BaseModel):
    status: Literal["success", "error"]
    error: Optional[str] = None
    data: Optional[ElectricityBill] = None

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

class WaterBillResult(BaseModel):
    status: Literal["success", "error"]
    error: Optional[str] = None
    data: Optional[WaterBill] = None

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

class GasBillResult(BaseModel):
    status: Literal["success", "error"]
    error: Optional[str] = None
    data: Optional[GasBill] = None

# Batch schemas
ElectricityBillJson = {
    "type": "object",
    "properties": {
        "billing_period_start_date": {"type": ["string", "null"]},
        "billing_period_end_date": {"type": ["string", "null"]},
        "monthly_usage": {
            "type": ["object", "null"],
            "properties": {
                "on_peak": {"type": ["number", "null"]},
                "off_peak": {"type": ["number", "null"]},
                "total": {"type": ["number", "null"]}
            },
            "required": ["on_peak", "off_peak", "total"],
            "additionalProperties": False
        },
        "total_demand_use_kw": {"type": ["number", "null"]},
        "total_demand_use_kva": {"type": ["number", "null"]},
        "power_factor": {"type": ["number", "null"]},
        "supply_charges": {
            "type": ["object", "null"],
            "properties": {
                "kWh": {
                    "type": ["object", "null"],
                    "additionalProperties": False
                },
                "kW": {
                    "type": ["object", "null"],
                    "additionalProperties": False
                },
                "kVA": {
                    "type": ["object", "null"],
                    "additionalProperties": False
                }
            },
            "required": ["kWh", "kW", "kVA"],
            "additionalProperties": False
        },
        "delivery_charges": {
            "type": ["object", "null"],
            "properties": {
                "kWh": {
                    "type": ["object", "null"],
                    "additionalProperties": False
                },
                "kW": {
                    "type": ["object", "null"],
                    "additionalProperties": False
                },
                "kVA": {
                    "type": ["object", "null"],
                    "additionalProperties": False
                }
            },
            "required": ["kWh", "kW", "kVA"],
            "additionalProperties": False
        },
        "sales_tax": {"type": ["number", "null"]},
        "late_fees": {"type": ["number", "null"]},
        "fixed_fees": {"type": ["number", "null"]},
        "other_charges": {
            "type": ["object", "null"],
            "additionalProperties": False
        },
        "total_current_charges": {"type": ["number", "null"]}
    },
    "required": [
        "billing_period_start_date",
        "billing_period_end_date",
        "monthly_usage",
        "total_demand_use_kw",
        "total_demand_use_kva",
        "power_factor",
        "supply_charges",
        "delivery_charges",
        "sales_tax",
        "late_fees",
        "fixed_fees",
        "other_charges",
        "total_current_charges"
    ],
    "additionalProperties": False
}