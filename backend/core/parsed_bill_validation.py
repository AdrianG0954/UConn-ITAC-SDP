from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional

from backend.models.bill_keywords import UtilityType


@dataclass(frozen=True)
class _Thresholds:
    ok: float = 0.01
    warn: float = 0.05


DEFAULT_THRESHOLDS = _Thresholds()


def _as_number(value: Any) -> Optional[float]:
    if value is None:
        return None
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    return None


def _sum_numeric_leaves(value: Any) -> Optional[float]:
    """
    Sum numeric leaves inside nested dicts/lists.
    Returns None if no numeric values are found.
    """
    total = 0.0
    found = False
    if isinstance(value, dict):
        for v in value.values():
            child = _sum_numeric_leaves(v)
            if child is not None:
                total += child
                found = True
        return total if found else None
    if isinstance(value, list):
        for v in value:
            child = _sum_numeric_leaves(v)
            if child is not None:
                total += child
                found = True
        return total if found else None
    n = _as_number(value)
    if n is None:
        return None
    return n


def _build_section(expected: Any, actual: Any, thresholds: _Thresholds) -> dict[str, Any]:
    exp = _as_number(expected)
    act = _as_number(actual)

    if exp is None or act is None:
        # If either side is missing, we still return any present values for UI visibility.
        return {
            "status": "missing",
            "expected": exp,
            "actual": act,
            "confidence": None,
        }

    # Compare at cent precision first so float accumulation noise does not flag
    # matching currency totals (e.g. gas bill sum vs total_current_charges).
    if round(exp * 100) == round(act * 100):
        return {
            "status": "ok",
            "expected": exp,
            "actual": act,
            "confidence": 1.0,
        }

    delta = act - exp
    denom = max(abs(exp), 1.0)
    delta_percent = abs(delta) / denom

    if delta_percent <= thresholds.ok:
        status = "ok"
    elif delta_percent <= thresholds.warn:
        status = "warn"
    else:
        status = "fail"

    # Map delta_percent to a 0–1 confidence where 0 at warn threshold*2 (simple, monotonic).
    # This keeps the UI stable without overfitting exact math.
    scale = max(thresholds.warn, 1e-9)
    confidence = max(0.0, min(1.0, 1.0 - (delta_percent / (2.0 * scale))))

    return {
        "status": status,
        "expected": exp,
        "actual": act,
        "confidence": confidence,
    }


def _overall_confidence(sections: dict[str, dict[str, Any]]) -> Optional[float]:
    values = [
        s.get("confidence")
        for s in sections.values()
        if isinstance(s, dict) and isinstance(s.get("confidence"), (int, float))
    ]
    if not values:
        return None
    # Conservative aggregation: lowest section wins.
    return float(min(values))


def _electricity_sections(parsed_bill: dict[str, Any], thresholds: _Thresholds) -> dict[str, dict[str, Any]]:
    supply_actual = _sum_numeric_leaves(parsed_bill.get("supply_charges"))
    delivery_actual = _sum_numeric_leaves(parsed_bill.get("delivery_charges"))
    other_lines = _sum_numeric_leaves(parsed_bill.get("other_charges"))
    sales_tax = _as_number(parsed_bill.get("sales_tax"))
    late_fees = _as_number(parsed_bill.get("late_fees"))
    fixed_fees = _as_number(parsed_bill.get("fixed_fees"))

    # "Other" section: line items in other_charges plus sales tax and late fees, so we can
    # compare to sub_total_other_charges when the bill groups those there.
    other_actual = (other_lines or 0.0) + (sales_tax or 0.0) + (late_fees or 0.0)
    if not (
        other_lines is not None
        or sales_tax is not None
        or late_fees is not None
    ):
        other_actual = None  # nothing to compare for "other"

    # If a subtotal is explicitly null, treat it as 0.0 so the UI shows $0.00 instead of "—"
    # and the section gets a real mismatch status/confidence.
    supply_expected = parsed_bill.get("sub_total_supply_charges")
    if supply_expected is None:
        supply_expected = 0.0
    delivery_expected = parsed_bill.get("sub_total_delivery_charges")
    if delivery_expected is None:
        delivery_expected = 0.0
    other_expected = parsed_bill.get("sub_total_other_charges")
    if other_expected is None:
        other_expected = 0.0

    supply = _build_section(supply_expected, supply_actual, thresholds)
    delivery = _build_section(delivery_expected, delivery_actual, thresholds)
    other = _build_section(other_expected, other_actual, thresholds)

    # Grand total: supply + delivery + other bucket (tax/late inside other_actual). Subtotals are
    # expected to align with schema (fixed fees handled in prompts / subtotals, not added here).
    total_actual = sum(
        v
        for v in (supply_actual, delivery_actual, other_actual, fixed_fees)
        if v is not None
    )
    total = _build_section(parsed_bill.get("total_current_charges"), total_actual, thresholds)

    return {"supply": supply, "delivery": delivery, "other": other, "total": total}


def _gas_sections(parsed_bill: dict[str, Any], thresholds: _Thresholds) -> dict[str, dict[str, Any]]:
    usage = _as_number(parsed_bill.get("total_usage_charges"))
    other = _sum_numeric_leaves(parsed_bill.get("other_charges"))
    scalars = [
        _as_number(parsed_bill.get("sales_tax")),
        _as_number(parsed_bill.get("late_fees")),
    ]
    total_actual = sum(v for v in [usage, other, *scalars] if v is not None)
    total = _build_section(parsed_bill.get("total_current_charges"), total_actual, thresholds)
    return {"total": total}


def _water_sections(parsed_bill: dict[str, Any], thresholds: _Thresholds) -> dict[str, dict[str, Any]]:
    costs = parsed_bill.get("costs") or {}
    costs_actual = _sum_numeric_leaves(costs)
    other = _sum_numeric_leaves(parsed_bill.get("other_charges"))
    scalars = [
        _as_number(parsed_bill.get("sales_tax")),
        _as_number(parsed_bill.get("late_fees")),
    ]
    total_actual = sum(v for v in [costs_actual, other, *scalars] if v is not None)
    total = _build_section(parsed_bill.get("total_current_charges"), total_actual, thresholds)
    return {"total": total}


def compute_parsed_bill_validation(
    parsed_bill: dict[str, Any],
    utility_type: Optional[UtilityType],
    thresholds: _Thresholds = DEFAULT_THRESHOLDS,
) -> dict[str, Any]:
    """
    Compute a derived validation/confidence payload for a parsed bill.

    Returns a plain dict matching `ParsedBillValidation` in backend/endpoints/schemas.py.
    """
    kind = (utility_type.value if isinstance(utility_type, UtilityType) else "unknown") or "unknown"

    if kind == UtilityType.ELECTRICITY.value:
        sections = _electricity_sections(parsed_bill, thresholds)
    elif kind == UtilityType.GAS.value:
        sections = _gas_sections(parsed_bill, thresholds)
    elif kind == UtilityType.WATER.value:
        sections = _water_sections(parsed_bill, thresholds)
    elif kind == UtilityType.FUEL.value:
        sections = _gas_sections(parsed_bill, thresholds)
    else:
        sections = {}

    return {
        "kind": kind if kind in ("electricity", "gas", "water", "fuel") else "unknown",
        "overall_confidence": _overall_confidence(sections),
        "sections": sections,
    }

