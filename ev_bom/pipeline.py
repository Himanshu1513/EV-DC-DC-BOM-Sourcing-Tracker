"""End-to-end run: load -> validate -> explode -> requirements -> source -> risk -> plan."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

from . import bom as bom_mod
from .config import Settings
from .data_io import DataError, load_inputs, read_table
from .planning import procurement_plan, shortage_alerts
from .revisions import diff_revisions
from .risk import assess
from .sourcing import build_requirements, evaluate_quotes, price_comparison_matrix, select_suppliers


@dataclass
class Result:
    settings: Settings
    bom: pd.DataFrame
    issues: pd.DataFrame
    parts: pd.DataFrame          # one row per purchased part with sourcing, risk and plan
    evaluations: pd.DataFrame    # one row per part x supplier
    comparison: pd.DataFrame     # part x supplier landed unit price matrix
    shortages: pd.DataFrame
    revision_changes: pd.DataFrame
    avl: pd.DataFrame
    alternates: pd.DataFrame
    summary: dict = field(default_factory=dict)


def run(data_dir: str | Path, settings: Settings, bom_file: str = "bom_rev_B.csv",
        previous_bom_file: str | None = "bom_rev_A.csv", strict: bool = True) -> Result:
    settings.validate()
    data = load_inputs(data_dir, bom_file)
    issues = pd.DataFrame(bom_mod.validate_bom(data["bom"]), columns=["item_id", "severity", "issue"])
    if strict and (issues["severity"] == "Error").any():
        raise DataError("BOM has errors:\n" + issues[issues["severity"] == "Error"].to_string(index=False))
    parts = bom_mod.explode(data["bom"])
    unquoted = sorted(set(parts["mpn"]) - set(data["quotes"]["mpn"]))
    for mpn in unquoted:
        issues.loc[len(issues)] = [mpn, "Warning", "No supplier quote for this part"]
    req = build_requirements(parts, data["inventory"], data["open_pos"], settings)
    evals = evaluate_quotes(req, data["quotes"], data["avl"], settings)
    sel = select_suppliers(req, evals)
    risk = assess(sel, data["alternates"], settings)
    plan = procurement_plan(risk, settings)
    shortages = shortage_alerts(plan)
    changes = pd.DataFrame()
    if previous_bom_file and (Path(data_dir) / previous_bom_file).exists():
        changes = diff_revisions(read_table(Path(data_dir) / previous_bom_file, "bom"), data["bom"])
    unit_cost = float(plan["unit_cost_contribution_inr"].sum(skipna=True))
    summary = {
        "bom_file": bom_file, "line_items": int(len(plan)),
        "electronic_line_items": int((~plan["category"].isin(["Mechanical", "Harness", "PCB"])).sum()),
        "unit_cost_inr": round(unit_cost, 2), "target_unit_cost_inr": settings.target_unit_cost_inr,
        "cost_gap_inr": round(unit_cost - settings.target_unit_cost_inr, 2),
        "purchase_value_inr": round(float(plan["landed_total_inr"].fillna(0).sum()), 2),
        "parts_to_buy": int((plan["net_req"] > 0).sum()),
        "high_risk_parts": int((plan["risk_level"] == "High").sum()),
        "single_source_parts": int(plan["risk_flags"].str.contains("SINGLE_SOURCE").sum()),
        "long_lead_parts": int(plan["risk_flags"].str.contains("LONG_LEAD").sum()),
        "shortages": int(len(shortages)), "bom_issues": int(len(issues)),
    }
    return Result(settings, data["bom"], issues, plan, evals, price_comparison_matrix(evals), shortages,
                  changes, data["avl"], data["alternates"], summary)
