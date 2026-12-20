# Attribution and third-party notices

## Reference project (concepts only, no code copied)

**EEZ BOM Checker**, https://github.com/eez-open/bom_checker, MIT License, Copyright (c) 2026 EEZ - Envox Experimental Zone.

EEZ BOM Checker is an Electron/TypeScript desktop app that collects live distributor data for a KiCad BOM. This project is an independent Python implementation. The following ideas were learnt from its scope and architecture documents and re-implemented from scratch:

- order quantity = at least the MOQ, rounded up to the supplier's order multiple;
- unit price = the price-break tier reached by the order quantity;
- best source = lowest total price among suppliers with enough stock.

Everything else (multi-level BOM explosion, AVL filtering, landed cost, risk flags, alternates, procurement dates, shortage alerts, revision diff, SQLite history, Excel workbook, Streamlit dashboard) was designed for this project. No source code, data or assets from EEZ BOM Checker are included.

## Libraries

pandas (BSD-3), openpyxl (MIT), Streamlit (Apache-2.0), Plotly (MIT), pytest (MIT).

## Data

Manufacturer part numbers name real catalogue parts suitable for this kind of converter. **All prices, stock levels, MOQs, lead times, vendor names for custom parts, AVL decisions, inventory and purchase orders are simulated** for demonstration and are not real quotations from any supplier.
