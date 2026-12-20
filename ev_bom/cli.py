"""Command line: python -m ev_bom.cli run|diff|history"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .config import Settings, load_settings
from .data_io import DataError, read_table


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="ev-bom", description="EV DC-DC converter BOM and sourcing tracker")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", help="cost, source and risk-check a BOM revision")
    r.add_argument("--data", default="data")
    r.add_argument("--bom", default="bom_rev_B.csv")
    r.add_argument("--previous", default="bom_rev_A.csv")
    r.add_argument("--settings", default="data/settings.json")
    r.add_argument("--build-qty", type=int)
    r.add_argument("--out", default="output/EV_DCDC_Sourcing_Report.xlsx")
    r.add_argument("--db", default="output/ev_bom.db")
    d = sub.add_parser("diff", help="compare two BOM revisions")
    d.add_argument("old")
    d.add_argument("new")
    h = sub.add_parser("history", help="show saved sourcing runs")
    h.add_argument("--db", default="output/ev_bom.db")
    args = ap.parse_args(argv)
    try:
        if args.cmd == "run":
            from . import database, excel_export, pipeline
            settings = load_settings(args.settings) if Path(args.settings).exists() else Settings()
            if args.build_qty:
                settings.build_qty = args.build_qty
            res = pipeline.run(args.data, settings, args.bom, args.previous)
            out = excel_export.export(res, args.out)
            Path(args.db).parent.mkdir(parents=True, exist_ok=True)
            con = database.connect(args.db)
            database.save_revision(con, Path(args.bom).stem, res.bom, args.bom)
            data_quotes = read_table(Path(args.data) / "supplier_quotes.csv", "quotes")
            database.save_reference_data(con, data_quotes, res.avl)
            run_id = database.save_run(con, Path(args.bom).stem, settings, res.summary, res.parts)
            for k, v in res.summary.items():
                print(f"{k:24s} {v}")
            print(f"\nWorkbook: {out}\nDatabase: {args.db} (run {run_id})")
        elif args.cmd == "diff":
            from .revisions import diff_revisions
            print(diff_revisions(read_table(args.old, "bom"), read_table(args.new, "bom")).to_string(index=False))
        elif args.cmd == "history":
            from . import database
            print(database.run_history(database.connect(args.db)).to_string(index=False))
    except (DataError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
