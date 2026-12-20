# EV DC-DC Converter BOM and Sourcing Tracker

A Python tool that costs, sources and risk-checks the multi-level Bill of Materials of a **2.5 kW EV auxiliary DC-DC converter** (HV battery 250-450 V to the 13.5 V low-voltage bus). It compares distributor quotes on **landed cost**, respects the **Approved Vendor List**, flags **single-source, long-lead and end-of-life parts**, plans **order-by dates** for a build and raises **material shortage alerts**. Results go to an **Excel workbook**, a **SQLite** history and a **Streamlit** dashboard.

> **Sample data is simulated.** Part numbers are real catalogue parts, but prices, stock, MOQs, lead times, custom-part vendors, AVL decisions, inventory and POs are illustrative, not real quotations. See [`data/README.md`](data/README.md).

![Dashboard overview](docs/screenshots/01_overview.png)


## Objectives

- Cost a multi-level EV converter BOM per unit and per build against a target cost.
- Choose the best approved source for every part on landed cost, not list price.
- Find supply risks early: single-source, long-lead, end-of-life and low-stock parts, with alternates.
- Tell the buyer when each part must be ordered and which parts will be short for a build.
- Keep BOM revisions and sourcing runs traceable.

## Technology stack

Python 3.11+, pandas, openpyxl (Excel export with formulas), SQLite (revisions and run history), Streamlit + Plotly (dashboard), pytest

## What it does

| Area | Feature |
|---|---|
| BOM | Multi-level BOM (converter → 5 sub-assemblies → 71 purchased parts, 60 of them electronic), structure validation (parents, levels, cycles, duplicate reference designators, missing MPNs), explosion to quantity per converter |
| Revisions | Line-by-line diff between BOM revisions (added, removed, changed MPN, quantity, reference designators); revisions stored in SQLite |
| Requirements | Build quantity × quantity per unit, plus pick-and-place attrition for passives, netted against stock on hand and open POs arriving in time |
| Supplier comparison | DigiKey, Mouser, Element14, LCSC and custom vendors: MOQ, order multiple, price breaks, stock, factory lead time and transit time |
| Landed cost | Unit price × (1 + freight) × (1 + customs duty), per supplier |
| Selection | Approved (AVL) suppliers only → lowest **total** landed cost among suppliers with enough stock → otherwise shortest lead time on backorder |
| Risk | NO_APPROVED_SOURCE, NO_STOCK, LIFECYCLE (NRND/LTB/EOL), LONG_LEAD, SINGLE_SOURCE, NO_ALTERNATE, LOW_STOCK, CHEAPER_NON_AVL, with a weighted score and High/Medium/Low level |
| Alternates | Approved and candidate alternates shown next to each risky part |
| Planning | Order-by date = need date − receiving buffer − lead time; status: covered, plan order, order this week, or shortage |
| Shortages | Parts that cannot arrive before the build, with days late |
| Outputs | 13-sheet Excel workbook with live formulas (SUMIF, IFERROR) and conditional formatting; SQLite database; Streamlit dashboard; CLI |

## Quick start

```bash
git clone https://github.com/Himanshu1513/EV-DC-DC-BOM-Sourcing-Tracker.git
cd EV-DC-DC-BOM-Sourcing-Tracker
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python -m ev_bom.cli run                 # writes output/EV_DCDC_Sourcing_Report.xlsx and output/ev_bom.db
streamlit run app/streamlit_app.py       # opens the dashboard in your browser
python -m pytest                         # runs the test suite
```

Other commands:

```bash
python -m ev_bom.cli run --build-qty 200                       # re-plan for a pilot build of 200
python -m ev_bom.cli diff data/bom_rev_A.csv data/bom_rev_B.csv  # compare revisions
python -m ev_bom.cli history                                   # list saved runs
python scripts/generate_sample_data.py                         # regenerate the sample data
```

## Sample result (build of 20, need date 15 Feb 2027, as of 20 Dec 2026)

| Metric | Value |
|---|---|
| Material cost per converter | ₹29,149 (target ₹25,000, gap ₹4,149) |
| Purchase value for the build | ₹5,95,338 |
| Parts to buy | 54 of 71 (the rest are covered by stock or open POs) |
| High-risk / single-source / long-lead parts | 9 / 9 / 7 |
| Shortage alerts | 7: custom magnetics, die-cast housing, HV connector, DC-link film capacitor and the isolated gate driver cannot arrive in time |

