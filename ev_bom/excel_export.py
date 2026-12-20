"""Write the sourcing workbook with openpyxl (live formulas where they help the buyer)."""
from __future__ import annotations

from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.formatting.rule import CellIsRule, FormulaRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

HEADER = PatternFill("solid", fgColor="1F4E78")
RED, AMBER, GREEN = (PatternFill("solid", fgColor=c) for c in ("F8CBAD", "FFE699", "C6E0B4"))
SIMULATED_NOTE = "SIMULATED SAMPLE DATA: prices, stock and lead times are illustrative, not real quotations."


def _sheet(wb, title: str, df: pd.DataFrame, widths: dict | None = None, start_row: int = 1):
    ws = wb.create_sheet(title)
    for j, col in enumerate(df.columns, 1):
        c = ws.cell(row=start_row, column=j, value=col)
        c.font, c.fill, c.alignment = Font(bold=True, color="FFFFFF"), HEADER, Alignment(wrap_text=True, vertical="top")
    for i, row in enumerate(df.itertuples(index=False), start_row + 1):
        for j, v in enumerate(row, 1):
            if isinstance(v, float) and pd.isna(v):
                v = None
            ws.cell(row=i, column=j, value=v)
    ws.freeze_panes = ws.cell(row=start_row + 1, column=1)
    if len(df):
        ws.auto_filter.ref = f"A{start_row}:{get_column_letter(len(df.columns))}{start_row + len(df)}"
    for j, col in enumerate(df.columns, 1):
        width = (widths or {}).get(col) or min(max(len(str(col)), *(len(str(x)) for x in df[col].head(200))) + 2, 45) if len(df) else len(col) + 2
        ws.column_dimensions[get_column_letter(j)].width = width
    return ws


def _col(df: pd.DataFrame, name: str) -> str:
    return get_column_letter(list(df.columns).index(name) + 1)


