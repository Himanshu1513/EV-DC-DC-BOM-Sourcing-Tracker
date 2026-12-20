"""SQLite storage for BOM revisions, quotes and sourcing runs."""
from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path

import pandas as pd

SCHEMA = """
CREATE TABLE IF NOT EXISTS bom_revision (
    revision TEXT PRIMARY KEY, loaded_at TEXT NOT NULL, source_file TEXT, note TEXT);
CREATE TABLE IF NOT EXISTS bom_line (
    revision TEXT NOT NULL REFERENCES bom_revision(revision), item_id TEXT NOT NULL, level INTEGER,
    parent_id TEXT, mpn TEXT, manufacturer TEXT, description TEXT, category TEXT, spec TEXT,
    ref_des TEXT, qty_per_parent REAL, uom TEXT, lifecycle TEXT, PRIMARY KEY (revision, item_id));
CREATE TABLE IF NOT EXISTS supplier_quote (
    mpn TEXT, supplier TEXT, supplier_sku TEXT, stock INTEGER, moq INTEGER, order_multiple INTEGER,
    lead_time_weeks INTEGER, transit_days INTEGER, break_qty INTEGER, unit_price_inr REAL);
CREATE TABLE IF NOT EXISTS avl (mpn TEXT, supplier TEXT, approved INTEGER, PRIMARY KEY (mpn, supplier));
CREATE TABLE IF NOT EXISTS sourcing_run (
    run_id INTEGER PRIMARY KEY AUTOINCREMENT, run_at TEXT, revision TEXT, build_name TEXT,
    build_qty INTEGER, unit_cost_inr REAL, target_unit_cost_inr REAL, high_risk_parts INTEGER, shortages INTEGER);
CREATE TABLE IF NOT EXISTS sourcing_line (
    run_id INTEGER REFERENCES sourcing_run(run_id), mpn TEXT, supplier TEXT, order_qty INTEGER,
    landed_unit_inr REAL, landed_total_inr REAL, risk_level TEXT, risk_flags TEXT, procurement_status TEXT);
"""


def connect(path: str | Path) -> sqlite3.Connection:
    con = sqlite3.connect(str(path))
    con.execute("PRAGMA foreign_keys = ON")
    con.executescript(SCHEMA)
    return con


def save_revision(con, revision: str, bom: pd.DataFrame, source_file: str = "", note: str = "") -> None:
    with con:
        con.execute("DELETE FROM bom_line WHERE revision = ?", (revision,))
        con.execute("INSERT OR REPLACE INTO bom_revision VALUES (?,?,?,?)",
                    (revision, datetime.now().isoformat(timespec="seconds"), source_file, note))
        cols = ["item_id", "level", "parent_id", "mpn", "manufacturer", "description", "category", "spec",
                "ref_des", "qty_per_parent", "uom", "lifecycle"]
        df = bom[cols].copy()
        df.insert(0, "revision", revision)
        df.to_sql("bom_line", con, if_exists="append", index=False)


def save_reference_data(con, quotes: pd.DataFrame, avl: pd.DataFrame) -> None:
    with con:
        con.execute("DELETE FROM supplier_quote")
        con.execute("DELETE FROM avl")
        quotes.to_sql("supplier_quote", con, if_exists="append", index=False)
        avl.assign(approved=avl["approved"].astype(int)).to_sql("avl", con, if_exists="append", index=False)


def save_run(con, revision: str, settings, summary: dict, lines: pd.DataFrame) -> int:
    with con:
        cur = con.execute(
            "INSERT INTO sourcing_run (run_at, revision, build_name, build_qty, unit_cost_inr, "
            "target_unit_cost_inr, high_risk_parts, shortages) VALUES (?,?,?,?,?,?,?,?)",
            (datetime.now().isoformat(timespec="seconds"), revision, settings.build_name, settings.build_qty,
             summary["unit_cost_inr"], settings.target_unit_cost_inr, summary["high_risk_parts"], summary["shortages"]))
        run_id = cur.lastrowid
        cols = ["mpn", "supplier", "order_qty", "landed_unit_inr", "landed_total_inr", "risk_level",
                "risk_flags", "procurement_status"]
        lines[cols].assign(run_id=run_id).to_sql("sourcing_line", con, if_exists="append", index=False)
    return run_id


# Example analytical query: rank suppliers per part by landed unit price with a window function.
SUPPLIER_RANK_SQL = """
WITH tier AS (
    SELECT q.mpn, q.supplier, MIN(q.unit_price_inr) AS best_tier_price, MAX(q.stock) AS stock,
           MAX(q.lead_time_weeks) AS lead_time_weeks, COALESCE(a.approved, 0) AS approved
    FROM supplier_quote q LEFT JOIN avl a ON a.mpn = q.mpn AND a.supplier = q.supplier
    GROUP BY q.mpn, q.supplier)
SELECT mpn, supplier, best_tier_price, stock, lead_time_weeks, approved,
       RANK() OVER (PARTITION BY mpn ORDER BY best_tier_price) AS price_rank,
       COUNT(*) FILTER (WHERE approved = 1) OVER (PARTITION BY mpn) AS approved_sources
FROM tier ORDER BY mpn, price_rank;
"""


def supplier_ranking(con) -> pd.DataFrame:
    return pd.read_sql_query(SUPPLIER_RANK_SQL, con)


def run_history(con) -> pd.DataFrame:
    return pd.read_sql_query("SELECT * FROM sourcing_run ORDER BY run_id DESC", con)
