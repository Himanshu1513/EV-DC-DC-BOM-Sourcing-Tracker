import pandas as pd

from ev_bom.bom import expand_refdes, explode, validate_bom
from ev_bom.data_io import read_table

COLS = ["item_id", "level", "parent_id", "mpn", "manufacturer", "description", "category", "spec", "ref_des",
        "qty_per_parent", "uom", "lifecycle"]


def mk(rows):
    return pd.DataFrame(rows, columns=COLS)


def test_expand_refdes():
    assert expand_refdes("C1-C3,C9") == ["C1", "C2", "C3", "C9"]
    assert expand_refdes("NTC1-NTC2") == ["NTC1", "NTC2"]


def test_multilevel_quantities_multiply():
    bom = mk([["A0", 0, "", "TOP", "", "top", "Assembly", "", "", 1, "pcs", "Active"],
              ["A1", 1, "A0", "SUB", "", "sub", "Assembly", "", "", 2, "pcs", "Active"],
              ["P1", 2, "A1", "R1K", "Yageo", "res", "Resistor", "", "R1-R3", 3, "pcs", "Active"]])
    parts = explode(bom)
    assert parts.loc[0, "qty_per_unit"] == 6  # 2 sub-assemblies x 3 resistors


def test_same_mpn_on_two_assemblies_is_summed():
    bom = mk([["A0", 0, "", "TOP", "", "top", "Assembly", "", "", 1, "pcs", "Active"],
              ["A1", 1, "A0", "S1", "", "s1", "Assembly", "", "", 1, "pcs", "Active"],
              ["A2", 1, "A0", "S2", "", "s2", "Assembly", "", "", 1, "pcs", "Active"],
              ["P1", 2, "A1", "CAP", "", "c", "Capacitor", "", "C1", 1, "pcs", "Active"],
              ["P2", 2, "A2", "CAP", "", "c", "Capacitor", "", "C1-C2", 2, "pcs", "Active"]])
    parts = explode(bom)
    assert len(parts) == 1 and parts.loc[0, "qty_per_unit"] == 3


def test_validation_catches_errors():
    bom = mk([["A0", 0, "", "TOP", "", "top", "Assembly", "", "", 1, "pcs", "Active"],
              ["P1", 1, "A0", "", "", "no mpn", "Resistor", "", "R1-R2", 3, "pcs", "Active"],
              ["P1", 1, "A9", "X", "", "dup + bad parent", "Resistor", "", "R1", 1, "pcs", "Active"]])
    text = " | ".join(i["issue"] for i in validate_bom(bom))
    assert "Duplicate item_id" in text
    assert "not found" in text
    assert "no manufacturer part number" in text
    assert "do not match quantity" in text


def test_sample_bom_is_clean(data_dir):
    bom = read_table(data_dir / "bom_rev_B.csv", "bom")
    assert [i for i in validate_bom(bom) if i["severity"] == "Error"] == []
    parts = explode(bom)
    electronic = parts[~parts["category"].isin(["Mechanical", "Harness", "PCB"])]
    assert len(electronic) >= 60
