# Architecture

## Data flow

```
data/*.csv + settings.json
        │
        ▼
data_io.read_table ── schema + numeric checks (DataError on bad input)
        │
        ▼
bom.validate_bom ──── structure checks (parents, levels, cycles, ref-des, MPNs)
bom.explode ───────── multi-level BOM → one row per MPN with qty per converter
        │
        ▼
sourcing.build_requirements   gross = qty × build × (1 + attrition); net = gross − stock − POs in time
sourcing.evaluate_quotes      per part × supplier: order qty (MOQ, multiple), tier price, landed cost, stock, lead
sourcing.select_suppliers     AVL only → lowest total landed in stock → else shortest lead on backorder
        │
        ▼
risk.assess                   flags + weighted score + alternates
planning.procurement_plan     order-by date, expected receipt, status
planning.shortage_alerts      parts that arrive after the dock date
        │
        ├──► excel_export.export   (openpyxl workbook, live formulas)
        ├──► database.save_*       (SQLite: revisions, quotes, AVL, run history)
        └──► app/streamlit_app.py  (interactive dashboard)
```

## Key formulas

| Quantity | Formula |
|---|---|
| Qty per converter | product of `qty_per_parent` from the part up to the top assembly, summed if the MPN appears on several assemblies |
| Gross requirement | ceil(qty per converter × build qty × (1 + attrition %)) |
| Net requirement | max(0, gross − on hand − open PO qty due before the dock date) |
| Order quantity | ceil(max(net, MOQ) / order multiple) × order multiple |
| Unit price | price of the highest break ≤ order quantity |
| Landed unit cost | unit price × (1 + freight %) × (1 + duty %) |
| Effective lead time | transit days if stock ≥ order qty, otherwise factory lead weeks × 7 + transit days |
| Dock date | need date − receiving buffer days |
| Order-by date | dock date − effective lead time |
| Cost per converter | Σ qty per converter × landed unit cost of the selected supplier |

## Risk scoring

| Flag | Weight | Meaning |
|---|---|---|
| NO_APPROVED_SOURCE | 5 | no AVL supplier quotes the part |
| NO_STOCK | 3 | selected supplier must backorder |
| LIFECYCLE | 3 | NRND, LTB, EOL or obsolete |
| LONG_LEAD | 2 | lead time ≥ threshold (default 12 weeks) |
| SINGLE_SOURCE | 2 | only one approved supplier |
| NO_ALTERNATE | 1 | single source and no approved alternate |
| LOW_STOCK | 1 | approved market stock < 3 × requirement |
| CHEAPER_NON_AVL | 0 | information only: a cheaper unapproved source exists |

Score ≥ 5 = High, 2-4 = Medium, below 2 = Low.

## Database (SQLite)

`bom_revision`, `bom_line` (per revision), `supplier_quote`, `avl`, `sourcing_run` (one row per run with cost and risk totals) and `sourcing_line` (selected supplier and status per part per run). `database.SUPPLIER_RANK_SQL` shows a CTE + `RANK() OVER (PARTITION BY mpn ...)` query that ranks suppliers per part.

## Design choices

- **Pure functions on DataFrames:** every step takes tables and returns tables, which keeps each step testable.
- **Total cost, not unit price:** suppliers are compared on order total because MOQ and order multiples change what you actually pay.
- **AVL is a hard rule:** unapproved suppliers are shown for negotiation but never selected.
- **Fixed "as of" date in settings:** makes results and tests reproducible.
