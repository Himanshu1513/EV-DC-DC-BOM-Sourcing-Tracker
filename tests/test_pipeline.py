from datetime import date

import openpyxl
import pandas as pd
import pytest

from ev_bom import database, excel_export, pipeline
from ev_bom.cli import main
from ev_bom.config import Settings
from ev_bom.planning import procurement_plan
from ev_bom.revisions import diff_revisions


def test_full_run_summary(data_dir, settings):
    res = pipeline.run(data_dir, settings)
    assert res.summary["line_items"] == 71
    assert res.summary["electronic_line_items"] >= 60
    # cost per converter equals the sum of each part's qty x landed unit cost
    expected = (res.parts["qty_per_unit"] * res.parts["landed_unit_inr"]).sum()
    assert res.summary["unit_cost_inr"] == pytest.approx(expected, rel=1e-6)
    assert res.summary["shortages"] == len(res.shortages)


def test_known_shortage_detected(data_dir, settings):
    res = pipeline.run(data_dir, settings)
    assert "XFMR-PSFB-2K5-R1" in set(res.shortages["mpn"])   # 16-week custom transformer for a 2-month build


def test_open_po_covers_requirement(data_dir, settings):
    res = pipeline.run(data_dir, settings)
    stm = res.parts.set_index("mpn").loc["STM32G474RET6"]
    assert stm["net_req"] == 0 and stm["procurement_status"].startswith("Covered")


def test_revision_diff(data_dir):
    from ev_bom.data_io import read_table
    d = diff_revisions(read_table(data_dir / "bom_rev_A.csv", "bom"), read_table(data_dir / "bom_rev_B.csv", "bom"))
    assert set(d["change"]) == {"Added", "Removed", "Changed"}
    assert "ACS724LLCTR-30AB-T" in set(d["old"])


def test_order_by_date_logic():
    s = Settings(need_date=date(2027, 3, 1), today=date(2027, 1, 1), receiving_buffer_days=7)
    plan = procurement_plan(pd.DataFrame({"net_req": [10, 10, 0], "effective_lead_days": [14, 70, 14],
                                          "approved_sources": [1, 1, 1]}), s)
    assert plan.loc[0, "order_by_date"] == date(2027, 2, 8)
    assert plan.loc[1, "procurement_status"] == "SHORTAGE: will arrive late"
    assert plan.loc[2, "procurement_status"].startswith("Covered")


def test_excel_export(tmp_path, data_dir, settings):
    res = pipeline.run(data_dir, settings)
    path = excel_export.export(res, tmp_path / "r.xlsx")
    wb = openpyxl.load_workbook(path)
    for sheet in ["Summary", "Costed_BOM", "Multi_Level_BOM", "Supplier_Comparison", "Risk_Register",
                  "Procurement_Plan", "Shortage_Alerts", "AVL", "Alternates", "Revision_Changes"]:
        assert sheet in wb.sheetnames
    assert str(wb["Costed_BOM"]["L2"].value).startswith("=")   # live formula


def test_database_roundtrip(tmp_path, data_dir, settings):
    res = pipeline.run(data_dir, settings)
    con = database.connect(tmp_path / "t.db")
    database.save_revision(con, "rev_B", res.bom)
    from ev_bom.data_io import read_table
    database.save_reference_data(con, read_table(data_dir / "supplier_quotes.csv", "quotes"), res.avl)
    run_id = database.save_run(con, "rev_B", settings, res.summary, res.parts)
    assert run_id == 1
    assert len(database.run_history(con)) == 1
    rank = database.supplier_ranking(con)
    assert (rank.groupby("mpn")["price_rank"].min() == 1).all()


def test_bad_input_rejected(tmp_path, data_dir, settings):
    import shutil
    for f in data_dir.glob("*.csv"):
        shutil.copy(f, tmp_path / f.name)
    (tmp_path / "supplier_quotes.csv").write_text("mpn,supplier\nX,Y\n")
    with pytest.raises(ValueError):
        pipeline.run(tmp_path, settings)


def test_cli_run(tmp_path, data_dir):
    code = main(["run", "--data", str(data_dir), "--settings", str(data_dir / "settings.json"),
                 "--out", str(tmp_path / "o.xlsx"), "--db", str(tmp_path / "o.db")])
    assert code == 0 and (tmp_path / "o.xlsx").exists()


def test_streamlit_app_runs():
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file("../app/streamlit_app.py", default_timeout=60).run()
    assert not at.exception
    assert len(at.metric) == 6