def export(result, path: str | Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    s, p = result.settings, result.parts
    wb = Workbook()
    wb.remove(wb.active)

    # Costed BOM with live formulas: per-unit cost = qty x landed unit; buy value = order qty x landed unit
    costed = p[["item_id", "mpn", "manufacturer", "description", "category", "spec", "assembly", "qty_per_unit",
                "supplier", "landed_unit_inr", "order_qty"]].copy()
    costed["unit_cost_inr"] = None
    costed["buy_value_inr"] = None
    ws = _sheet(wb, "Costed_BOM", costed)
    q, lu, oq = _col(costed, "qty_per_unit"), _col(costed, "landed_unit_inr"), _col(costed, "order_qty")
    uc, bv = _col(costed, "unit_cost_inr"), _col(costed, "buy_value_inr")
    n = len(costed) + 1
    for r in range(2, n + 1):
        ws[f"{uc}{r}"] = f"=IFERROR({q}{r}*{lu}{r},0)"
        ws[f"{bv}{r}"] = f"=IFERROR({oq}{r}*{lu}{r},0)"
        ws[f"{uc}{r}"].number_format = ws[f"{bv}{r}"].number_format = '#,##0.00'
    ws[f"A{n + 2}"], ws[f"{uc}{n + 2}"], ws[f"{bv}{n + 2}"] = "TOTAL", f"=SUM({uc}2:{uc}{n})", f"=SUM({bv}2:{bv}{n})"
    for c in (f"A{n + 2}", f"{uc}{n + 2}", f"{bv}{n + 2}"):
        ws[c].font = Font(bold=True)
    total_unit_cell = f"Costed_BOM!{uc}{n + 2}"
    total_buy_cell = f"Costed_BOM!{bv}{n + 2}"

    # Summary first in tab order
    sm = wb.create_sheet("Summary", 0)
    sm["A1"] = "EV DC-DC Converter: BOM and Sourcing Summary"
    sm["A1"].font = Font(bold=True, size=14)
    sm["A2"] = SIMULATED_NOTE
    sm["A2"].font = Font(italic=True, color="C00000")
    rows = [("BOM file", result.summary["bom_file"]), ("Build", s.build_name), ("Build quantity", s.build_qty),
            ("Need date", s.need_date.isoformat()), ("As of", s.as_of().isoformat()),
            ("Material cost per converter (INR)", f"={total_unit_cell}"),
            ("Target cost per converter (INR)", s.target_unit_cost_inr),
            ("Gap to target (INR)", "=B9-B10"),
            ("Purchase value for this build (INR)", f"={total_buy_cell}"),
            ("Line items", result.summary["line_items"]), ("Parts to buy", result.summary["parts_to_buy"]),
            ("High-risk parts", result.summary["high_risk_parts"]),
            ("Single-source parts", result.summary["single_source_parts"]),
            ("Long-lead parts", result.summary["long_lead_parts"]),
            ("Shortage alerts", result.summary["shortages"]), ("BOM issues", result.summary["bom_issues"])]
    for i, (k, v) in enumerate(rows, 4):
        sm[f"A{i}"], sm[f"B{i}"] = k, v
        sm[f"A{i}"].font = Font(bold=True)
    for c in ("B9", "B10", "B11", "B12"):
        sm[c].number_format = '#,##0.00'
    sm.conditional_formatting.add("B11", CellIsRule(operator="greaterThan", formula=["0"], fill=RED))
    sm.conditional_formatting.add("B11", CellIsRule(operator="lessThanOrEqual", formula=["0"], fill=GREEN))
    # cost by category with SUMIF formulas
    sm["D4"], sm["E4"] = "Category", "Cost per converter (INR)"
    sm["D4"].font = sm["E4"].font = Font(bold=True)
    cat_col = _col(costed, "category")
    for i, cat in enumerate(sorted(costed["category"].unique()), 5):
        sm[f"D{i}"] = cat
        sm[f"E{i}"] = f"=SUMIF(Costed_BOM!{cat_col}2:{cat_col}{n},D{i},Costed_BOM!{uc}2:{uc}{n})"
        sm[f"E{i}"].number_format = '#,##0.00'
    sm.column_dimensions["A"].width, sm.column_dimensions["B"].width = 36, 22
    sm.column_dimensions["D"].width, sm.column_dimensions["E"].width = 18, 24

    bom_view = result.bom.copy()
    bom_view["description"] = ["    " * int(l) + d for l, d in zip(bom_view["level"], bom_view["description"])]
    _sheet(wb, "Multi_Level_BOM", bom_view)

    comp = result.evaluations[["mpn", "supplier", "approved", "stock", "moq", "order_multiple", "order_qty",
                               "unit_price_inr", "freight_pct", "duty_pct", "landed_unit_inr", "landed_total_inr",
                               "in_stock", "factory_lead_weeks", "effective_lead_days"]]
    ws = _sheet(wb, "Supplier_Comparison", comp)
    ws.conditional_formatting.add(f"M2:M{len(comp) + 1}", CellIsRule(operator="equal", formula=["FALSE"], fill=AMBER))
    _sheet(wb, "Price_Matrix", result.comparison.reset_index())

    risk = p[["mpn", "description", "lifecycle", "supplier", "approved_sources", "risk_level", "risk_score",
              "risk_flags", "approved_alternates", "candidate_alternates"]].sort_values("risk_score", ascending=False)
    ws = _sheet(wb, "Risk_Register", risk)
    rl = _col(risk, "risk_level")
    rng = f"{rl}2:{rl}{len(risk) + 1}"
    ws.conditional_formatting.add(rng, FormulaRule(formula=[f'{rl}2="High"'], fill=RED))
    ws.conditional_formatting.add(rng, FormulaRule(formula=[f'{rl}2="Medium"'], fill=AMBER))
    ws.conditional_formatting.add(rng, FormulaRule(formula=[f'{rl}2="Low"'], fill=GREEN))

    plan = p[["mpn", "description", "gross_req", "on_hand", "open_po_in_time", "net_req", "supplier",
              "order_qty", "effective_lead_days", "order_by_date", "expected_receipt", "procurement_status"]]
    ws = _sheet(wb, "Procurement_Plan", plan.sort_values("order_by_date", na_position="last"))
    st = _col(plan, "procurement_status")
    ws.conditional_formatting.add(f"{st}2:{st}{len(plan) + 1}",
                                  FormulaRule(formula=[f'LEFT({st}2,8)="SHORTAGE"'], fill=RED))
    _sheet(wb, "Shortage_Alerts", result.shortages)
    _sheet(wb, "AVL", result.avl)
    _sheet(wb, "Alternates", result.alternates)
    _sheet(wb, "Revision_Changes", result.revision_changes if len(result.revision_changes) else pd.DataFrame({"info": ["No previous revision"]}))
    _sheet(wb, "BOM_Issues", result.issues if len(result.issues) else pd.DataFrame({"info": ["No issues"]}))
    assumptions = pd.DataFrame(
        [("Landed cost", "unit price x (1 + freight) x (1 + duty)")] +
        [(f"Freight {k}", v) for k, v in s.freight_pct.items()] + [(f"Duty {k}", v) for k, v in s.duty_pct.items()] +
        [(f"Attrition {k}", v) for k, v in s.attrition_pct.items()] +
        [("Long lead threshold (weeks)", s.long_lead_weeks), ("Receiving buffer (days)", s.receiving_buffer_days),
         ("Data", SIMULATED_NOTE)], columns=["assumption", "value"])
    _sheet(wb, "Assumptions", assumptions)
    wb.save(path)
    return path
