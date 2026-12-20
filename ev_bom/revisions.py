"""Compare two BOM revisions line by line."""
from __future__ import annotations

import pandas as pd


def diff_revisions(old: pd.DataFrame, new: pd.DataFrame) -> pd.DataFrame:
    key = "item_id"
    o, n = old.set_index(key), new.set_index(key)
    rows = []
    for item in sorted(set(n.index) - set(o.index)):
        rows.append({"item_id": item, "change": "Added", "field": "", "old": "", "new": n.at[item, "mpn"],
                     "description": n.at[item, "description"]})
    for item in sorted(set(o.index) - set(n.index)):
        rows.append({"item_id": item, "change": "Removed", "field": "", "old": o.at[item, "mpn"], "new": "",
                     "description": o.at[item, "description"]})
    for item in sorted(set(o.index) & set(n.index)):
        for field in ["mpn", "manufacturer", "qty_per_parent", "ref_des", "parent_id", "spec"]:
            a, b = o.at[item, field], n.at[item, field]
            if str(a) != str(b):
                rows.append({"item_id": item, "change": "Changed", "field": field, "old": a, "new": b,
                             "description": n.at[item, "description"]})
    return pd.DataFrame(rows, columns=["item_id", "change", "field", "old", "new", "description"])
