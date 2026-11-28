"""The data pipeline's own logic (no network, no xl2times run)."""
import json

import openpyxl
import pandas as pd

from datapipe import validate
from datapipe.veda import case_files, csv2xlsx


def test_case_files_maps_dd_names_to_workbooks(tmp_path):
    veda = tmp_path / "veda"
    (veda / "SuppXLS").mkdir(parents=True)
    for name in ("SysSettings.xlsx", "BY_Trans.xlsx", "VT_EUReg_AGR_V2p0.xlsm",
                 "SuppXLS/Scen_NewHouses_and_retrofits.xlsx", "SuppXLS/Scen_UC_TRA.xlsx"):
        (veda / name).touch()
    run = tmp_path / "case.run"
    run.write_text("$BATINCLUDE base.dd\n$BATINCLUDE case_ts.dd\n$BATINCLUDE uc_tra.dd\n"
                   "$BATINCLUDE newhouses_and_retrofits.dd\n$BATINCLUDE nowhere.dd\n")
    files, missing = case_files.case_files(run, veda)
    names = [f.name for f in files]
    # a DD name ending in "ts" is not the timeslice file (newhouses_and_retrofi-ts was dropped once)
    assert "Scen_NewHouses_and_retrofits.xlsx" in names
    assert "Scen_UC_TRA.xlsx" in names
    assert names[:2] == ["SysSettings.xlsx", "BY_Trans.xlsx"]
    assert missing == ["nowhere"]


def test_validate_summary_sums_countries_by_sector_and_year():
    rows = pd.DataFrame([
        ("AT", 2010, "Industry", 10.0, 12.0), ("BE", 2010, "Industry", 5.0, 4.0),
        ("AT", 2010, "All", 30.0, 33.0), ("BE", 2010, "All", 20.0, 18.0),
    ], columns=["region", "year", "sector", "model_twh", "eurostat_twh"])
    text = validate.summary(rows)
    assert "| Industry | 15 / 16 |" in text
    assert "| All | 50 / 51 |" in text
    assert "| Transport | – |" in text
    assert "2 countries in both" in text


def test_csv2xlsx_keeps_text_starting_with_equals(tmp_path):
    src = tmp_path / "Book"
    src.mkdir()
    (src / "S.csv").write_text(",Attribute,Val_Cond,AllRegions\n,START,=2006,2011\n,EFF,,0.35\n")
    (src / "_workbook.json").write_text(json.dumps({"file": "Book.xlsx", "sheets": [{"title": "S", "csv": "S.csv"}]}))
    out = csv2xlsx.build(src, tmp_path / "out")
    rows = list(openpyxl.load_workbook(out, read_only=True)["S"].iter_rows(values_only=True))
    assert rows[1][1:4] == ("START", "=2006", 2011)      # a Val_Cond, not a formula
    assert rows[2][3] == 0.35 and rows[2][2] is None