Findings the tool surfaces:

- **Landed cost changes the winner.** For the 650 V MOSFET, DigiKey and Mouser have lower list prices, but after freight and import duty Element14 (local stock) is cheapest, and DigiKey's stock is too low for the order.
- **MOQ changes the winner.** A supplier with a lower unit price can lose once its MOQ forces a larger order.
- **The build date is not achievable** with 16-week custom magnetics and housing. The buyer should expedite, qualify the candidate second magnetics vendor or move the build.
- **Cheaper non-AVL sources** (LCSC for automotive parts, an unaudited PCB vendor) are shown but never selected.

## Screenshots

| Supplier price comparison | Risk register |
|---|---|
| ![](docs/screenshots/02_supplier.png) | ![](docs/screenshots/03_risk.png) |

| Procurement and shortages | Excel summary sheet |
|---|---|
| ![](docs/screenshots/04_procurement.png) | ![](docs/screenshots/05_excel_summary.png) |

## Folder structure

```
EV-DC-DC-BOM-Sourcing-Tracker/
├── app/streamlit_app.py        # dashboard
├── ev_bom/
│   ├── config.py               # build plan, cost assumptions, thresholds
│   ├── data_io.py              # CSV loading with schema and value checks
│   ├── bom.py                  # validation and multi-level explosion
│   ├── pricing.py              # order qty, price breaks, landed cost
│   ├── sourcing.py             # requirements, quote evaluation, supplier selection
│   ├── risk.py                 # risk flags and score
│   ├── planning.py             # order-by dates and shortage alerts
│   ├── revisions.py            # BOM revision diff
│   ├── database.py             # SQLite schema, run history, SQL ranking query
│   ├── excel_export.py         # Excel workbook
│   ├── pipeline.py             # end-to-end run
│   └── cli.py                  # command line
├── data/                       # simulated sample data + settings.json
├── scripts/generate_sample_data.py
├── tests/                      # unit, integration and dashboard tests
└── docs/                       # architecture, interview notes, history, screenshots
```

## Architecture

See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md). In short: `load → validate → explode → requirements → evaluate quotes → select → assess risk → plan → export`. Each step is a pure function on pandas DataFrames, so each one is unit-tested on its own.

## Tests

`python -m pytest` runs 28 tests: pricing rules, MOQ and stock edge cases, AVL filtering, attrition, multi-level quantities, validation errors, risk flags, order-by dates, revision diff, Excel output, SQLite round trip, bad-input rejection, the CLI and a headless run of the Streamlit app.

## Using your own data

Replace the CSVs in `data/` with the same columns (see `data/README.md`), or add `bom_rev_C.csv` and pick it in the dashboard. To use live prices, export distributor data (for example with EEZ BOM Checker or the distributors' BOM tools) into `supplier_quotes.csv`.

## Data limitations and assumptions

- All prices, stock, MOQs, lead times, custom-part vendors, AVL decisions, inventory and POs are simulated; part numbers are real catalogue parts and should be checked before any real purchase.
- Prices are in INR; there is no currency conversion.
- Landed cost uses flat freight and duty percentages per supplier, not HS-code duty tables.
- Supplier data is read from CSV; there is no live distributor API connection.
- A fixed 'as of' date (20 Dec 2026) in settings.json makes results reproducible; set it to null to use today's date.

## Project Timeline

| Milestone | Date |
|---|---|
| Project milestone | 12 March 2025 |
| Implementation committed to this repository | 20 December 2026 |

The project milestone date (12 March 2025) is the documented milestone for this project. The code in this repository was written and committed on 20 December 2026; the git history shows the real commit dates. See [`docs/DEVELOPMENT_HISTORY.md`](docs/DEVELOPMENT_HISTORY.md).

## Attribution and history

Concepts for order quantity, price breaks and best-price selection come from **EEZ BOM Checker** (MIT); no code was copied. See [`NOTICE.md`](NOTICE.md) and [`docs/DEVELOPMENT_HISTORY.md`](docs/DEVELOPMENT_HISTORY.md).

## License

MIT. See [LICENSE](LICENSE).
