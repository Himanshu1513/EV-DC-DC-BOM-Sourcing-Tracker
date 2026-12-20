from datetime import date

import pandas as pd
import pytest

from ev_bom.config import Settings
from ev_bom.risk import assess
from ev_bom.sourcing import build_requirements, evaluate_quotes, select_suppliers

Q = ["mpn", "supplier", "supplier_sku", "stock", "moq", "order_multiple", "lead_time_weeks", "transit_days",
     "break_qty", "unit_price_inr"]


def setup(quotes, avl, req_qty=10, category="MOSFET"):
    s = Settings(build_qty=1, need_date=date(2027, 3, 1), today=date(2027, 1, 1), freight_pct={}, duty_pct={})
    parts = pd.DataFrame({"mpn": ["M1"], "qty_per_unit": [req_qty], "category": [category], "lifecycle": ["Active"],
                          "description": ["mosfet"], "assembly": ["A1"]})
    inv = pd.DataFrame({"mpn": [], "on_hand": []})
    pos = pd.DataFrame({"po_number": [], "mpn": [], "supplier": [], "qty": [], "expected_date": []})
    req = build_requirements(parts, inv, pos, s)
    ev = evaluate_quotes(req, pd.DataFrame(quotes, columns=Q),
                         pd.DataFrame(avl, columns=["mpn", "supplier", "approved"]), s)
    return s, req, ev, select_suppliers(req, ev)


def test_cheapest_supplier_without_stock_is_skipped():
    s, req, ev, sel = setup([["M1", "Cheap", "c", 5, 1, 1, 10, 5, 1, 90.0],
                             ["M1", "Stocked", "s", 500, 1, 1, 10, 5, 1, 100.0]],
                            [["M1", "Cheap", True], ["M1", "Stocked", True]])
    assert sel.loc[0, "supplier"] == "Stocked"
    assert sel.loc[0, "selection_basis"] == "Lowest landed cost, in stock"


def test_non_avl_supplier_is_never_selected():
    s, req, ev, sel = setup([["M1", "Grey", "g", 500, 1, 1, 10, 5, 1, 50.0],
                             ["M1", "Auth", "a", 500, 1, 1, 10, 5, 1, 100.0]],
                            [["M1", "Grey", False], ["M1", "Auth", True]])
    assert sel.loc[0, "supplier"] == "Auth"
    assert bool(sel.loc[0, "cheaper_non_avl"])


def test_moq_changes_the_winner():
    # B is cheaper per unit but its MOQ of 100 makes the total higher for 10 pcs
    s, req, ev, sel = setup([["M1", "A", "a", 500, 1, 1, 10, 5, 1, 10.0],
                             ["M1", "B", "b", 500, 100, 1, 10, 5, 100, 5.0]],
                            [["M1", "A", True], ["M1", "B", True]])
    assert sel.loc[0, "supplier"] == "A"


def test_backorder_uses_shortest_lead_time():
    s, req, ev, sel = setup([["M1", "Slow", "x", 0, 1, 1, 20, 5, 1, 10.0],
                             ["M1", "Fast", "y", 0, 1, 1, 8, 5, 1, 12.0]],
                            [["M1", "Slow", True], ["M1", "Fast", True]])
    assert sel.loc[0, "supplier"] == "Fast"
    assert sel.loc[0, "effective_lead_days"] == 8 * 7 + 5


def test_attrition_added_for_passives():
    s, req, *_ = setup([["M1", "A", "a", 9999, 1, 1, 1, 1, 1, 1.0]], [["M1", "A", True]], req_qty=100, category="Resistor")
    assert req.loc[0, "gross_req"] == 110


def test_single_source_without_alternate_is_flagged():
    s, req, ev, sel = setup([["M1", "Only", "o", 0, 1, 1, 16, 5, 1, 10.0]], [["M1", "Only", True]])
    out = assess(sel, pd.DataFrame(columns=["mpn", "alternate_mpn", "alternate_manufacturer", "status", "note"]), s)
    flags = out.loc[0, "risk_flags"]
    for f in ("SINGLE_SOURCE", "NO_ALTERNATE", "LONG_LEAD", "NO_STOCK"):
        assert f in flags
    assert out.loc[0, "risk_level"] == "High"
