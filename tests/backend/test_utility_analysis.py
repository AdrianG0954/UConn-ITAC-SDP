"""Unit tests for backend/utility_analysis.py (no database)."""
import pytest

from backend.services.analysis_service import AnalysisService
from backend.models.bill_keywords import UtilityType
from backend.utility_analysis import (
    ElectricityAnalysis,
    GasAnalysis,
    WaterAnalysis,
    split_json_fields,
)


def test_split_json_fields_aligns_keys_and_defaults():
    rows = [
        {"a": 1, "b": 2},
        {"a": 3, "c": 4},
    ]
    out = split_json_fields(rows)
    assert out["a"] == [1, 3]
    assert out["b"] == [2, 0]
    assert out["c"] == [0, 4]


def test_split_json_fields_none_becomes_zero():
    out = split_json_fields([{"x": None}, {"x": 5}])
    assert out["x"] == [0, 5]


def test_electricity_summary_flattens_nested_monthly_kwh():
    bills = [
        {
            "monthly_usage": [{"total": 100}, {"total": 50}],
            "total_demand_use_kw": [40.0],
            "supply_charges": {"s": 10.0},
            "delivery_charges": [{"kwh": {"u": 5.0}, "kw": {"d": 2.0}}],
            "sales_tax": [1.0],
            "late_fees": [0.0],
            "other_charges": [],
        },
        {
            "monthly_usage": [{"total": 200}],
            "total_demand_use_kw": [10.0],
            "supply_charges": {"t": 20.0},
            "delivery_charges": [{"kwh": {"v": 8.0}, "kw": {}}],
            "sales_tax": [2.0],
            "late_fees": [0.0],
            "other_charges": [],
        },
    ]
    agg = split_json_fields(bills)
    summary = ElectricityAnalysis.summary(agg)
    assert summary["Total_kWh"] == pytest.approx(350.0)
    assert summary["Total_kW"] == pytest.approx(50.0)
    assert summary["Total_Supply_Charges"] == pytest.approx(30.0)
    assert summary["Total_Delivery_Consumption_Charges"] == pytest.approx(13.0)
    assert summary["Total_Consumption_Charges"] == pytest.approx(43.0)
    assert summary["Total_Demand_Charges"] == pytest.approx(2.0)
    assert summary["Supply_Rate_per_kWh"] == pytest.approx(30.0 / 350.0)
    assert summary["Consumption_Rate_per_kWh"] == pytest.approx(43.0 / 350.0)


def test_electricity_rates_safe_when_zero_usage():
    agg = split_json_fields(
        [
            {
                "monthly_usage": [],
                "total_demand_use_kw": [],
                "supply_charges": {},
                "delivery_charges": [],
                "sales_tax": [],
                "late_fees": [],
                "other_charges": [],
            }
        ]
    )
    summary = ElectricityAnalysis.summary(agg)
    assert summary["Total_kWh"] == 0.0
    assert summary["Supply_Rate_per_kWh"] == 0.0
    assert summary["Demand_Rate_per_kW"] == 0.0


def test_electricity_monthly_rows_group_by_month():
    rows = ElectricityAnalysis.monthly_rows(
        [
            {
                "billing_period_end_date": "10/02/2024",
                "monthly_usage": {"total": 100},
                "total_demand_use_kw": 10,
                "supply_charges": {"kwh": {"s": 20}},
                "delivery_charges": {"kwh": {"d": 5}, "kw": {"dmd": 2}},
                "sales_tax": 1,
                "late_fees": 0,
                "other_charges": {"misc": 3},
            },
            {
                "billing_period_end_date": "10/15/2024",
                "monthly_usage": {"total": 50},
                "total_demand_use_kw": 4,
                "supply_charges": {"kwh": {"s": 10}},
                "delivery_charges": {"kwh": {"d": 1}, "kw": {"dmd": 3}},
                "sales_tax": 0,
                "late_fees": 0,
                "other_charges": {},
            },
        ]
    )
    assert len(rows) == 1
    assert rows[0]["month"] == "Oct-2024"
    assert rows[0]["kwh_usage"] == pytest.approx(150.0)
    assert rows[0]["kwh_cost"] == pytest.approx(36.0)
    assert rows[0]["kw_demand"] == pytest.approx(14.0)
    assert rows[0]["kw_cost"] == pytest.approx(5.0)
    assert rows[0]["fee_cost"] == pytest.approx(4.0)


