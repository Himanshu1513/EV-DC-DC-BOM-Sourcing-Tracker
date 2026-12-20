"""Requirements, supplier evaluation and supplier selection."""
from __future__ import annotations

import math
from datetime import timedelta

import pandas as pd

from .config import Settings
from .pricing import landed_unit_cost, order_quantity, unit_price_for


def build_requirements(parts: pd.DataFrame, inventory: pd.DataFrame, open_pos: pd.DataFrame,
                       settings: Settings) -> pd.DataFrame:
    """Gross requirement for the build, netted against stock and open POs due in time."""
    req = parts.copy()
    req["attrition_pct"] = req["category"].map(settings.attrition)
    req["gross_req"] = [math.ceil(round(q * settings.build_qty * (1 + a), 6))
                        for q, a in zip(req["qty_per_unit"], req["attrition_pct"])]
    on_hand = inventory.groupby("mpn")["on_hand"].sum()
    cutoff = settings.need_date - timedelta(days=settings.receiving_buffer_days)
    due = open_pos[open_pos["expected_date"] <= cutoff].groupby("mpn")["qty"].sum()
    late = open_pos[open_pos["expected_date"] > cutoff].groupby("mpn")["qty"].sum()
    req["on_hand"] = req["mpn"].map(on_hand).fillna(0).astype(int)
    req["open_po_in_time"] = req["mpn"].map(due).fillna(0).astype(int)
    req["open_po_late"] = req["mpn"].map(late).fillna(0).astype(int)
    req["net_req"] = (req["gross_req"] - req["on_hand"] - req["open_po_in_time"]).clip(lower=0).astype(int)
    return req


def evaluate_quotes(req: pd.DataFrame, quotes: pd.DataFrame, avl: pd.DataFrame,
                    settings: Settings) -> pd.DataFrame:
    """One row per (part, supplier): order qty, tier price, landed cost, stock and lead time."""
    approved = {(r.mpn, r.supplier): bool(r.approved) for r in avl.itertuples()}
    need = dict(zip(req["mpn"], req["net_req"]))
    gross = dict(zip(req["mpn"], req["gross_req"]))
    rows = []
    for (mpn, supplier), g in quotes.groupby(["mpn", "supplier"], sort=False):
        if mpn not in need:
            continue  # quote for a part not on this BOM revision
        first = g.iloc[0]
        qty_basis = need[mpn] if need[mpn] > 0 else gross[mpn]
        oq = order_quantity(qty_basis, first["moq"], first["order_multiple"])
        breaks = list(zip(g["break_qty"], g["unit_price_inr"]))
        unit = unit_price_for(oq, breaks)
        landed = landed_unit_cost(unit, settings.freight(supplier), settings.duty(supplier))
        in_stock = first["stock"] >= oq
        lead_days = int(first["transit_days"]) if in_stock else int(first["lead_time_weeks"] * 7 + first["transit_days"])
        rows.append({
            "mpn": mpn, "supplier": supplier, "supplier_sku": first["supplier_sku"],
            "approved": approved.get((mpn, supplier), False), "stock": int(first["stock"]),
            "moq": int(first["moq"]), "order_multiple": int(first["order_multiple"]),
            "order_qty": oq, "unit_price_inr": round(unit, 4), "freight_pct": settings.freight(supplier),
            "duty_pct": settings.duty(supplier), "landed_unit_inr": round(landed, 4),
            "landed_total_inr": round(landed * oq, 2), "in_stock": bool(in_stock),
            "factory_lead_weeks": int(first["lead_time_weeks"]), "effective_lead_days": lead_days,
        })
    return pd.DataFrame(rows)


def select_suppliers(req: pd.DataFrame, evals: pd.DataFrame) -> pd.DataFrame:
    """Pick one source per part.

    1. Approved (AVL) suppliers with enough stock: lowest total landed cost.
    2. Otherwise approved suppliers on backorder: shortest lead time, then cost.
    3. Otherwise no approved source (flagged for the buyer).
    """
    out = []
    for _, part in req.iterrows():
        cands = evals[evals["mpn"] == part["mpn"]]
        ok = cands[cands["approved"]]
        stocked = ok[ok["in_stock"]].sort_values(["landed_total_inr", "effective_lead_days"])
        rec = {"mpn": part["mpn"], "approved_sources": int(len(ok)),
               "quoted_sources": int(len(cands))}
        if not stocked.empty:
            best, basis = stocked.iloc[0], "Lowest landed cost, in stock"
            runner = stocked.iloc[1] if len(stocked) > 1 else None
        elif not ok.empty:
            best = ok.sort_values(["effective_lead_days", "landed_total_inr"]).iloc[0]
            basis, runner = "Backorder: shortest lead time", None
        else:
            best, basis, runner = None, "No approved source", None
        if best is not None:
            rec.update({k: best[k] for k in ["supplier", "supplier_sku", "order_qty", "unit_price_inr",
                                             "landed_unit_inr", "landed_total_inr", "in_stock",
                                             "effective_lead_days", "factory_lead_weeks", "stock"]})
            rec["savings_vs_next_inr"] = round(runner["landed_total_inr"] - best["landed_total_inr"], 2) if runner is not None else 0.0
        else:
            rec.update({"supplier": "", "supplier_sku": "", "order_qty": 0, "unit_price_inr": float("nan"),
                        "landed_unit_inr": float("nan"), "landed_total_inr": float("nan"), "in_stock": False,
                        "effective_lead_days": None, "factory_lead_weeks": None, "stock": 0,
                        "savings_vs_next_inr": 0.0})
        rec["selection_basis"] = basis
        cheapest_any = cands.sort_values("landed_unit_inr").iloc[0] if not cands.empty else None
        rec["cheaper_non_avl"] = bool(cheapest_any is not None and not cheapest_any["approved"]
                                      and best is not None and cheapest_any["landed_unit_inr"] < best["landed_unit_inr"])
        rec["market_stock_approved"] = int(ok["stock"].sum())
        out.append(rec)
    sel = req.merge(pd.DataFrame(out), on="mpn", how="left")
    if (sel["net_req"] == 0).any():
        sel.loc[sel["net_req"] == 0, "order_qty"] = 0
        sel.loc[sel["net_req"] == 0, "landed_total_inr"] = 0.0
    sel["unit_cost_contribution_inr"] = (sel["landed_unit_inr"] * sel["qty_per_unit"]).round(2)
    return sel


def price_comparison_matrix(evals: pd.DataFrame, value: str = "landed_unit_inr") -> pd.DataFrame:
    """Wide table: one row per part, one column per supplier (for the dashboard and Excel)."""
    if evals.empty:
        return pd.DataFrame()
    return evals.pivot_table(index="mpn", columns="supplier", values=value, aggfunc="first").round(2)
