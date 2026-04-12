"""Canonical key order for parsed_bill JSON (billing period dates first)."""

from __future__ import annotations

from typing import Any, Optional

_BILLING_PERIOD_FIRST: tuple[str, ...] = (
    "billing_period_start_date",
    "billing_period_end_date",
)


def normalize_parsed_bill_key_order(
    parsed_bill: Optional[dict[str, Any]],
) -> Optional[dict[str, Any]]:
    """
    Put billing period dates first; keep remaining keys sorted for stable storage and diffs.

    Alphabetical sort alone puts end_date before start_date; this fixes that.
    """
    if parsed_bill is None:
        return None
    priority_seen: set[str] = set()
    ordered: dict[str, Any] = {}
    for key in _BILLING_PERIOD_FIRST:
        if key in parsed_bill:
            ordered[key] = parsed_bill[key]
            priority_seen.add(key)
    for key in sorted(k for k in parsed_bill if k not in priority_seen):
        ordered[key] = parsed_bill[key]
    return ordered
