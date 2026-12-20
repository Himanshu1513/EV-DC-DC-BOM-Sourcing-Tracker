"""Procurement plan (order-by dates) and material shortage alerts."""
from __future__ import annotations

from datetime import timedelta

import pandas as pd

from .config import Settings


def procurement_plan(parts: pd.DataFrame, settings: Settings) -> pd.DataFrame:
    today = settings.as_of()
    dock_date = settings.need_date - timedelta(days=settings.receiving_buffer_days)
    plan = parts.copy()

    def order_by(row):
        if row["net_req"] == 0 or pd.isna(row["effective_lead_days"]):
            return None
        return dock_date - timedelta(days=int(row["effective_lead_days"]))

    plan["order_by_date"] = plan.apply(order_by, axis=1)
    plan["expected_receipt"] = [today + timedelta(days=int(d)) if n > 0 and pd.notna(d) else None
                                for n, d in zip(plan["net_req"], plan["effective_lead_days"])]

    def status(row):
        if row["net_req"] == 0:
            return "Covered (stock / open PO)"
        if row["approved_sources"] == 0:
            return "SHORTAGE: no approved source"
        if row["order_by_date"] is not None and row["order_by_date"] < today:
            return "SHORTAGE: will arrive late"
        if row["order_by_date"] is not None and (row["order_by_date"] - today).days <= 7:
            return "Order this week"
        return "Plan order"

    plan["procurement_status"] = plan.apply(status, axis=1)
    plan["days_late"] = [max(0, (r - dock_date).days) if r is not None else 0 for r in plan["expected_receipt"]]
    return plan


def shortage_alerts(plan: pd.DataFrame) -> pd.DataFrame:
    cols = ["mpn", "description", "assembly", "gross_req", "on_hand", "open_po_in_time", "open_po_late",
            "net_req", "supplier", "effective_lead_days", "order_by_date", "expected_receipt",
            "days_late", "procurement_status", "risk_flags"]
    alerts = plan[plan["procurement_status"].str.startswith("SHORTAGE")]
    return alerts[cols].sort_values("days_late", ascending=False).reset_index(drop=True)
