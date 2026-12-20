"""Load and schema-check the input CSV files."""
from __future__ import annotations

from pathlib import Path
import pandas as pd


class DataError(ValueError):
    """Raised when an input file is missing columns or has bad values."""


SCHEMAS = {
    "bom": ["item_id", "level", "parent_id", "mpn", "manufacturer", "description", "category",
            "spec", "ref_des", "qty_per_parent", "uom", "lifecycle"],
    "quotes": ["mpn", "supplier", "supplier_sku", "stock", "moq", "order_multiple",
               "lead_time_weeks", "transit_days", "break_qty", "unit_price_inr"],
    "avl": ["mpn", "supplier", "approved"],
    "alternates": ["mpn", "alternate_mpn", "alternate_manufacturer", "status", "note"],
    "inventory": ["mpn", "on_hand"],
    "open_pos": ["po_number", "mpn", "supplier", "qty", "expected_date"],
}
NUMERIC = {
    "bom": ["level", "qty_per_parent"],
    "quotes": ["stock", "moq", "order_multiple", "lead_time_weeks", "transit_days", "break_qty", "unit_price_inr"],
    "inventory": ["on_hand"],
    "open_pos": ["qty"],
}


def read_table(path: str | Path, kind: str) -> pd.DataFrame:
    path = Path(path)
    if not path.exists():
        raise DataError(f"{kind}: file not found: {path}")
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    df.columns = [c.strip() for c in df.columns]
    missing = [c for c in SCHEMAS[kind] if c not in df.columns]
    if missing:
        raise DataError(f"{kind}: {path.name} is missing columns {missing}")
    for col in df.columns:
        df[col] = df[col].str.strip()
    for col in NUMERIC.get(kind, []):
        converted = pd.to_numeric(df[col].replace("", "0"), errors="coerce")
        bad = df.loc[converted.isna(), col]
        if not bad.empty:
            raise DataError(f"{kind}: non-numeric values in '{col}': {bad.tolist()[:5]}")
        if (converted < 0).any():
            raise DataError(f"{kind}: negative values in '{col}'")
        df[col] = converted
    if kind == "open_pos":
        df["expected_date"] = pd.to_datetime(df["expected_date"], errors="raise").dt.date
    if kind == "avl":
        df["approved"] = df["approved"].str.upper().isin(["Y", "YES", "TRUE", "1"])
    return df


def load_inputs(data_dir: str | Path, bom_file: str = "bom_rev_B.csv") -> dict[str, pd.DataFrame]:
    d = Path(data_dir)
    return {
        "bom": read_table(d / bom_file, "bom"),
        "quotes": read_table(d / "supplier_quotes.csv", "quotes"),
        "avl": read_table(d / "avl.csv", "avl"),
        "alternates": read_table(d / "alternates.csv", "alternates"),
        "inventory": read_table(d / "inventory.csv", "inventory"),
        "open_pos": read_table(d / "open_pos.csv", "open_pos"),
    }
