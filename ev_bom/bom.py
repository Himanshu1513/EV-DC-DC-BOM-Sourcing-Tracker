"""Multi-level BOM: structure checks and explosion to per-unit part quantities."""
from __future__ import annotations

import re
import pandas as pd


def expand_refdes(ref_des: str) -> list[str]:
    """'C1-C4,C9' -> ['C1','C2','C3','C4','C9']."""
    out: list[str] = []
    for token in filter(None, (t.strip() for t in str(ref_des).split(","))):
        m = re.fullmatch(r"([A-Za-z]+)(\d+)-([A-Za-z]+)?(\d+)", token)
        if m:
            prefix, start, _, end = m.groups()
            out += [f"{prefix}{i}" for i in range(int(start), int(end) + 1)]
        else:
            out.append(token)
    return out


def validate_bom(bom: pd.DataFrame) -> list[dict]:
    """Return a list of issues; an empty list means the BOM is clean."""
    issues: list[dict] = []

    def add(item, severity, message):
        issues.append({"item_id": item, "severity": severity, "issue": message})

    dupes = bom[bom["item_id"].duplicated(keep=False)]
    for item in dupes["item_id"].unique():
        add(item, "Error", "Duplicate item_id")
    ids = set(bom["item_id"])
    roots = bom[bom["level"] == 0]
    if len(roots) != 1:
        add("-", "Error", f"Expected exactly one level-0 assembly, found {len(roots)}")
    parents = dict(zip(bom["item_id"], bom["parent_id"]))
    levels = dict(zip(bom["item_id"], bom["level"]))
    for _, r in bom.iterrows():
        if r["level"] > 0:
            if r["parent_id"] not in ids:
                add(r["item_id"], "Error", f"Parent '{r['parent_id']}' not found")
            elif levels[r["parent_id"]] != r["level"] - 1:
                add(r["item_id"], "Error", "Level does not match parent level + 1")
        if r["qty_per_parent"] <= 0:
            add(r["item_id"], "Error", "Quantity must be greater than zero")
    # cycle check
    for item in ids:
        seen, node = set(), item
        while node in parents and parents[node]:
            if node in seen:
                add(item, "Error", "Circular parent reference")
                break
            seen.add(node)
            node = parents[node]
    leaves = bom[~bom["item_id"].isin(set(bom["parent_id"]))]
    seen_refs: dict[str, str] = {}
    for _, r in leaves.iterrows():
        if not r["mpn"]:
            add(r["item_id"], "Error", "Purchased part has no manufacturer part number")
        refs = expand_refdes(r["ref_des"]) if r["ref_des"] else []
        if refs and r["uom"] == "pcs" and len(refs) != int(r["qty_per_parent"]):
            add(r["item_id"], "Warning", f"Reference designators ({len(refs)}) do not match quantity ({int(r['qty_per_parent'])})")
        for ref in refs:
            key = f"{r['parent_id']}:{ref}"
            if key in seen_refs:
                add(r["item_id"], "Error", f"Reference designator {ref} also used by {seen_refs[key]}")
            seen_refs[key] = r["item_id"]
    return issues


def explode(bom: pd.DataFrame) -> pd.DataFrame:
    """Return purchased (leaf) parts with quantity per top-level converter.

    Extended quantity = product of qty_per_parent along the path to the top assembly.
    """
    by_id = bom.set_index("item_id")
    parent_ids = set(bom["parent_id"])

    def path_qty(item_id: str) -> float:
        qty, node = 1.0, item_id
        while node and node in by_id.index:
            qty *= float(by_id.at[node, "qty_per_parent"])
            node = by_id.at[node, "parent_id"]
        return qty

    leaves = bom[~bom["item_id"].isin(parent_ids) & (bom["level"] > 0)].copy()
    leaves["qty_per_unit"] = leaves["item_id"].map(path_qty)
    leaves["assembly"] = leaves["parent_id"]
    # the same MPN can sit on several assemblies: keep one row per MPN for sourcing
    agg = (leaves.groupby("mpn", as_index=False)
           .agg(item_id=("item_id", "first"), manufacturer=("manufacturer", "first"),
                description=("description", "first"), category=("category", "first"),
                spec=("spec", "first"), uom=("uom", "first"), lifecycle=("lifecycle", "first"),
                assembly=("assembly", lambda s: ", ".join(sorted(set(s)))),
                qty_per_unit=("qty_per_unit", "sum")))
    return agg.sort_values("item_id").reset_index(drop=True)