def test_gas_ccf_to_mmbtu_and_rate():
    agg = split_json_fields(
        [
            {
                "unit": "ccf",
                "monthly_usage": 100.0,
                "total_usage_charges": 50.0,
                "sales_tax": [],
                "late_fees": [],
                "other_charges": [],
            }
        ]
    )
    summary = GasAnalysis.summary(agg)
    expected_mmbtu = 100.0 * 0.1038
    assert summary["Total_MMBtu"] == pytest.approx(expected_mmbtu)
    assert summary["Gas_Rate_per_MMBtu"] == pytest.approx(50.0 / expected_mmbtu)


def test_propane_gallons_to_mmbtu():
    agg = split_json_fields(
        [
            {
                "unit": "propane gallons",
                "monthly_usage": 100.0,
                "total_usage_charges": 200.0,
                "sales_tax": [],
                "late_fees": [],
                "other_charges": [],
            }
        ]
    )
    summary = GasAnalysis.summary(agg)
    expected = 100.0 * (91_500 / 1_000_000)
    assert summary["Total_MMBtu"] == pytest.approx(expected)


def test_gas_monthly_rows_convert_ccf_to_mmbtu():
    rows = GasAnalysis.monthly_rows(
        [
            {
                "billing_period_end_date": "01/31/2024",
                "unit": "ccf",
                "monthly_usage": 100.0,
                "total_usage_charges": 50.0,
                "sales_tax": 1.0,
                "late_fees": 0.0,
                "other_charges": {"misc": 2.0},
            }
        ]
    )
    assert len(rows) == 1
    assert rows[0]["month"] == "Jan-2024"
    assert rows[0]["mmbtu_usage"] == pytest.approx(100.0 * 0.1038)
    assert rows[0]["gas_cost"] == pytest.approx(50.0)


def test_water_total_consumption_gallons_to_kgal():
    agg = split_json_fields(
        [
            {
                "unit": "gallons",
                "total_consumption": 5000.0,
                "costs": [{"Water": 25.0}],
                "sales_tax": [],
                "late_fees": [],
                "other_charges": [],
            }
        ]
    )
    summary = WaterAnalysis.summary(agg)
    assert summary["Total_kGAL"] == pytest.approx(5.0)
    assert summary["Water_Rate_per_kGAL"] == pytest.approx(5.0)


def test_water_falls_back_to_usage_key():
    agg = split_json_fields(
        [
            {
                "unit": "kgal",
                "usage": 2.0,
                "costs": [{}],
                "sales_tax": [],
                "late_fees": [],
                "other_charges": [],
            }
        ]
    )
    summary = WaterAnalysis.summary(agg)
    assert summary["Total_kGAL"] == pytest.approx(2.0)


def test_water_monthly_rows_support_fee_only_bills():
    rows = WaterAnalysis.monthly_rows(
        [
            {
                "billing_period_end_date": "03/28/2024",
                "unit": "gallons",
                "usage": None,
                "costs": {"supply": None, "sewer": None},
                "sales_tax": None,
                "late_fees": None,
                "other_charges": {"Fire Protection": 808.19, "WICA": 59.65},
            }
        ]
    )
    assert len(rows) == 1
    assert rows[0]["month"] == "Mar-2024"
    assert rows[0]["kgal_usage"] == pytest.approx(0.0)
    assert rows[0]["water_cost"] == pytest.approx(0.0)


def test_analysis_service_group_by_utility():
    from unittest.mock import MagicMock

    b1 = MagicMock()
    b1.bill_type_enum = UtilityType.ELECTRICITY
    b1.parsed_bill = {"x": 1}
    b2 = MagicMock()
    b2.bill_type_enum = UtilityType.ELECTRICITY
    b2.parsed_bill = {"x": 2}
    b3 = MagicMock()
    b3.bill_type_enum = UtilityType.WATER
    b3.parsed_bill = {"y": 3}

    grouped = AnalysisService._group_by_utility([b1, b2, b3])
    assert len(grouped[UtilityType.ELECTRICITY]) == 2
    assert len(grouped[UtilityType.WATER]) == 1
