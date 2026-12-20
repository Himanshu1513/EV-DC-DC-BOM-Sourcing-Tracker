"""Streamlit dashboard: streamlit run app/streamlit_app.py"""
from __future__ import annotations

import sys
import tempfile
from datetime import date
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ev_bom import database, excel_export, pipeline  # noqa: E402
from ev_bom.config import Settings, load_settings  # noqa: E402
from ev_bom.data_io import DataError  # noqa: E402

DATA = ROOT / "data"
st.set_page_config(page_title="EV DC-DC BOM & Sourcing Tracker", layout="wide")
st.title("EV DC-DC Converter: BOM & Sourcing Tracker")
st.caption("Sample data is SIMULATED: prices, stock and lead times are illustrative, not real quotations.")

base = load_settings(DATA / "settings.json")
revisions = sorted(p.name for p in DATA.glob("bom_rev_*.csv"))
with st.sidebar:
    st.header("Build plan")
    bom_file = st.selectbox("BOM revision", revisions, index=len(revisions) - 1)
    prev = st.selectbox("Compare with", ["(none)"] + [r for r in revisions if r != bom_file])
    build_qty = st.number_input("Build quantity (converters)", 1, 10000, int(base.build_qty))
    need_date = st.date_input("Need date", base.need_date)
    as_of = st.date_input("As of", base.today or date.today())
    target = st.number_input("Target material cost / converter (INR)", 1000.0, 500000.0, float(base.target_unit_cost_inr), 500.0)
    long_lead = st.slider("Long-lead threshold (weeks)", 4, 30, base.long_lead_weeks)


@st.cache_data(show_spinner="Costing and sourcing the BOM...")
def run_cached(bom_file, prev, build_qty, need_date, as_of, target, long_lead):
    s = Settings(**{**base.__dict__, "build_qty": int(build_qty), "need_date": need_date, "today": as_of,
                    "target_unit_cost_inr": float(target), "long_lead_weeks": int(long_lead)})
    return pipeline.run(DATA, s, bom_file, None if prev == "(none)" else prev)


try:
    res = run_cached(bom_file, prev, build_qty, need_date, as_of, target, long_lead)
except (DataError, ValueError) as exc:
    st.error(str(exc))
    st.stop()

sm, parts = res.summary, res.parts
c = st.columns(6)
c[0].metric("Cost / converter (INR)", f"{sm['unit_cost_inr']:,.0f}", f"{sm['cost_gap_inr']:+,.0f} vs target", delta_color="inverse")
c[1].metric("Purchase value (INR)", f"{sm['purchase_value_inr']:,.0f}")
c[2].metric("Parts to buy", f"{sm['parts_to_buy']} / {sm['line_items']}")
c[3].metric("High-risk parts", sm["high_risk_parts"])
c[4].metric("Single-source", sm["single_source_parts"])
c[5].metric("Shortage alerts", sm["shortages"])

tabs = st.tabs(["Cost overview", "Supplier price comparison", "Risk register", "Procurement & shortages",
                "BOM & revisions", "AVL & alternates", "Export & history"])

with tabs[0]:
    by_cat = parts.groupby("category", as_index=False)["unit_cost_contribution_inr"].sum().sort_values("unit_cost_contribution_inr")
    st.plotly_chart(px.bar(by_cat, x="unit_cost_contribution_inr", y="category", orientation="h",
                           labels={"unit_cost_contribution_inr": "INR per converter", "category": ""},
                           title="Material cost per converter by category", height=620).update_yaxes(dtick=1), use_container_width=True)
    top = parts.nlargest(10, "unit_cost_contribution_inr")[["mpn", "description", "supplier", "qty_per_unit",
                                                            "landed_unit_inr", "unit_cost_contribution_inr"]]
    st.subheader("Top 10 cost drivers")
    st.dataframe(top, hide_index=True, use_container_width=True)

