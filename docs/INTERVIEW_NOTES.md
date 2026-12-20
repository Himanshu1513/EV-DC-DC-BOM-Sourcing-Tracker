# Interview notes

## 30-second pitch
"I built a Python sourcing tracker for the BOM of a 2.5 kW EV auxiliary DC-DC converter. It explodes a multi-level BOM into 71 purchased parts, compares DigiKey, Mouser, Element14, LCSC and custom vendors on landed cost, respects the approved vendor list, flags single-source and long-lead parts, and tells the buyer the order-by date for each part and which parts will be short for the build. It exports an Excel workbook and has a Streamlit dashboard. The pricing data is simulated, but the part numbers and the logic are realistic."

## Questions you should be ready for

**Why compare on landed cost and not unit price?**
Import freight and customs duty can outweigh a lower list price. In my data the 650 V MOSFET is cheaper on DigiKey and Mouser, but Element14 wins after landed cost because it ships locally with no import duty.

**How do you pick the supplier?**
Only AVL-approved suppliers. Among those with enough stock, the lowest total landed cost, because MOQ and order multiples change the real spend. If nobody has stock, the shortest lead time.

**What is a single-source risk and what do you do about it?**
Only one approved supplier, so any delay stops production. Mitigation: qualify an alternate part or second vendor, hold safety stock, or sign a supply agreement. The tool shows approved and candidate alternates beside each risky part.

**How is the order-by date calculated?**
Need date minus receiving/inspection buffer minus effective lead time. If that date is already past, it is a shortage alert.

**What would you do about the 7 shortages?**
Expedite the custom magnetics and housing (pay for faster tooling or air freight), approve the candidate second magnetics vendor for samples, use the approved alternates, or move the build date. The dashboard lets you change the need date and build quantity and see the effect.

**What does attrition mean?**
Extra quantity for parts lost on the pick-and-place machine; the tool adds 10 % for resistors and capacitors.

**What is NRND / LTB?**
Not Recommended for New Designs / Last Time Buy: the part is being phased out, so find an alternate or make a last-time buy.

**Why SQLite?**
To keep BOM revisions and a history of sourcing runs, so cost and risk can be tracked over time, and to show SQL (CTE + window function ranking).

**What are the limitations?**
Simulated prices, INR only, CSV instead of live distributor APIs, flat duty rates instead of HS codes. Next steps: connect distributor APIs, add currency conversion and HS-code duty tables.

## Walk-through for a live demo
1. `streamlit run app/streamlit_app.py`
2. Overview: cost per converter vs target and cost by category (magnetics and mechanical parts dominate).
3. Supplier comparison: pick IPW65R048CFDA and show list vs landed cost.
4. Risk register: filter High and explain the custom transformer.
5. Procurement: show the 7 shortages, then change the need date to May 2027 in the sidebar and show them disappear.
6. Export: download the Excel workbook and show the Summary and Costed_BOM formulas.
