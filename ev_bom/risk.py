"""Supply risk flags and a simple weighted risk score per part."""
from __future__ import annotations

import pandas as pd

from .config import Settings

WEIGHTS = {"NO_APPROVED_SOURCE": 5, "NO_STOCK": 3, "LIFECYCLE": 3, "LONG_LEAD": 2,
           "SINGLE_SOURCE": 2, "NO_ALTERNATE": 1, "LOW_STOCK": 1, "CHEAPER_NON_AVL": 0}
BAD_LIFECYCLE = {"NRND", "EOL", "LTB", "OBSOLETE"}


def assess(sel: pd.DataFrame, alternates: pd.DataFrame, settings: Settings) -> pd.DataFrame:
    approved_alts = alternates[alternates["status"].str.lower() == "approved"].groupby("mpn")["alternate_mpn"].apply(", ".join)
    candidate_alts = alternates[alternates["status"].str.lower() != "approved"].groupby("mpn")["alternate_mpn"].apply(", ".join)
    rows = []
    for _, r in sel.iterrows():
        flags = []
        if r["approved_sources"] == 0:
            flags.append("NO_APPROVED_SOURCE")
        if r["net_req"] > 0 and r["approved_sources"] > 0 and not r["in_stock"]:
            flags.append("NO_STOCK")
        if str(r["lifecycle"]).upper() in BAD_LIFECYCLE:
            flags.append("LIFECYCLE")
        if r["net_req"] > 0 and r["effective_lead_days"] is not None and pd.notna(r["effective_lead_days"]) \
                and r["effective_lead_days"] >= settings.long_lead_weeks * 7:
            flags.append("LONG_LEAD")
        if r["approved_sources"] == 1:
            flags.append("SINGLE_SOURCE")
            if r["mpn"] not in approved_alts.index:
                flags.append("NO_ALTERNATE")
        if r["net_req"] > 0 and r["market_stock_approved"] < settings.low_stock_multiple * r["net_req"]:
            flags.append("LOW_STOCK")
        if r.get("cheaper_non_avl"):
            flags.append("CHEAPER_NON_AVL")
        score = sum(WEIGHTS[f] for f in flags)
        level = "High" if score >= 5 else "Medium" if score >= 2 else "Low"
        rows.append({"mpn": r["mpn"], "risk_flags": ", ".join(flags), "risk_score": score, "risk_level": level,
                     "approved_alternates": approved_alts.get(r["mpn"], ""),
                     "candidate_alternates": candidate_alts.get(r["mpn"], "")})
    return sel.merge(pd.DataFrame(rows), on="mpn", how="left")