with tabs[1]:
    ev = res.evaluations
    part = st.selectbox("Part", sorted(ev["mpn"].unique()),
                        index=sorted(ev["mpn"].unique()).index("IPW65R048CFDA") if "IPW65R048CFDA" in set(ev["mpn"]) else 0)
    sub = ev[ev["mpn"] == part].copy()
    sub["status"] = sub.apply(lambda r: ("AVL" if r["approved"] else "Not on AVL") + (", in stock" if r["in_stock"] else ", backorder"), axis=1)
    sub = sub.rename(columns={"unit_price_inr": "List price", "landed_unit_inr": "Landed cost"})
    fig = px.bar(sub, x="supplier", y=["List price", "Landed cost"], barmode="group",
                 title=f"{part}: list price vs landed cost per unit (INR)", labels={"value": "INR", "variable": ""})
    st.plotly_chart(fig, use_container_width=True)
    chosen = parts.loc[parts["mpn"] == part].iloc[0]
    st.info(f"Selected: **{chosen['supplier'] or 'none'}** ({chosen['selection_basis']}). "
            f"Order qty {int(chosen['order_qty'])}, lead time {chosen['effective_lead_days']} days.")
    st.dataframe(sub[["supplier", "status", "stock", "moq", "order_qty", "List price", "Landed cost",
                      "landed_total_inr", "factory_lead_weeks", "effective_lead_days"]], hide_index=True, use_container_width=True)
    st.subheader("Landed unit price matrix (all parts)")
    st.dataframe(res.comparison, use_container_width=True)

with tabs[2]:
    lv = st.multiselect("Risk level", ["High", "Medium", "Low"], ["High", "Medium"])
    rk = parts[parts["risk_level"].isin(lv)].sort_values("risk_score", ascending=False)
    st.dataframe(rk[["mpn", "description", "lifecycle", "supplier", "approved_sources", "risk_level", "risk_score",
                     "risk_flags", "approved_alternates", "candidate_alternates"]], hide_index=True, use_container_width=True)
    flags = parts["risk_flags"].str.split(", ").explode().replace("", pd.NA).dropna().value_counts().reset_index()
    flags.columns = ["flag", "parts"]
    st.plotly_chart(px.bar(flags, x="flag", y="parts", title="Parts per risk flag"), use_container_width=True)

with tabs[3]:
    if len(res.shortages):
        st.error(f"{len(res.shortages)} material shortage alert(s) for {res.settings.build_name}")
        st.dataframe(res.shortages, hide_index=True, use_container_width=True)
    else:
        st.success("No material shortages for this build plan.")
    plan = parts[parts["net_req"] > 0].dropna(subset=["order_by_date"]).copy()
    plan["order_by_date"] = pd.to_datetime(plan["order_by_date"])
    fig = px.scatter(plan, x="order_by_date", y="mpn", color="procurement_status", hover_data=["supplier", "effective_lead_days"],
                     title="Order-by date per part", height=max(400, 16 * len(plan)))
    fig.add_vline(x=pd.Timestamp(res.settings.as_of()), line_dash="dash")
    st.plotly_chart(fig, use_container_width=True)
    st.dataframe(parts[["mpn", "gross_req", "on_hand", "open_po_in_time", "net_req", "supplier", "order_qty",
                        "effective_lead_days", "order_by_date", "expected_receipt", "procurement_status"]],
                 hide_index=True, use_container_width=True)

with tabs[4]:
    view = res.bom.copy()
    view["description"] = ["\u2003" * int(l) + d for l, d in zip(view["level"], view["description"])]
    st.dataframe(view, hide_index=True, use_container_width=True)
    st.subheader("Revision changes")
    st.dataframe(res.revision_changes, hide_index=True, use_container_width=True) if len(res.revision_changes) else st.write("Choose a revision to compare in the sidebar.")
    if len(res.issues):
        st.warning("BOM issues")
        st.dataframe(res.issues, hide_index=True)

with tabs[5]:
    st.dataframe(res.avl.pivot_table(index="mpn", columns="supplier", values="approved", aggfunc="first"), use_container_width=True)
    st.dataframe(res.alternates, hide_index=True, use_container_width=True)

with tabs[6]:
    with tempfile.TemporaryDirectory() as tmp:
        out = excel_export.export(res, Path(tmp) / "EV_DCDC_Sourcing_Report.xlsx")
        st.download_button("Download Excel report", out.read_bytes(), file_name=out.name,
                           mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    db_path = ROOT / "output" / "ev_bom.db"
    if st.button("Save this run to the SQLite database"):
        db_path.parent.mkdir(exist_ok=True)
        con = database.connect(db_path)
        database.save_revision(con, Path(bom_file).stem, res.bom, bom_file)
        run_id = database.save_run(con, Path(bom_file).stem, res.settings, sm, parts)
        st.success(f"Saved as run {run_id}")
    if db_path.exists():
        st.dataframe(database.run_history(database.connect(db_path)), hide_index=True)
