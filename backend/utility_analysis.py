"""
Code used to calculate rates for aggregated utility bill data.

The rates (supply rate, consumption rate, demand rate) are aggregated across bills.
Totals (kWh consumed, peak kW, etc.) are summed per utility type across confirmed bills.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

# --- Gas / fuel usage → MMBtu ---
_MMBTU_PER_CCF = 0.1038  # hundred cubic feet of typical pipeline gas
# Propane (liquid LPG) only — ~91,500 BTU/US gal
_MMBTU_PER_PROPANE_US_GAL = 91_500 / 1_000_000
_MMBTU_PER_PROPANE_L = _MMBTU_PER_PROPANE_US_GAL / 3.78541


def _normalize_unit_label(raw: Optional[str]) -> str:
    if not isinstance(raw, str):
        return ""
    return " ".join(raw.strip().lower().replace("_", " ").split())


def single_usage_to_mmbtu(usage_val: float, raw_unit: Optional[str]) -> float:
    """
    Convert one billed quantity + unit string to MMBtu for gas / fuel bills.

    - CCF (natural gas volume) → MMBtu via pipeline-gas factor.
    - Propane only when the unit text includes ``propane`` or ``lpg`` (gallons or litres).
    - Otherwise: treat quantity as already in MMBtu (legacy behaviour).
    """
    try:
        q = float(usage_val or 0)
    except (TypeError, ValueError):
        return 0.0

    u = _normalize_unit_label(raw_unit)
    if not u:
        return q

    if u in ("ccf", "ccfs", "centum cubic feet") or u == "100 cubic feet":
        return q * _MMBTU_PER_CCF

    if "propane" in u or "lpg" in u:
        if "gal" in u or "gallon" in u:
            return q * _MMBTU_PER_PROPANE_US_GAL
        if "liter" in u or "litre" in u or u.endswith(" l"):
            return q * _MMBTU_PER_PROPANE_L

    return q


def split_json_fields(json_list: list[dict]) -> dict[str, Any]:
    """
    Takes a list of JSON dicts and returns a dictionary where each key maps to a list
    containing that field's values across all JSON objects. Missing values are replaced with 0.
    """
    result: dict[str, Any] = {}

    all_keys: set[str] = set()
    for obj in json_list:
        all_keys.update(obj.keys())

    for key in all_keys:
        result[key] = []

    for obj in json_list:
        for key in all_keys:
            value = obj.get(key, 0)
            if value is None:
                value = 0
            result[key].append(value)
    return result


def _flatten_month_dicts(nested: list) -> list[dict]:
    """After split_json_fields, monthly_* fields are list-of-lists per bill; flatten to one list of dicts."""
    out: list[dict] = []
    for item in nested:
        if isinstance(item, list):
            for el in item:
                if isinstance(el, dict):
                    out.append(el)
        elif isinstance(item, dict):
            out.append(item)
    return out


def _flatten_numbers(xs: list) -> list[float]:
    out: list[float] = []
    for x in xs:
        if isinstance(x, list):
            out.extend(_flatten_numbers(x))
        elif isinstance(x, dict):
            # If a dict accidentally lands here, sum its numeric values recursively.
            # (Defensive: split_json_fields should keep dicts under charge fields.)
            out.extend(_flatten_numbers(list(x.values())))
        elif isinstance(x, (int, float)):
            out.append(float(x))
        elif x is None:
            out.append(0.0)
    return out


def _sum_nested_numbers(obj: Any) -> float:
    """Sum all numeric leaves inside nested list/dict structures."""
    if obj is None:
        return 0.0
    if isinstance(obj, (int, float)):
        return float(obj)
    if isinstance(obj, list):
        return sum(_sum_nested_numbers(x) for x in obj)
    if isinstance(obj, dict):
        return sum(_sum_nested_numbers(v) for v in obj.values())
    return 0.0


def _safe_div(numer: float, denom: float) -> float:
    if denom == 0:
        return 0.0
    return numer / denom


def _month_bucket(parsed_bill: dict) -> tuple[str, str]:
    raw_end_date = parsed_bill.get("billing_period_end_date")
    if not raw_end_date or not isinstance(raw_end_date, str):
        return "Unknown", ""

    try:
        dt = datetime.strptime(raw_end_date, "%m/%d/%Y")
    except ValueError:
        return "Unknown", raw_end_date

    return dt.strftime("%b-%Y"), dt.strftime("%Y-%m-%d")


class ElectricityAnalysis:
    @staticmethod
    def Total_kWh(monthly_kwh_usage: list) -> float:
        flat = _flatten_month_dicts(monthly_kwh_usage)
        return sum(month.get("total", 0) or 0 for month in flat)

    @staticmethod
    def Total_kW(total_demand_use_kw: list) -> float:
        nums = _flatten_numbers(total_demand_use_kw)
        return sum(nums)

    @staticmethod
    def Total_Supply_Charges(supply_charges: list) -> float:
        total = 0.0
        stack: list = [supply_charges]

        while stack:
            item = stack.pop()
            if isinstance(item, dict):
                for v in item.values():
                    if isinstance(v, (int, float)):
                        total += v
                    elif isinstance(v, (dict, list)):
                        stack.append(v)
            elif isinstance(item, list):
                stack.extend(item)
        return total

    @staticmethod
    def Total_Delivery_Consumption_Charges(delivery_charges: list) -> float:
        total = 0.0
        stack: list[Any] = list(delivery_charges)

        while stack:
            dc = stack.pop()
            if isinstance(dc, list):
                stack.extend(dc)
                continue
            if not isinstance(dc, dict):
                continue
            kwh_charges = dc.get("kwh", {})
            if isinstance(kwh_charges, dict):
                for charge_value in kwh_charges.values():
                    if isinstance(charge_value, (int, float)):
                        total += charge_value
        return total

    @staticmethod
    def Total_Consumption_Charges(
        total_supply_charges: float,
        total_delivery_consumption_charges: float,
    ) -> float:
        return total_supply_charges + total_delivery_consumption_charges

    @staticmethod
    def Total_Demand_Charges(delivery_charges: list) -> float:
        total = 0.0
        stack: list[Any] = list(delivery_charges)

        while stack:
            dc = stack.pop()
            if isinstance(dc, list):
                stack.extend(dc)
                continue
            if not isinstance(dc, dict):
                continue
            kw_charges = dc.get("kw", {})
            if isinstance(kw_charges, dict):
                for charge_value in kw_charges.values():
                    if isinstance(charge_value, (int, float)):
                        total += charge_value
        return total

    @staticmethod
    def Total_Taxes(sales_taxes: list) -> float:
        return float(sum(_flatten_numbers(sales_taxes or [])))

    @staticmethod
    def Total_Late_Fees(late_fees: list) -> float:
        return float(sum(_flatten_numbers(late_fees or [])))

    @staticmethod
    def Total_Fee_Charges(
        sales_taxes: list, late_fees: list, other_charges: list
    ) -> float:
        sales_total = float(sum(_flatten_numbers(sales_taxes or [])))
        late_total = float(sum(_flatten_numbers(late_fees or [])))
        other = _sum_nested_numbers(other_charges)
        return sales_total + late_total + other

    @staticmethod
    def Supply_Rate(total_supply_charges: float, total_kwh: float) -> float:
        return _safe_div(total_supply_charges, total_kwh)

    @staticmethod
    def Consumption_Rate(total_consumption_charges: float, total_kwh: float) -> float:
        return _safe_div(total_consumption_charges, total_kwh)

    @staticmethod
    def Demand_Rate(total_demand_charges: float, total_kw: float) -> float:
        return _safe_div(total_demand_charges, total_kw)

    @staticmethod
    def summary(data: dict) -> dict:
        monthly_kwh_usage = data.get("monthly_usage") or []
        total_demand_use_kw = data.get("total_demand_use_kw") or []
        supply_charges = data.get("supply_charges") or []
        delivery_charges = data.get("delivery_charges") or []
        sales_tax = data.get("sales_tax") or []
        late_fees = data.get("late_fees") or []
        other_charges = data.get("other_charges") or []

        total_kwh = ElectricityAnalysis.Total_kWh(monthly_kwh_usage)
        total_kw = ElectricityAnalysis.Total_kW(total_demand_use_kw)
        total_supply = ElectricityAnalysis.Total_Supply_Charges(supply_charges)
        total_delivery_consumption = (
            ElectricityAnalysis.Total_Delivery_Consumption_Charges(delivery_charges)
        )
        total_consumption = ElectricityAnalysis.Total_Consumption_Charges(
            total_supply,
            total_delivery_consumption,
        )
        total_taxes = ElectricityAnalysis.Total_Taxes(sales_tax)
        total_late_fees = ElectricityAnalysis.Total_Late_Fees(late_fees)
        total_fees = ElectricityAnalysis.Total_Fee_Charges(sales_tax, late_fees, other_charges)
        total_demand_charges = ElectricityAnalysis.Total_Demand_Charges(delivery_charges)
        supply_rate = ElectricityAnalysis.Supply_Rate(total_supply, total_kwh)
        consumption_rate = ElectricityAnalysis.Consumption_Rate(total_consumption, total_kwh)
        demand_rate = ElectricityAnalysis.Demand_Rate(total_demand_charges, total_kw)

        return {
            "Total_kWh": total_kwh,
            "Total_kW": total_kw,
            "Total_Supply_Charges": total_supply,
            "Total_Delivery_Consumption_Charges": total_delivery_consumption,
            "Total_Consumption_Charges": total_consumption,
            "Total_Demand_Charges": total_demand_charges,
            "Total_Taxes": total_taxes,
            "Total_Late_Fees": total_late_fees,
            "Total_Fee_Charges": total_fees,
            "Supply_Rate_per_kWh": supply_rate,
            "Consumption_Rate_per_kWh": consumption_rate,
            "Demand_Rate_per_kW": demand_rate,
        }

    @staticmethod
    def monthly_rows(bills: list[dict]) -> list[dict]:
        by_month: dict[str, dict] = {}

        for parsed_bill in bills:
            month_label, sort_key = _month_bucket(parsed_bill)
            monthly_usage = parsed_bill.get("monthly_usage")
            if monthly_usage is None:
                monthly_usage = parsed_bill.get("monthly_kwh_usage")

            total_kwh = ElectricityAnalysis.Total_kWh([monthly_usage])
            total_kw = ElectricityAnalysis.Total_kW([parsed_bill.get("total_demand_use_kw")])
            total_supply = ElectricityAnalysis.Total_Supply_Charges([parsed_bill.get("supply_charges")])
            total_delivery_consumption = ElectricityAnalysis.Total_Delivery_Consumption_Charges(
                [parsed_bill.get("delivery_charges")]
            )
            total_consumption = ElectricityAnalysis.Total_Consumption_Charges(
                total_supply,
                total_delivery_consumption,
            )
            total_demand_charges = ElectricityAnalysis.Total_Demand_Charges(
                [parsed_bill.get("delivery_charges")]
            )
            total_fees = ElectricityAnalysis.Total_Fee_Charges(
                [parsed_bill.get("sales_tax")],
                [parsed_bill.get("late_fees")],
                [parsed_bill.get("other_charges")],
            )

            row = by_month.setdefault(
                month_label,
                {
                    "month": month_label,
                    "billing_period_end_date": parsed_bill.get("billing_period_end_date"),
                    "sort_key": sort_key,
                    "kwh_usage": 0.0,
                    "kwh_cost": 0.0,
                    "kw_demand": 0.0,
                    "kw_cost": 0.0,
                    "fee_cost": 0.0,
                },
            )
            row["kwh_usage"] += total_kwh
            row["kwh_cost"] += total_consumption
            row["kw_demand"] += total_kw
            row["kw_cost"] += total_demand_charges
            row["fee_cost"] += total_fees

        rows = list(by_month.values())
        rows.sort(key=lambda row: row["sort_key"])
        for row in rows:
            row.pop("sort_key", None)
        return rows


class GasAnalysis:
    @staticmethod
    def Total_MMBtu(unit: list, monthly_usage: list) -> float:
        total = 0.0
        for i, raw_u in enumerate(unit):
            usage_val = monthly_usage[i] if i < len(monthly_usage) else 0
            ru = raw_u if isinstance(raw_u, str) else None
            total += single_usage_to_mmbtu(usage_val, ru)
        return total

    @staticmethod
    def Total_Supply_Charges(total_usage_charges: list) -> float:
        return float(sum(_flatten_numbers(total_usage_charges or [])))

    @staticmethod
    def Total_Taxes(sales_taxes: list) -> float:
        return float(sum(_flatten_numbers(sales_taxes or [])))

    @staticmethod
    def Total_Late_Fees(late_fees: list) -> float:
        return float(sum(_flatten_numbers(late_fees or [])))

    @staticmethod
    def Total_Fee_Charges(
        sales_taxes: list, late_fees: list, other_charges: list
    ) -> float:
        sales_total = float(sum(_flatten_numbers(sales_taxes or [])))
        late_total = float(sum(_flatten_numbers(late_fees or [])))
        other = _sum_nested_numbers(other_charges)
        return sales_total + late_total + other

    @staticmethod
    def Gas_Rate_Per_MMBtu(total_supply_charges: float, total_mmbtu: float) -> float:
        return _safe_div(total_supply_charges, total_mmbtu)

    @staticmethod
    def summary(data: dict) -> dict:
        unit = list(data.get("unit") or [])
        monthly_usage = [float(x or 0) for x in (data.get("monthly_usage") or [])]
        total_usage_charges = data.get("total_usage_charges") or []
        sales_tax = data.get("sales_tax") or []
        late_fees = data.get("late_fees") or []
        other_charges = data.get("other_charges") or []

        total_mmbtu = GasAnalysis.Total_MMBtu(unit, monthly_usage)
        total_supply = GasAnalysis.Total_Supply_Charges(total_usage_charges)
        total_taxes = GasAnalysis.Total_Taxes(sales_tax)
        total_late_fees = GasAnalysis.Total_Late_Fees(late_fees)
        total_fees = GasAnalysis.Total_Fee_Charges(sales_tax, late_fees, other_charges)
        gas_rate = GasAnalysis.Gas_Rate_Per_MMBtu(total_supply, total_mmbtu)

        return {
            "Total_MMBtu": total_mmbtu,
            "Total_Supply_Charges": total_supply,
            "Total_Taxes": total_taxes,
            "Total_Late_Fees": total_late_fees,
            "Total_Fee_Charges": total_fees,
            "Gas_Rate_per_MMBtu": gas_rate,
        }

    @staticmethod
    def monthly_rows(bills: list[dict]) -> list[dict]:
        by_month: dict[str, dict] = {}

        for parsed_bill in bills:
            month_label, sort_key = _month_bucket(parsed_bill)
            total_mmbtu = GasAnalysis.Total_MMBtu(
                [parsed_bill.get("unit")],
                [parsed_bill.get("monthly_usage")],
            )
            total_supply = GasAnalysis.Total_Supply_Charges([parsed_bill.get("total_usage_charges")])
            
            row = by_month.setdefault(
                month_label,
                {
                    "month": month_label,
                    "billing_period_end_date": parsed_bill.get("billing_period_end_date"),
                    "sort_key": sort_key,
                    "mmbtu_usage": 0.0,
                    "gas_cost": 0.0
                },
            )
            row["mmbtu_usage"] += total_mmbtu
            row["gas_cost"] += total_supply

        rows = list(by_month.values())
        rows.sort(key=lambda row: row["sort_key"])
        for row in rows:
            row.pop("sort_key", None)
        return rows


class WaterAnalysis:
    @staticmethod
    def Total_kGAL(unit: list, usage: list) -> float:
        total = 0.0
        for i, raw_u in enumerate(unit):
            u = (raw_u or "").lower() if isinstance(raw_u, str) else ""
            usage_val = usage[i] if i < len(usage) else 0
            try:
                val = float(usage_val or 0)
            except (TypeError, ValueError):
                val = 0.0
            if u == "gallons":
                val /= 1000.0
            total += val
        return total

    @staticmethod
    def Total_Water_Charges(costs: list) -> float:
        # split_json_fields can produce nested list/dict shapes (e.g. [[{"Water": 25}]]).
        return _sum_nested_numbers(costs)

    @staticmethod
    def Total_Taxes(sales_taxes: list) -> float:
        return float(sum(_flatten_numbers(sales_taxes or [])))

    @staticmethod
    def Total_Late_Fees(late_fees: list) -> float:
        return float(sum(_flatten_numbers(late_fees or [])))

    @staticmethod
    def Total_Fee_Charges(
        sales_taxes: list, late_fees: list, other_charges: list
    ) -> float:
        sales_total = float(sum(_flatten_numbers(sales_taxes or [])))
        late_total = float(sum(_flatten_numbers(late_fees or [])))
        other = _sum_nested_numbers(other_charges)
        return sales_total + late_total + other

    @staticmethod
    def Water_Rate_Per_kGAL(total_water_charges: float, total_kgal: float) -> float:
        return _safe_div(total_water_charges, total_kgal)

    @staticmethod
    def summary(data: dict) -> dict:
        unit = list(data.get("unit") or [])
        # Prompts use total_consumption; older data may use usage
        usage_raw = data.get("total_consumption")
        if usage_raw is None:
            usage_raw = data.get("usage")
        usage = [float(x or 0) for x in (usage_raw or [])]
        costs = data.get("costs") or []
        sales_taxes = data.get("sales_tax") or []
        late_fees = data.get("late_fees") or []
        other_charges = data.get("other_charges") or []

        total_kgal = WaterAnalysis.Total_kGAL(unit, usage)
        total_water_charges = WaterAnalysis.Total_Water_Charges(costs)
        total_taxes = WaterAnalysis.Total_Taxes(sales_taxes)
        total_late_fees = WaterAnalysis.Total_Late_Fees(late_fees)
        total_fees = WaterAnalysis.Total_Fee_Charges(sales_taxes, late_fees, other_charges)
        water_rate = WaterAnalysis.Water_Rate_Per_kGAL(total_water_charges, total_kgal)

        return {
            "Total_kGAL": total_kgal,
            "Total_Water_Charges": total_water_charges,
            "Total_Taxes": total_taxes,
            "Total_Late_Fees": total_late_fees,
            "Total_Fee_Charges": total_fees,
            "Water_Rate_per_kGAL": water_rate,
        }

    @staticmethod
    def monthly_rows(bills: list[dict]) -> list[dict]:
        by_month: dict[str, dict] = {}

        for parsed_bill in bills:
            month_label, sort_key = _month_bucket(parsed_bill)
            usage_value = parsed_bill.get("total_consumption")
            if usage_value is None:
                usage_value = parsed_bill.get("usage")

            total_kgal = WaterAnalysis.Total_kGAL(
                [parsed_bill.get("unit")],
                [usage_value],
            )
            total_water_charges = WaterAnalysis.Total_Water_Charges([parsed_bill.get("costs")])

            row = by_month.setdefault(
                month_label,
                {
                    "month": month_label,
                    "billing_period_end_date": parsed_bill.get("billing_period_end_date"),
                    "sort_key": sort_key,
                    "kgal_usage": 0.0,
                    "water_cost": 0.0
                },
            )
            row["kgal_usage"] += total_kgal
            row["water_cost"] += total_water_charges

        rows = list(by_month.values())
        rows.sort(key=lambda row: row["sort_key"])
        for row in rows:
            row.pop("sort_key", None)
        return rows
