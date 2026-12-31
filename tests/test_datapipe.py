"""The data pipeline's own logic (no network, no xl2times run)."""
import json
from pathlib import Path
import shutil

import openpyxl
import pandas as pd
import pytest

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


def test_pypsa_wal_versions_ship_with_the_repo():
    """Every dataset of the config has its URL in the repository: a clone without pypsa-wal's folder (the public
    repository) could not fetch anything when versions.csv was read from there."""
    import yaml

    from datapipe import pypsa_wal

    config = yaml.safe_load((pypsa_wal.ROOT / "datapipe" / "config.yaml").read_text())
    for dataset, version in config["pypsa_wal"]["datasets"].items():
        rows = pypsa_wal.versions(dataset, str(version))
        assert rows and rows[0]["url"].startswith("https://"), dataset


def test_worldbank_parse_maps_iso3_to_model_regions():
    from datapipe import worldbank
    answer = [{"page": 1}, [
        {"countryiso3code": "GRC", "date": "2019", "value": 2.1e11},
        {"countryiso3code": "GBR", "date": "2019", "value": 3.0e12},
        {"countryiso3code": "XKX", "date": "2019", "value": None},
    ]]
    df = worldbank.parse(answer)
    assert list(df["region"]) == ["EL", "UK"]          # Greece EL, the UK UK; no value: dropped
    assert df["year"].tolist() == [2019, 2019]


def test_desnz_balance_parse(tmp_path):
    from datapipe import desnz
    wb = openpyxl.Workbook()
    wb.active.title = "Contents"
    ws = wb.create_sheet("2019")
    ws.append(["Aggregate energy commodity balance, 2019 (ktoe)"])
    ws.append(["Column1", "Coal", "Natural gas [note 2]", "Total"])
    ws.append(["Production", 1000.0, 2000.0, 3000.0])
    ws.append(["Stock change [note 4]", -10.0, 0, -10.0])
    ws.append(["Notes", None, None, None])
    path = tmp_path / "DUKES_1.1.xlsx"
    wb.save(path)
    df = desnz.parse_balance(path)
    assert set(df["fuel"]) == {"Coal", "Natural gas", "Total"}
    row = df[(df["flow"] == "Stock change") & (df["fuel"] == "Coal")].iloc[0]
    assert row["year"] == 2019 and row["ktoe"] == -10.0 and abs(row["TJ"] + 418.68) < 1e-9
    assert desnz.link('<a href="https://x/media/abc/DUKES_1.1.xlsx">', "DUKES_1.1") == "https://x/media/abc/DUKES_1.1.xlsx"


def test_run_folder_keeps_the_include_order(tmp_path):
    """The regenerated DD files go where the reference run reads its own: the timeslices first, the data after
    TIMES's declarations (initmty.mod). Read before them, G_DYEAR was reset and the BAU objective came out 22 % low."""
    from datapipe.veda import run_folder
    out, ref = tmp_path / "out", tmp_path / "ref"
    out.mkdir(); ref.mkdir()
    (out / "ts.dd").write_text("ts"); (out / "output.dd").write_text("data")
    (ref / "case.run").write_text("$BATINCLUDE case_ts.dd\n$   BATINCLUDE initsys.mod\n$   BATINCLUDE initmty.mod\n"
                                  "$BATINCLUDE base.dd\n$BATINCLUDE scen.dd\nSET MILESTONYR /2010/;\n")
    d = run_folder.main(str(out), str(ref), str(tmp_path / "new"))
    lines = (d / "new.run").read_text().splitlines()
    assert lines == ["$BATINCLUDE ts.dd", "$   BATINCLUDE initsys.mod", "$   BATINCLUDE initmty.mod",
                     "$BATINCLUDE output.dd", "SET MILESTONYR /2010/;"]


def test_run_folder_takes_the_generated_milestones(tmp_path):
    """The run file's SET MILESTONYR is the generated model's (milestonyr.dd), not the reference's: the 2019 base year's
    smoke test ran on the published 2010, 2012, 2016... periods and its objective was nonsense."""
    from datapipe.veda import run_folder
    out, ref = tmp_path / "out", tmp_path / "ref"
    out.mkdir(); ref.mkdir()
    (out / "output.dd").write_text("data")
    (out / "milestonyr.dd").write_text("SET MILESTONYR / '2019' '2020' '2023'\n'2025'  /;")
    (ref / "case.run").write_text("$   BATINCLUDE initmty.mod\n$BATINCLUDE base.dd\nSET MILESTONYR /2010,2012,2016/;\n")
    d = run_folder.main(str(out), str(ref), str(tmp_path / "new"))
    assert "SET MILESTONYR /2019,2020,2023,2025/;" in (d / "new.run").read_text()
    # the same start year: the case's own periods stay (NetZero's 11, not SysSettings' default 9)
    (out / "milestonyr.dd").write_text("SET MILESTONYR / '2010' '2012' '2016' /;")
    (ref / "case.run").write_text("$   BATINCLUDE initmty.mod\n$BATINCLUDE base.dd\nSET MILESTONYR /2010,2011,2016/;\n")
    d = run_folder.main(str(out), str(ref), str(tmp_path / "new2"))
    assert "SET MILESTONYR /2010,2011,2016/;" in (d / "new2.run").read_text()


def test_run_folder_no_new_technology_in_the_base_year(tmp_path):
    """With the start year moved to 2019, the SubRES technologies (NCAP_START 2011...) could be built in the base
    year itself, as the published model's (START 2011 after the base year 2010) could not: the first v5 solve made
    936 base-year investments, 28 %-efficient LPG stoves among them. The run folder bounds their new capacity at 0 in
    the start year (base_year.dd, read after output.dd); a case on its own start year gets nothing."""
    from datapipe.veda import run_folder
    out, ref = tmp_path / "out", tmp_path / "ref"
    out.mkdir(); ref.mkdir()
    (out / "output.dd").write_text("PARAMETER\nNCAP_START ' '/\n'DE'.'C_LPG01' 2011\n'DE'.'C_NEW' 2025\n"
                                   "'FR'.'E_PV' 2019\n'DE'.'MINBIOWOO' 2010\n/;\nNCAP_COST ' '/\n"
                                   "'DE'.'2011'.'C_LPG01'.'EUR10' 1\n'FR'.'2019'.'E_PV'.'EUR10' 900\n"
                                   "'DE'.'2025'.'C_NEW'.'EUR10' 1\n/;\n")
    (out / "milestonyr.dd").write_text("SET MILESTONYR / '2019' '2020' /;")
    (ref / "case.run").write_text("$   BATINCLUDE initmty.mod\r\n$BATINCLUDE base.dd\r\n$BATINCLUDE x.dd\r\n"
                                  "SET MILESTONYR /2010,2012/;\r\n")
    d = run_folder.main(str(out), str(ref), str(tmp_path / "new"))
    run = (d / "new.run").open(newline="").read().split("\r\n")
    assert run[1:3] == ["$BATINCLUDE output.dd", "$BATINCLUDE base_year.dd"]
    bnd = (d / "base_year.dd").read_text()
    assert "'DE'.'2019'.'C_LPG01'.'UP' 0" in bnd and "'FR'.'2019'.'E_PV'.'UP' 0" in bnd and "C_NEW" not in bnd
    # a process without an investment cost is no stock (biomass supply): left free, else it cannot run in 2019
    assert "MINBIOWOO" not in bnd
    # investments fixed before the start year are past investments (TIMES drops bounds before the horizon): the
    # published pumped storage is an investment fixed in 2010
    (out / "output.dd").write_text("PARAMETER\nNCAP_START ' '/\n'DE'.'C_LPG01' 2011\n/;\nNCAP_BND ' '/\n"
                                   "'DE'.'2010'.'P_PS' 'FX' 6.9\n'DE'.'2010'.'P_PS'.'FX' 6.9\n'AT'.'2010'.'B_TR'.'LO' 5\n"
                                   "'AT'.'2010'.'B_TR'.'UP' 9\n'FR'.'2025'.'E_N'.'FX' 1.6\n'FR'.'2015'.'E_Z'.'FX' 0\n/;\n"
                                   "NCAP_PASTI ' '/\n'AT'.'2010'.'B_TR' 2\n/;\n")
    d = run_folder.main(str(out), str(ref), str(tmp_path / "past"))
    past = (d / "base_year.dd").read_text().split("NCAP_PASTI ' '/")[1]
    assert "'DE'.'2010'.'P_PS' 6.9" in past and "'AT'.'2010'.'B_TR' 7.0" in past
    assert "E_N" not in past and "E_Z" not in past
    (out / "milestonyr.dd").write_text("SET MILESTONYR / '2010' '2012' /;")
    d = run_folder.main(str(out), str(ref), str(tmp_path / "same"))
    assert not (d / "base_year.dd").exists() and "base_year" not in (d / "same.run").read_text()


def test_sup_builder_reproduces_the_template():
    """VT_EUReg_SUP's coal-mining, coke-oven and pipeline inputs, rebuilt from the template's own Eurostat dump
    (2010-2014), are its published values: the builder's logic is the template's (phase 1, step 1)."""
    import csv
    from datapipe.build import sup
    rows = list(csv.reader(open(sup.TEMPLATE / "VEDA_Tables.csv")))
    b, yrs = sup.old_dump(), range(2010, 2015)
    regions = lambda row, first: [c for c in rows[row][first:] if c]

    def check(header_row, first, last, key, region_from, built, default_col=None, template_bug=()):
        head = rows[header_row]
        for r in rows[first:last]:
            k = key(r)
            if k not in built.index:
                continue
            for j in range(region_from, len(head)):
                c, v = head[j], r[j] if j < len(r) else ""
                if c in built.columns and v != "" and c not in template_bug:
                    assert abs(float(v) - built.at[k, c]) <= 1e-9 * max(1, abs(float(v))), (k, c, v, built.at[k, c])
            if default_col is not None and r[default_col] and not template_bug:
                assert abs(float(r[default_col]) - built.at[k, "ALL"]) <= 1e-12, (k, r[default_col], built.at[k, "ALL"])

    # SPRICOH100: Comm-IN, the default ("2010"), the regions; SPRIGAS100 (oil and gas extraction) further down
    check(3, 4, 10, lambda r: r[3], 5, sup.coal_mining(b, yrs, regions(3, 5)), default_col=4)
    check(3, 12, 18, lambda r: r[3], 5, sup.oil_gas_extraction(b, yrs, regions(3, 5)), default_col=4)
    # SSCDCOKE00: INPUT rows keyed by Comm-IN-A, the Share-O row by its attribute
    check(38, 39, 46, lambda r: r[2] or r[6], 8, sup.coke_ovens(b, yrs))
    # SPIPGAS100 / SPIPOIL100, with the default over the template's 18 regions. The template's LT and LV (and so
    # its default) divide by Moldova's oil and gas supply: its MATCH without exact match meets the unsorted
    # "\\I:MD" column of the pivot (a template bug, docs/data/phase1.md); the builder divides by their own
    pipes = sup.pipelines(b, yrs, regions(61, 6))
    check(61, 62, 70, lambda r: r[4], 6, pipes, default_col=5, template_bug=("LT", "LV"))
    lt = b[(b.country == "LT") & b.year.between(2010, 2014)]
    own = lt[lt.sector.isin(["Primary production", "Imports"]) & lt["product"].isin(["3000", "4000"])]
    own = own.groupby(["sector", "product"]).PJ.mean().sum()
    gas = lt[(lt.sector == "Consumption in Pipeline transport") & (lt["product"] == "4000")].PJ.mean()
    assert abs(pipes.at["SUPGAS", "LT"] - gas / own) < 1e-12


def test_sup_nrg_bal_c_mapping(tmp_path):
    """nrg_bal_c's codes become the template's sectors and product groups (gas: natural and manufactured; solid
    fuels: coal, peat, oil shale), in PJ; countries without coke ovens get no coke-oven column."""
    from datapipe.build import sup
    rows = [("PPRD", "C0000X0350-0370", "PL", "2019", 2000.0), ("PPRD", "P1000", "PL", "2019", 100.0),
            ("NRG_CM_E", "G3000", "PL", "2019", 30.0), ("NRG_CM_E", "C0350-0370", "PL", "2019", 12.0),
            ("NRG_CO_E", "G3000", "PL", "2019", 50.0), ("TO_CO", "TOTAL", "PL", "2019", 500.0),
            ("TO_CO", "C0000X0350-0370", "PL", "2019", 400.0), ("NRG_CO_E", "E7000", "DK", "2019", 1.0),
            ("NRG_BF_E", "G3000", "PL", "2019", 9.0)]
    path = tmp_path / "nrg_bal_c.parquet"
    pd.DataFrame(rows, columns=["nrg_bal", "siec", "geo", "time", "value"]).to_parquet(path)
    b = sup.nrg_bal_c(path)
    assert set(b["sector"]) == {"Primary production", "Consumption in Coal Mines", "Consumption in Coke Ovens",
                                "Transformation output from Coke Ovens"}
    yrs = range(2019, 2020)
    coal = sup.coal_mining(b, yrs)
    assert abs(coal.at["SUPGAS", "PL"] - 0.042 / 2.1) < 1e-12           # (30 + 12) TJ / (2000 + 100) TJ
    coke = sup.coke_ovens(b, yrs)
    assert list(coke.columns) == ["PL"] and coke.at["Share-O", "PL"] == 0.8 and coke.at["SUPGAS", "PL"] == 0.1


def test_vedatable_read_switch_off_and_write(tmp_path):
    """A template's table read from its CSV sheet; the builder's replacement switches the template's off (tag
    emptied) and lands in a Builder sheet of the overlay, which assemble lays over the source tree."""
    from datapipe.build import vedatable
    src, ovl = tmp_path / "veda", tmp_path / "v5"
    book = src / "VT_X"
    book.mkdir(parents=True)
    (book / "Tables.csv").write_text(",,\n,~FI_T: INPUT,,\n,TechName,AT,BE\n,P1,0.5,\n,P2,1,2\n,,,\n,note,,\n"
                                     ",,,\n,~FI_T: INPUT,,\n,TechName,AT,\n,P3,1,\n")
    (book / "_workbook.json").write_text(json.dumps({"file": "VT_X.xlsx", "sheets": [{"title": "Tables", "csv": "Tables.csv"}]}))
    t = vedatable.read(book / "Tables.csv", "~FI_T: INPUT")
    assert list(t.columns) == ["TechName", "AT", "BE"] and t["TechName"].tolist() == ["P1", "P2"]
    new = pd.DataFrame({"TechName": ["P1"], "AT": [0.25], "BE": [float("nan")]})
    # two tables with the same tag, both switched off (emptying the first renumbers the second)
    vedatable.write("VT_X", [("Tables.csv", "~FI_T: INPUT", 0), ("Tables.csv", "~FI_T: INPUT", 1)],
                    [("~FI_T: INPUT", new)], source=src, target=ovl)
    off = (ovl / "VT_X" / "Tables.csv").read_text()
    assert "~FI_T" not in off and "P2" in off and "P3" in off  # the template's tables no longer tagged
    built = vedatable.read(ovl / "VT_X" / "Builder.csv", "~FI_T: INPUT")
    assert built.at[0, "AT"] == "0.25" and built.at[0, "BE"] == ""
    full = vedatable.assemble(tmp_path / "full", source=src, overlay=ovl)
    sheets = json.loads((full / "VT_X" / "_workbook.json").read_text())["sheets"]
    assert [s["csv"] for s in sheets] == ["Tables.csv", "Builder.csv"]


def test_sup_refinery_bounds_reproduce_the_template():
    """SSCDRFLX00's UP and LO output shares: per commodity, MIN(sum of its products' max/min shares, 1), and the
    UP default the mean of the countries, as the template's "Flexible Refinery" sheet."""
    from pathlib import Path
    from datapipe.build import sup, vedatable
    mx, mn, com = sup.template_refinery_shares()
    t = vedatable.read(sup.TEMPLATE / "Flexible_Refinery.csv", "~FI_T: Share-O")
    up, lo = sup.refinery_bounds(mx, mn, com, default_regions=list(t.columns[9:38]))     # its AVERAGE(J:AL)
    n = 0
    for _, r in t.iterrows():
        c = r["Comm-OUT"]
        if c not in up.index:
            continue
        assert abs(float(r["UP"]) - up.at[c, "ALL"]) < 1e-12
        for col, v in r.items():
            if v == "" or col in ("UP", "FX") or col.startswith("\\") or not col[:2].isalpha() or col in t.columns[:9]:
                continue
            region, bound = (col[:-3], lo) if col.endswith("~LO") else (col, up)
            if region in bound.columns and region.isupper() and len(region) == 2:
                assert abs(float(v) - bound.at[c, region]) < 1e-12, (c, col, v, bound.at[c, region])
                n += 1
    assert n > 500                       # the UP and LO region cells of the 9 commodities


def test_elc_district_heat_reproduces_the_template():
    """EEHP_DistHeating's EFF, heat output (ACT_BND LO, typed with two decimals) and fuel shares (Share-I~UP),
    rebuilt from the template's own dump (2010-2014), are its published values; the EFF default their mean."""
    from datapipe.build import elc, vedatable
    b, yrs = elc.old_dump(), range(2010, 2015)
    t = vedatable.read(elc.TEMPLATE / "Dist_Heat.csv", "~FI_T: Share-I~UP")
    regs = [c for c in t.columns[8:] if len(c) == 2]
    eff, out, sh = elc.efficiency(b, yrs), elc.heat_output(b, yrs), elc.shares(b, yrs)
    n = 0
    for _, r in t.iterrows():
        for c in regs:
            v = r[c]
            if v == "":
                continue
            if r["Attribute"] == "EFF":
                got, tol = eff[c], 1e-9
            elif r["Attribute"] == "ACT_BND":
                got, tol = out.at[int(r["Year"]), c], 0.0051
            elif r["Comm-IN"] and r["Year"] and int(r["Year"]) <= 2014:
                got, tol = sh[r["Comm-IN"]].at[int(r["Year"]), c], 1e-9
            else:
                continue
            assert abs(float(v) - got) <= tol * max(1, abs(float(v))), (r["Attribute"], r["Comm-IN"], r["Year"], c, v, got)
            n += 1
    assert n > 1000
    assert abs(float(t.at[0, "2010"]) - eff.reindex(regs).mean()) < 1e-12


def test_jrc_idees_sheet_reader(tmp_path):
    """A JRC-IDEES sheet: years from its first row, labels in the first column, JRC's code in the "Code" column;
    rows without numbers skipped."""
    from datapipe import jrc_idees
    raw = tmp_path / "raw" / "AT"
    raw.mkdir(parents=True)
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "AGR_fec"
    ws.append(["AT - Agriculture", 2018, 2019, "Code"])
    ws.append([None, None, None, None])
    ws.append(["Lighting", 14.0, 15.0, "FEC.ktoe.ktoe.AT.AGR.AGR.LIGHT.GENERIC.ELEC"])
    ws.append(["Low enthalpy heat", 90.0, 95.0, None])
    wb.save(raw / "JRC-IDEES-2023_Tertiary_AT.xlsx")
    d = jrc_idees.read("Tertiary", raw=tmp_path / "raw")
    assert len(d) == 4 and set(d["year"]) == {2018, 2019}
    light = d[(d["label"] == "Lighting") & (d["year"] == 2019)].iloc[0]
    assert light["value"] == 15.0 and light["code"].endswith("LIGHT.GENERIC.ELEC") and light["country"] == "AT"


def test_agr_builder_reproduces_the_template():
    """VT_EUReg_AGR's demand, end-use shares (typed shares / their sum × 0.999) and fuel splits of low enthalpy heat
    and specific heat uses (from its IDEES sheet, with the two hand-typed diesel fixes) are its published values."""
    from datapipe.build import agr, vedatable
    demand, typed, fuels = agr.template_inputs()
    shares = typed / typed.sum() * 0.999
    t1, t2 = agr._fill_tables(demand, shares, agr.fuel_shares(fuels, shares))
    for built, nth in ((t1, 0), (t2, 1)):
        pub = vedatable.read(agr.TEMPLATE / "AGR.csv", "~FI_T: FLO_SHAR~LO", nth)
        n = 0
        for col in [c for c in pub.columns if len(c) == 2 and c.isupper()]:
            for i in pub.index:
                v, got = pub.at[i, col], built.at[i, col]
                if v == "":
                    continue
                assert abs(float(v) - float(got)) <= 1e-9 * max(1, abs(float(v))), (nth, i, col, v, got)
                n += 1
        assert n > 300


@pytest.mark.skipif(shutil.which("soffice") is None, reason="LibreOffice not installed")
def test_evaluate_recomputes_veda_tables_with_overrides(tmp_path):
    """A template's Veda-table formulas recalculated by LibreOffice: the stored results without overrides, new
    results after an input cell is overwritten, also through OFFSET (the RSD template's dwelling stocks: pycel left
    them empty on a copy without stored results, and OFFSET(...)*x as #VALUE!); written back at the same positions of
    the sheet's CSV."""
    from datapipe.build import evaluate
    book = tmp_path / "VT_X.xlsx"
    wb = openpyxl.Workbook()
    inp = wb.active
    inp.title = "Input"
    inp["A1"], inp["A2"] = 2.0, 3.0
    t = wb.create_sheet("T")
    t["B2"] = "~FI_T: EFF"
    t["B3"], t["C3"] = "TechName", "AT"
    inp["B1"] = "=A1*A2"                            # an intermediate formula, as the RSD template's chains
    t["B4"], t["C4"] = "P1", "=Input!B1"
    inp["C1"], inp["C2"] = "AT", "=A1+1"            # an OFFSET target that is itself a formula
    t["B5"], t["C5"] = "P2", "=OFFSET(Input!$C$1,MATCH(\"AT\",Input!$C$1:$C$1,0),0)*2"
    wb.save(book)
    # stored results, as Excel would have saved them (openpyxl writes none)
    from openpyxl import load_workbook
    assert evaluate.table_cells(book) == {"T": ["C4", "C5"]}
    values, failed = evaluate.recompute(book)
    assert values[("T", "C4")] == 6.0 and values[("T", "C5")] == 6.0 and not failed
    values, _ = evaluate.recompute(book, {("Input", "A1"): 10.0})
    assert values[("T", "C4")] == 30.0              # through the intermediate formula
    assert values[("T", "C5")] == 22.0              # through OFFSET
    src = tmp_path / "veda" / "VT_X"
    src.mkdir(parents=True)
    (src / "T.csv").write_text(",,\n,~FI_T: EFF,\n,TechName,AT\n,P1,6.0\n")
    (src / "_workbook.json").write_text(json.dumps({"file": "VT_X.xlsx", "sheets": [{"title": "T", "csv": "T.csv"}]}))
    evaluate.write_sheets("VT_X.xlsx", values, source=tmp_path / "veda", target=tmp_path / "v5")
    rows = (tmp_path / "v5" / "VT_X" / "T.csv").read_text().splitlines()
    assert rows[3] in (",P1,30", ",P1,30.0")


def test_rsd_inputs_all_mapped():
    """Every numeric JRC-IDEES input cell of VT_EUReg_RSD (69 per EU country: RES_hh_num/fec/tes of space heating,
    final and useful energy of the other end uses, lighting and appliances) gets a 2023 value: no label unmapped."""
    import pytest
    from datapipe.build import rsd
    if not (rsd.ROOT / "data" / "sources" / "jrc_idees" / "residential.parquet").exists():
        pytest.skip("JRC-IDEES 2023 not read (snakemake data)")
    o = rsd.idees_overrides(2019)
    assert len(o) == 27 * 69
    # the dwelling stock (6 construction periods) and the degree days (normal, actual) of each EU country (B4)
    s = rsd.stock_overrides(2019)
    assert sum(k[0] == "Dwelling stock" for k in s) == 27 * 6 and sum(k[0] == "HDD-by Country" for k in s) == 27 * 2
    assert 1.05 < s[("Dwelling stock", "E5")] / 858.822929 < 1.2      # AT: households +11 % from 2008 to 2019
    # the heat-pump stock (EHPA, "stock 2010") grown by JRC-IDEES's heat-pump-heated dwellings: AT ground/water
    h = rsd.heat_pump_overrides(2019)
    assert len(h) >= 16 * 6 and h[("HP-Stock", "E18")] > 69213


def test_com_inputs_all_mapped_and_consistent():
    """Every numeric JRC-IDEES input cell of VT_EUReg_COM gets a 2023 value (56 per EU country in IDEES: final and
    useful energy by end use and fuel; 13 in IDEES(ELC): specific electricity and stocks), and each end use's fuels
    add up to its total (the 2015 fuels map to the 2023 systems without loss or double counting)."""
    from datapipe.build import com
    if not (com.ROOT / "data" / "sources" / "jrc_idees" / "tertiary.parquet").exists():
        pytest.skip("JRC-IDEES 2023 not read (snakemake data)")
    o = com.overrides(2019)
    assert len(o) == 27 * (56 + 13)
    # the stocks, not the penetration rates that share their code depth (NUM.number_per_capita...): AT 2019
    ix = com.index_2023(2019)
    assert 1000 < ix[("STOCK", "AT", "IT")] < 10000 and 100 < ix[("STOCK", "AT", "CR")] < 1000
    assert 10 < ix[("STOCK", "AT", "VE")] < 500 and 100 < ix[("STOCK", "AT", "SL")] < 10000
    blocks = ((5, range(6, 10)), (10, range(11, 13)), (13, range(14, 22)), (22, range(23, 31)),
              (39, range(40, 44)), (44, range(45, 47)), (47, range(48, 56)), (56, range(57, 65)))
    for col in "EFGHIJKLMNOPQRSTUVWXYZ":
        for total, rows in blocks:
            t = o.get(("IDEES", f"{col}{total}"))
            if t is not None:
                s = sum(o.get(("IDEES", f"{col}{r}"), 0.0) for r in rows)
                assert abs(s - t) <= 1e-6 * max(1.0, t), (col, total, t, s)


def test_ind_balance_mapped_in_the_old_convention():
    """Every row of VT_EUReg_IND's 2010 Eurostat balance has its indicator and product in the 2019 codes, and the
    blast furnaces are converted back to the old convention the formulas expect: rebuilt from nrg_bal_c for 2010, the
    EU+ iron and steel total and the blast furnaces' coke input are within 2 % of the template's (in the new
    convention, iron and steel is 45 % lower: the furnaces' coke and coal count as transformation input)."""
    from datapipe.build import ind
    if not ind.BOOK.exists() or not (ind.ROOT / "data" / "sources" / "eurostat" / "nrg_bal_c.parquet").exists():
        pytest.skip("template or nrg_bal_c not available")
    stored = openpyxl.load_workbook(ind.BOOK, data_only=True)
    ws = stored[ind.BALANCE]
    for r in range(7, ws.max_row + 1):
        if ws.cell(r, 3).value:
            assert ind._code(ws.cell(r, 3).value) in ind.INDIC and ind._code(ws.cell(r, 4).value) in ind.PRODUCT, r
    o = ind.overrides(2010)
    for indic in ("B_101805", "B_101006"):
        old = new = 0.0
        for (sheet, cell), v in o.items():
            r = ws[cell].row
            if sheet == ind.BALANCE and ind._code(ws.cell(r, 3).value) == indic and isinstance(ws[cell].value, (int, float)):
                old += ws[cell].value
                new += v
        assert abs(new - old) <= 0.02 * old, (indic, old, new)


def test_tra_parameters_close_on_jrc_idees():
    """The road transport parameters (stock x mileage / efficiency, x occupancy) give back JRC-IDEES 2023's energy and
    passenger-/tonne-km of 2019 for each EU country, once spread over the template's size classes (a guard against
    unit slips; the EU aggregate once counted as a 28th country doubled the road energy)."""
    from datapipe.build import tra
    if not tra.SOURCE.exists():
        pytest.skip("JRC-IDEES 2023 not read (snakemake data)")
    b, d = tra.build(2019), tra.idees(2019)
    assert 10000 < d["TJ"].sum() / 1000 < 13000                     # EU-27 road energy, PJ
    energy, demand = {}, {}
    for n, vals in b["stock"].items():
        for c, s in vals.items():
            af, eff, occ = (b[k].get(n, {}).get(c) for k in ("af", "eff", "actflo"))
            if s and af and eff:
                energy[c] = energy.get(c, 0.0) + s * af / eff
            if s and af and occ:
                demand[c] = demand.get(c, 0.0) + s * af * occ / 1000
    # no zero occupancy, mileage or efficiency written (TIMES stopped on BG's zero PRC_ACTFLO of CNG vans)
    for kind in ("actflo", "af", "eff"):
        assert all(v is None or v > 0 for vals in b[kind].values() for v in vals.values()), kind
    for c in ("AT", "DE", "FR", "PL", "SE"):
        assert abs(energy[c] - d.loc[c, "TJ"].sum()) <= 1e-6 * energy[c], c
        assert abs(demand[c] - sum(v[c] for v in b["demand"].values() if c in v)) <= 1e-6 * demand[c], c


def test_settings_base_year_2019():
    """The updated model's SysSettings: start year 2019 and the milestones of D10 and D12 (2019, 2023, 2025, 2030 ...;
    no 2020) as a ~Milestoneyears list made active, the template's own lists left in place; the calibration years held
    to their statistics, 2025 to 2024's (docs/data/phase1.md section 126)."""
    import csv
    from datapipe.build import settings
    rows = settings.time_periods(list(csv.reader(open(settings.SOURCE / "TimePeriods.csv", newline=""))))
    flat = [(i, j, v) for i, r in enumerate(rows) for j, v in enumerate(r)]
    at = lambda tag: next((i, j) for i, j, v in flat if v.strip().lower() == tag)
    i, j = at("~startyear")
    assert rows[i + 1][j] == "2019"
    i, j = at("~activepdef")
    assert rows[i + 1][j] == settings.NAME
    i, j = at("~milestoneyears")
    col = rows[i + 1].index(settings.NAME)
    assert [int(r[col]) for r in rows[i + 2:] if len(r) > col and r[col]] == settings.MILESTONES
    assert "msy10_2060" in rows[i + 1]
    assert settings.MILESTONES[:3] == [2019, 2023, 2025] and 2020 not in settings.MILESTONES
    assert settings.CALIBRATION == {2019: 2019, 2023: 2023, 2025: 2024}
    assert set(settings.CALIBRATION) <= set(settings.MILESTONES)


def test_uc_slack_has_a_price():
    """Veda's UC slack (IMPDUCZ) had no ACT_COST in the published settings, so every user constraint of the first v5
    solves was violated for free (CO2 targets, car CO2 standard, refinery limits...): the v5 settings price it as the
    energy dummy, once."""
    import csv
    from datapipe.build import settings
    rows = list(csv.reader(open(settings.SOURCE / "Interpolation_etc.csv", newline="")))
    once = settings.dummy_costs(rows)
    assert settings.dummy_costs(once) == once
    cost = {r[5]: float(r[4]) for r in once if len(r) > 5 and r[2] == "ACTCOST"}
    assert cost["IMPDUCZ"] == cost["IMPMATZ"] == 2222 and cost["IMPDEMZ"] == 5555
    written = list(csv.reader(open(settings.TARGET / "Interpolation_etc.csv", newline="")))
    assert written == once


def test_overlay_values_are_plain_numbers():
    """No cell of the updated model's CSVs holds a numpy repr ("np.float64(0.40)"): TIMES could not read the demand
    projection written that way (the v5 smoke test of 30 Nov 2026 stopped on output.dd)."""
    from pathlib import Path
    root = Path(__file__).resolve().parents[1] / "model" / "v5"
    bad = [str(f) for f in root.rglob("*.csv") if "np.float" in f.read_text() or "np.int" in f.read_text()]
    assert not bad, bad


def test_prices_history_without_arbitrage():
    """The re-dated price rows (2019, 2020, 2023, 2025 from the World Bank's real prices) keep every export price below
    its import price, country by country: the base year once took 2010's import prices and later exports, and the
    v5 smoke test imported and re-exported oil products at a profit."""
    import csv
    from datapipe.build import prices
    if not prices.CMO.exists():
        pytest.skip("World Bank prices not read (snakemake data)")
    rows = list(csv.reader(open(prices.SOURCE / "INPUTtoVEDA_importprice_TR.csv", newline="")))
    out, n = prices.rewrite(rows, prices.index())
    assert n >= 40
    head, cost = None, {}
    for r in out:
        if "Attribute" in r and "Year" in r:
            head = r
            continue
        if head and len(r) >= len(head):
            row = dict(zip(head, r))
            if row.get("Attribute") == "COST" and row.get("Year", "").isdigit():
                for c, v in row.items():
                    if len(c) == 2 and c.isupper() and v:
                        cost[(row["Pset_PN"], int(row["Year"]), c)] = float(v)
    years = {y for _, y, _ in cost}
    assert {2019, 2020, 2023, 2025} <= years and not {2010, 2015} & years
    for (p, y, c), v in cost.items():
        if p.startswith("EXP") and ("IMP" + p[3:], y, c) in cost:
            assert v <= cost[("IMP" + p[3:], y, c)] + 1e-9, (p, y, c)


def test_powerplants_vintages():
    """The existing fleet's past investments from JRC-IDEES 2023: every EU-27 EEPP/ECHP row of the template written,
    the 2018 vintage made 2019, and the vintages adding up to the capacity of 2000 plus the new capacity of 2001-19
    (EU-27 wind onshore and solar PV of 2019 in the right range)."""
    import csv
    from datapipe.build import powerplants
    if not powerplants.POWERGEN.exists():
        pytest.skip("JRC-IDEES 2023 PowerGen not read (snakemake data)")
    caps = powerplants.capacities()
    v = powerplants.pasti(caps)
    rows = list(csv.reader(open(powerplants.SOURCE / "ELE_VEDA.csv", newline="")))
    out, n = powerplants.rewrite(rows, "ElecOnly", v)
    assert n >= 27 * 14 and any("2019" in r for r in out[:3]) and not any("2018" in r[:12] for r in out[:3])
    g = caps.xs(("DE", "ElecOnly", "EEPP_naturalgas_CCGT"))
    total = g["CapNet"].get(2000, 0.0) + g["CapNewNet"].reindex(range(2001, 2020)).fillna(0).sum()
    assert abs(v.loc[("DE", "ElecOnly", "EEPP_naturalgas_CCGT")].sum() - total) < 1e-9
    net = caps.xs(2019, level="year")["CapNet"].groupby(level="process").sum()
    assert 140 < net["EEPP_windON"] < 175 and 90 < net["EEPP_PV"] < 140
    # the fleet's calibration (Other_charact: AFA, EFF, CHPR of 2010) moves to the base year: before the horizon it
    # lost to SubRES's year-less defaults (CHPR 1.2 for every CHP plant in the first v5 solves)
    import csv
    rows = list(csv.reader(open(powerplants.SOURCE / powerplants.CHARACT)))
    out, n = powerplants.calibration_year(rows)
    assert n == 30 and not any(len(r) > 5 and r[5] == "2010" for r in out)
    # the availabilities are upper bounds: fixed at 2010's capacity factors they forced the CHP plants' heat, and the
    # heat calibration of 2019-2023 made the model infeasible
    assert not any(len(r) > 5 and r[1] == "AFA" and r[2] == "FX" for r in out)
    assert [r[6:] for r in out] == [r[6:] for r in rows]


def test_com_non_eu_columns_kept_and_capacity_factors_positive():
    """The tertiary template recalculated with JRC-IDEES (EU-27) keeps the other countries' published values (their
    formulas use EU averages: Iceland's cooking PRC_CAPACT had turned negative and the full v5 model infeasible), and
    no capacity-to-activity factor of the written overlay is negative."""
    import csv
    root = Path(__file__).resolve().parents[1] / "model"
    rows = {t: list(csv.reader(open(root / t / "VT_EUReg_COM_V2p0" / "TechCook-COM.csv"))) for t in ("veda", "v5")}
    i = next(k for k, r in enumerate(rows["veda"]) if any("PRC_CAPACT" in x for x in r))
    head = rows["veda"][i + 1]
    for c in ("IS", "NO", "CH", "UK"):
        if c in head:
            j = head.index(c)
            for a, b in zip(rows["veda"][i + 2:i + 30], rows["v5"][i + 2:i + 30]):
                if len(a) > j and a[j]:
                    assert float(a[j]) == float(b[j]), (c, a[2])
    for r in rows["v5"][i + 2:i + 30]:
        for x in r[5:]:
            try:
                assert float(x) >= 0, r[2]
            except ValueError:
                pass


def test_cooling_capacity_from_cooled_households():
    """The residential air conditioners (datapipe.build.cooling): the template gave every dwelling one, so the
    availability that reproduced the base year was 2-5 full-load hours in the cold countries, and SubRES_30's UPD gave
    it to the new coolers too (the v5 BAU left 14 PJ a year of cooling unmet, C7). The rebuilt capacity carries the
    same useful cooling, at a plausible number of hours, in TechCool-RES, the UPD row and the heat pumps' AFC alike;
    the builder reads only the published template, so a second run writes the same."""
    import csv
    from datapipe.build import cooling
    tech = cooling._read(cooling.VEDA / cooling.TECH)
    assert [float(tech[r][43]) for r in cooling.KW] == list(cooling.KW.values())   # column AR: kW per dwelling
    t = cooling.table()
    eu = [c for c in t.index if c not in ("CH", "UK", "NO", "IS", "AL", "BA", "ME", "MK", "RS", "KS")]
    assert len(eu) == 27
    on = t[t["useful"] > 0]
    assert (abs(on["capacity_new"] * on["afa_new"] * cooling.PJ_PER_GW - on["useful"]) < 1e-9 * on["useful"]).all()
    assert (on.loc[[c for c in eu if c in on.index], "hours"].between(20, 5000)).all()
    for c in ("PL", "RO", "HU", "FI", "UK"):
        assert t.at[c, "hours"] > 100 and t.at[c, "afa_new"] > 20 * t.at[c, "afa"], c
    assert t.at["RS", "afa_new"] == t.at["RS", "afa"]                   # the western Balkans kept
    v5 = cooling._read(cooling.V5 / cooling.TECH)
    upd = cooling._read(cooling.V5 / cooling.UPD)
    afc_old, afc_new = cooling._read(cooling.VEDA / cooling.AFC), cooling._read(cooling.V5 / cooling.AFC)
    col, ucol, acol = (cooling._columns(x) for x in (v5[2], upd[2], afc_new[11]))
    for c in ("RO", "UK", "DE"):
        assert float(v5[cooling.AFA_ROWS[0]][col[c]]) == float(upd[3][ucol[c]]) == t.at[c, "afa_new"]
        assert abs(sum(float(v5[r][col[c]]) for r in cooling.KW) - t.at[c, "capacity_new"]) < 1e-9
        f = t.at[c, "afa_new"] / float(cooling._read(cooling.VEDA / cooling.UPD)[3][ucol[c]])
        assert abs(float(afc_new[12][acol[c]]) - f * float(afc_old[12][acol[c]])) < 1e-12
    assert afc_new[12][acol["RS"]] == afc_old[12][acol["RS"]]
    assert cooling.table().equals(t)


def test_new_vehicles_have_the_capacity_unit():
    """The base-year battery-electric cars, buses and vans that tra.py adds had no CAP2ACT in the mileage table
    (`~FI_T: AF`, thousand vehicles -> billion vkm: 0.001), so TIMES took 1: each car could drive 1,000 times its
    mileage, and the first v5 solve ran 2019's cars on 27,000 Spanish BEVs (150 billion vkm). Every vehicle row of
    the written AF tables has the table's CAP2ACT."""
    import csv
    rows = list(csv.reader(open(Path(__file__).resolve().parents[1] / "model" / "v5" / "VT_EUReg_TRA_V2p0" / "Builder.csv")))
    checked = 0
    for i, r in enumerate(rows):
        if r and r[0].strip() == "~FI_T: AF":
            head = rows[i + 1]
            assert "CAP2ACT" in head
            j, k = head.index("CAP2ACT"), head.index("TechName")
            for row in rows[i + 2:]:
                if not row or not any(row):
                    break
                if row[0].startswith("\\I:"):
                    continue
                assert row[j] == "0.001", row[k]
                checked += 1
    assert checked > 40
    names = {r[1] for r in rows if len(r) > 1}
    assert {"TRA_Car_Bev", "TRA_Bus_Bev_Urb"} <= names


def test_validate_carrier_summary_counts_cells_within_tolerance():
    """The phase-1 gate's table: by sector and carrier, and the share of (country, sector, carrier) cells above 1 TWh
    within 5 % of Eurostat."""
    rows = pd.DataFrame([
        ("AT", 2019, "Residential", "Natural gas", 20.0, 20.5), ("BE", 2019, "Residential", "Natural gas", 30.0, 40.0),
        ("AT", 2019, "Residential", "Coal", 0.1, 0.2),
    ], columns=["region", "year", "sector", "carrier", "model_twh", "eurostat_twh"])
    text = validate.carrier_summary(rows)
    assert "| Residential | Natural gas | 50 | 60 | 0.83 |" in text
    assert "1 of 2 (country, sector, carrier) cells above 1 TWh within 5%" in text
    assert set(validate.SECTORS["Transport"]) == {"FC_TRA_E", "INTAVI", "INTMARB"}


def test_diagnose_reads_dummies_slack_and_base_year(tmp_path):
    """datapipe.diagnose: dummy imports by commodity, UC slack by constraint and side, the first period's new capacity
    and dumped energy, from a results table (Malta's region read back from the names table's "Mt")."""
    from datapipe import diagnose
    rows = [("VAR_FOut", "R_ES-DH-SPCOOL", "IMPNRGZ", "2030", "RO", 3.0), ("VAR_FOut", "TBUNK", "IMPDEMZ", "2019", "Mt", 2.0),
            ("VAR_FOut", "UC_CO2_CARS-", "IMPDUCZ", "2019", "AT", 5.0), ("VAR_FOut", "UC_X_", "IMPDUCZ", "2020", "BE", 1.0),
            ("VAR_Ncap", "-", "C_ES-CK-HR_LPG01", "2019", "DE", 281.0), ("VAR_Ncap", "-", "C_ES-CK-HR_LPG01", "2020", "DE", 9.0),
            ("EQ_Combal", "COMBIO", "-", "2019", "DE", 98.0), ("Cost_NPV", "-", "IMPNRGZ", "-", "RO", 7.0),
            ("EQ_Combal", "RSDBIO", "-", "2023", "FR", 27.5), ("EQ_Combal", "RSDBIO", "-", "2025", "FR", 64.5),
            ("EQ_Combal", "ELCHIG", "-", "2023", "DE", 400.0)]
    r = pd.DataFrame(rows, columns=["attribute", "commodity", "process", "period", "region", "value"])
    for c in ("vintage", "timeslice", "uc"):
        r[c] = "-"
    (tmp_path / "case").mkdir()
    r[["attribute", "commodity", "process", "period", "region", "vintage", "timeslice", "uc", "value"]].to_parquet(
        tmp_path / "case" / "results.parquet")
    r = diagnose.load("case", tmp_path)
    d = diagnose.dummies(r)
    assert list(d["commodity"]) == ["R_ES-DH-SPCOOL", "TBUNK"] and d.iloc[1]["regions"] == "MT"
    u = diagnose.uc_slack(r)
    assert list(zip(u["uc"], u["side"])) == [("UC_CO2_CARS", "-"), ("UC_X", "+")]
    b = diagnose.base_year_investments(r)
    assert list(b["prefix"]) == ["C_ES-CK-HR"] and b.iloc[0]["capacity"] == 281.0
    assert diagnose.dumped(r).iloc[0]["commodity"] == "COMBIO"
    assert diagnose.costs(r)["IMPNRGZ"] == 7.0
    # the calibration years' surpluses (a floor on the production of a commodity that may be in surplus, met by
    # throwing the energy away: RSDBIO in the fifty-ninth fast case, 382 PJ in 2025; section 138)
    assert diagnose.later_periods(r) == ["2023", "2025"]
    # by the flows: fuel made and not burnt where the row reads 0 (INDHFO in the sixty-second BAU); the row's slack is not
    # repeated there
    import re
    r2 = pd.concat([r, pd.DataFrame([("VAR_FOut", "INDHFO", "-", "2023", "DE", "-", "-", "-", 216.0), ("VAR_FIn", "INDHFO", "-", "2023", "DE", "-", "-", "-", 25.0),
                                     ("VAR_FOut", "ELCHIG", "-", "2023", "DE", "-", "-", "-", 500.0), ("VAR_FIn", "ELCHIG", "-", "2023", "DE", "-", "-", "-", 470.0),
                                     ("VAR_FOut", "RSDBIO", "-", "2023", "FR", "-", "-", "-", 250.0), ("VAR_FIn", "RSDBIO", "-", "2023", "FR", "-", "-", "-", 222.0)],
                                    columns=r.columns)], ignore_index=True)
    r2[["attribute", "commodity", "process", "period", "region", "vintage", "timeslice", "uc", "value"]].to_parquet(
        tmp_path / "case" / "results.parquet")
    u = diagnose.unburnt(r2, period="2023")
    # (ELCHIG and RSDBIO are not repeated there: their rows show a slack)
    assert list(u["commodity"]) == ["INDHFO"] and u.iloc[0]["total"] == 191.0 and u.iloc[0]["regions"] == "DE"
    text = diagnose.report("case", tmp_path)
    assert "## Produced above consumed in 2023, by the flows" in text and re.search(r"\| INDHFO\s+\|\s+191\.0\s+\|", text)
    d23 = diagnose.dumped(r, period="2023")
    assert list(d23["commodity"]) == ["ELCHIG", "RSDBIO"] and d23.iloc[1]["total"] == 27.5
    assert list(diagnose.dumped(r, period="2025")["commodity"]) == ["RSDBIO"]
    text = diagnose.report("case", tmp_path)
    import re
    assert "## Energy produced and not used in 2023" in text and re.search(r"\| RSDBIO\s+\|\s+64\.5 \|", text)


def test_run_folder_empties_period_ends_of_other_periods(tmp_path):
    """xl2times writes the period ends E of SysSettings' active definition (BAU's: 2060 -> 2066) for every case;
    Veda wrote none for NetZero, which has periods of its own, and TIMES computed its last end (2065). With BAU's E,
    NetZero's horizon ran a year longer and the salvage value was discounted once more (+4.85e-3, phase 0). The run
    folder empties E when its years are not the run's milestones, and keeps it when they are."""
    from datapipe.veda import run_folder
    out, ref = tmp_path / "out", tmp_path / "ref"
    out.mkdir(); ref.mkdir()
    dd = "PARAMETER\nCOST ' '/\n'AT' 1\n/;\nPARAMETER\nE ' '/\n'2010' 2010\n'2012' 2014\n'2060' 2066\n\n/;\nPARAMETER\nX ' '/\n'2060' 1\n/;\n"
    (out / "output.dd").write_text(dd)
    (out / "milestonyr.dd").write_text("SET MILESTONYR / '2010' '2012' '2060' /;")
    (ref / "case.run").write_text("$   BATINCLUDE initmty.mod\n$BATINCLUDE base.dd\nSET MILESTONYR /2010,2011,2060/;\n")
    d = run_folder.main(str(out), str(ref), str(tmp_path / "nz"))
    text = (d / "output.dd").read_text()
    assert "PARAMETER\nE ' '/\n/;" in text and "2066" not in text and "'2060' 1" in text
    (ref / "case.run").write_text("$   BATINCLUDE initmty.mod\n$BATINCLUDE base.dd\nSET MILESTONYR /2010,2012,2060/;\n")
    d = run_folder.main(str(out), str(ref), str(tmp_path / "bau"))
    assert (d / "output.dd").read_text() == dd


def test_dead_yearless_bounds_stay_dead():
    """A bound without a year overridden in the same row by the published base year 2010 never applied; with the
    start year 2019 it would become the 2019 bound (the E85 blender's floor of 0.12 PJ in every region: no base-year
    vehicle burns E85, and the v5 model was infeasible). datapipe.build.legacy gives it the row's 2010 value; other
    attributes (the nuclear AFA) keep Veda's meaning."""
    import csv
    from datapipe.build import legacy
    rows = [["", "TechName", "AFA", "AFA~2010", "BNDACT~LO", "BNDACT~LO~2010", "BNDACT~LO~2030"],
            ["", "BLDGSLE85", "", "", "0.12", "0", "0"], ["", "ENFR_X", "0.7", "0.6", "", "", ""], [""]]
    out, n = legacy.rewrite(rows)
    assert n == 1 and out[1][4] == "0" and out[2][2] == "0.7"
    written = list(csv.reader(open(legacy.V5 / "SubRES_TMPL" / "SubRES_22_TECHS_BIOREFINERIES" / "SUP_Blending.csv")))
    head = next(r for r in written if "BNDACT~LO" in r)
    row = next(r for r in written if "TRAGSLE85" in r)
    assert row[head.index("BNDACT~LO")] == "0"


def test_building_demands_start_from_the_base_year_stock():
    """The dwelling and service-building demands (Scen_NewHouses_and_retrofits) ran from the published 2010 stock to
    2050/2060; with the start year 2019, the demand of 2019 was interpolated above the base-year stock, and as new
    dwellings cannot be built in the base year the third v5 solve imported 2.6 million dummy dwellings (12 M of the
    objective) and 155 PJ of dummy service-building heat. Their 2010 point is now 2019 at the stock."""
    import csv
    from datapipe.build import dwellings
    base = dwellings.stock(dwellings._read(dwellings.STOCK))
    assert abs(base[("BE", "R_SDetH")] - 1686.7679) < 0.01          # the model's 2019 output of RDW_SDETH in Belgium
    rows = list(csv.reader(open(dwellings.V5 / dwellings.PROJ)))
    head = next(r for r in rows if "Attribute" in r and "CSET_CN" in r)
    years = {r[head.index("Year")] for r in rows if len(r) > 4 and r[head.index("Attribute")] == "COM_PROJ"}
    assert "2010" not in years and "2019" in years
    row = next(r for r in rows if len(r) > 4 and r[head.index("CSET_CN")] == "R_SDetH" and r[head.index("Year")] == "2019")
    assert float(row[head.index("BE")]) == base[("BE", "R_SDetH")]
    serv = list(csv.reader(open(dwellings.V5 / dwellings.SERV)))
    old = list(csv.reader(open(dwellings.VEDA / dwellings.SERV)))
    # the 2060 points kept; 2019 at the recalculated stock (test_service_floor_area_demand_on_the_recalculated_stock)
    assert [r[5:] for r in serv if len(r) > 3 and r[3] == "2060"] == [r[5:] for r in old if len(r) > 3 and r[3] == "2060"]
    assert sum(r[3] == "2019" for r in serv) == 6 and not any(r[3] == "2010" for r in serv)


def test_uc_rebase_drops_history_points(tmp_path):
    """model/v5/uc_rebase.csv re-bases UCs calibrated on the published base year's transition: drop_before_start
    removes their right-hand sides of years before the start year (the heat-pump minimum capacity's 2014 stock
    interpolated into 2019 above the base year's stock: 1,822 units of UC slack), drop removes the whole RHS."""
    from datapipe.veda import run_folder
    rules = tmp_path / "rules.csv"
    rules.write_text("uc,action,reason\nUC_MIN,drop_before_start,x\nUC_OLD,drop,y\n")
    dd = tmp_path / "output.dd"
    dd.write_text("PARAMETER\nUC_RHSRTS ' '/\n'AT'.'UC_MIN'.'0'.'ANNUAL'.'LO' 1\n'AT'.'UC_MIN'.'2014'.'ANNUAL'.'LO' 49.9\n"
                  "'AT'.'UC_MIN'.'2020'.'ANNUAL'.'LO' 93.3\n'AT'.'UC_OLD'.'2030'.'ANNUAL'.'UP' 5\n"
                  "'AT'.'UC_KEEP'.'2010'.'ANNUAL'.'UP' 7\n/;\nPARAMETER\nACT_BND ' '/\n'AT'.'2014'.'UC_MIN'.'ANNUAL'.'UP' 1\n/;\n"
                  "PARAMETER\nUC_COMPRD ' '/\n'UC_MIN'.'LHS'.'AT'.'2011'.'TCAR'.'ANNUAL' -0.72\n"
                  "'UC_MIN'.'LHS'.'AT'.'2025'.'TCAR'.'ANNUAL' -0.36\n/;\nPARAMETER\nUC_FLO ' '/\n"
                  "'UC_MIN'.'LHS'.'AT'.'2011'.'P_GAS'.'TCAR'.'ANNUAL' 1\n/;\n")
    log = run_folder.rebase_ucs(dd, 2019, rules)
    text = dd.read_text()
    # a coefficient given before and after the start year loses its history; one given only before it is kept
    assert "-0.72" not in text and "-0.36" in text and "'P_GAS'.'TCAR'.'ANNUAL' 1" in text
    assert len(log) == 3 and "49.9" not in text and "93.3" in text and "'0'.'ANNUAL'.'LO' 1" in text
    assert "UC_OLD" not in text and "UC_KEEP" in text and "'AT'.'2014'.'UC_MIN'.'ANNUAL'.'UP' 1" in text
    rows = list(__import__("csv").DictReader(open(run_folder.UC_REBASE)))
    assert all((r["action"] in ("drop_before_start", "drop", "skip_start_year") or r["action"].startswith("skip_until:"))
               and r["reason"] for r in rows)
    assert all(set(r) == {"uc", "action", "regions", "reason"} for r in rows)


def test_car_size_shares_from_the_base_year_fleet():
    """Scen_UC_TRA's minimum car-km shares by size class (TUC_TRA_Car_Exe/Lom/Sma/Upm, 0.99 x the 2010 mix) bound
    the 2019 fleet from JRC-IDEES (Germany's small cars: 0.395 required, 0.33 in 2019; 335 units of slack in 28
    regions, and 57.7 million cars bought in 2019 when base-year investment was allowed). tra.py writes 0.99 x the
    2019 shares."""
    import csv
    from datapipe.build import tra
    rows = list(csv.reader(open(tra.ROOT / "model" / "v5" / "SuppXLS" / "Scen_UC_TRA" / "TypeUC.csv")))
    head = next(r for r in rows if "UC_N" in r)
    sma = [r for r in rows if len(r) > 3 and r[head.index("UC_N")] == "TUC_TRA_Car_Sma"]
    de = [-float(r[head.index("DE")]) for r in sma]
    assert len(de) == 3 and all(abs(v - de[0]) < 1e-12 for v in de) and 0.25 < de[0] < 0.37
    total = sum(-float(r[head.index("DE")]) for r in rows if len(r) > 3 and r[head.index("UC_N")].startswith("TUC_TRA_Car_")
                and r[head.index("UC_N")][-3:] in tra.SIZES) / 3
    assert 0.95 < total <= 0.99
    assert rows[0:3] == list(csv.reader(open(tra.TYPE_UC)))[0:3]


def test_uc_skip_start_year_lists_the_later_periods(tmp_path):
    """skip_start_year in uc_rebase.csv: the UC applies from the period after the start year (UC_T_EACH listed,
    without the start year) in the regions where it is on: system adequacy and the minimum dispatchable share bound
    the historical fleet of 2019, which the base year gives as stock (113 and 132 units of slack)."""
    from datapipe.veda import run_folder
    rules = tmp_path / "rules.csv"
    rules.write_text("uc,action,reason\nUC_ADEQ,skip_start_year,x\nUC_MIN,drop_before_start,y\n")
    dd = tmp_path / "output.dd"
    dd.write_text("SET UC_R_EACH\n/\n'AT'.'UC_ADEQ'\n'BE'.'UC_ADEQ'\n'AT'.'UC_OTHER'\n/;\nSET UC_R_SUM\n/\n'AT'.'UC_ETS'\n/;\n")
    rules.write_text("uc,action,reason\nUC_ADEQ,skip_start_year,x\nUC_MIN,drop_before_start,y\nUC_ETS,skip_start_year,z\n")
    each = run_folder.skip_start_year(dd, [2019, 2020, 2030], rules)
    assert sorted(each) == ["'AT'.'UC_ADEQ'.'2020'", "'AT'.'UC_ADEQ'.'2030'", "'AT'.'UC_ETS'.'2020'", "'AT'.'UC_ETS'.'2030'",
                            "'BE'.'UC_ADEQ'.'2020'", "'BE'.'UC_ADEQ'.'2030'"]
    assert run_folder.rebase_ucs(dd, 2019, rules) == []          # the other actions ignore skip_start_year


def test_district_heat_shares_from_2019():
    """Scen_UC_RSD-COM's share UCs (district heat and electricity in space heating, water heating and cooking, by
    building and dwelling type) pinned the published base year's mix (Germany's offices: district heat 0.18,
    electricity 0.10) while the v5 base year has JRC-IDEES 2019's (0.133 and 0.060): the floors took UC slack in up to
    18 regions. shares.py anchors them on the model's base year: the share the UC's processes supply in the last
    solve's 2019, floor 0.98 S, base-year cap 1.02 S, 2050 cap 1.3 S; the tables move to 2019."""
    import csv
    from datapipe.build import shares
    rows = list(csv.reader(open(shares.V5 / shares.UC1)))
    assert not any("~2015~" in c for r in rows for c in r)
    head = rows[2]
    lo = next(r for r in rows if len(r) > 3 and r[2] == "RCUC-Lo_C_ES-SH-OF_HET")
    s = shares.district_heat_shares(2019)                 # JRC-IDEES: the district-heat share agrees with the model's
    assert abs(-float(lo[head.index("DE")]) - 0.98 * s.at["DE", "C"]) < 0.005
    old = list(csv.reader(open(shares.VEDA / shares.UC1)))

    def de(table, name):                                  # each table has its own header (columns shift)
        k = next(i for i, r in enumerate(table) if "RCUC-Lo_C_ES-SH-OF_ELC" in r and name in r)
        h = next(table[i] for i in range(k, -1, -1) if "UC_N" in table[i])
        return -float(table[k][h.index("DE")])
    assert de(rows, "RCUC-Lo_C_ES-SH-OF_ELC") < de(old, "RCUC-Lo_C_ES-SH-OF_ELC")      # 0.98 x 0.06 against 0.10


def test_calibration_corridor_on_the_base_year():
    """The calibration corridor (Scen_ZATEMP_Calibration) anchored on the old Eurostat 2015 forced 113 PJ of dummy
    services oil into Germany's 2019 (interpolated floor 252 PJ against 139 PJ in the base year). Anchored on the
    model's base year B: 2019 band 0.9-1.1 B, the 2030 and 2050 columns the template's factors times B, UP + 0.1 PJ;
    the residential coal UP block labelled RSDCOA."""
    import csv
    import pandas as pd
    from datapipe.build import calibration as c
    rows = list(csv.reader(open(c.SOURCE / c.SHEET)))
    base = pd.Series({("DE", "TRAFINOIL"): 2700.0, ("DE", "INDFINSOLID"): 300.0, ("DE", "RSDCOA"): 20.0})
    out, n = c.rewrite_on_base_year(rows, base, 2019, regions={"DE"})
    assert out[3][6] == "2019" and n > 0
    tra = next(r for r in out if len(r) > 30 and r[22] == "DE" and r[24] == "TRAFINOIL" and r[26] == "LO")
    assert float(tra[27]) == 0.9 * 2700 and abs(float(tra[28]) - float(rows[0][28]) * 2700) < 1e-9
    up = next(r for r in out if len(r) > 30 and r[32] == "DE" and r[34] == "TRAFINOIL" and r[36] == "UP")
    assert abs(float(up[37]) - (1.1 * 2700 + 0.1)) < 1e-9
    assert not any(len(r) > 120 and "Residential" in r[105] and r[11] == "DE" and r[13] == "INDFINSOLID" for r in out)
    written = list(csv.reader(open(c.TARGET / c.SHEET)))
    assert written[3][6] == "2019"


def test_old_dwelling_stock_path_through_2019():
    """UCR_OldStock-* fix each existing dwelling type's capacity on a demolition path from the 2010 stock; the 2019
    stock (grown) did not lie on it (Austria's flats 1,816 against 1,439 thousand in 2020; slack in Cyprus and
    Greece). dwellings.py rescales each region's path through the 2019 stock, at the same rate."""
    import csv
    from datapipe.build import dwellings
    by = dwellings.stock(dwellings._read(dwellings.STOCK), by="process")
    rows = list(csv.reader(open(dwellings.V5 / dwellings.PROJ)))
    i = next(k for k, r in enumerate(rows) if len(r) > 3 and r[2] == "Rdw_Flat" and r[3] == "2012")
    head = rows[i - 1]
    path = {int(r[3]): float(r[head.index("AT")]) for r in rows[i:i + 30] if len(r) > 3 and r[3].isdigit()}
    assert abs((path[2018] + path[2020]) / 2 - by[("AT", "Rdw_Flat")]) < 1e-6
    old = list(csv.reader(open(dwellings.VEDA / dwellings.PROJ)))
    assert abs(path[2030] / path[2012] - float(old[i + 9][head.index("AT")]) / float(old[i][head.index("AT")])) < 1e-12


def test_vehicle_fuel_caps_from_the_base_year_fleet():
    """Scen_UC_TRA's caps on the CNG and LPG shares of cars, buses and vans were the 2011 shares (Germany's LPG cars
    0.0098) against the 2019 fleet (Poland's LPG cars 0.16): UC slack in 20 regions. tra.py writes 1.02 x the 2019
    share (stock x mileage x occupancy) and moves the table to 2019."""
    import csv
    from datapipe.build import tra
    rows = list(csv.reader(open(tra.ROOT / "model" / "v5" / "SuppXLS" / "Scen_UC_TRA" / "FuelUC.csv")))
    assert any("~UC_T: UC_COMPRD~UP~2019" in c for r in rows for c in r)
    head = next(r for r in rows if "UC_N" in r)
    lpg = next(r for r in rows if len(r) > 6 and r[head.index("UC_N")] == "TUC_TRA_Car-Lpg")
    assert 0.10 < -float(lpg[head.index("PL")]) / 1.02 < 0.25


def test_lowaf_companions_can_follow_the_plants():
    """UC_VARU_CAP_EEPP_<fuel> fixes the low-availability companions' capacity to the existing plants'; with a life of
    200 years the companions (no investment cost) could not follow the plants' retirements (UC slack over the horizon
    in BG, DE, HR, HU). powerplants.py gives them a life of one year."""
    import csv
    from datapipe.build import powerplants
    rows = list(csv.reader(open(powerplants.ROOT / "model" / "v5" / "SubRES_TMPL" / "SubRES_12_TECHS_PowerLowAF" / "ELC.csv")))
    head = next(r for r in rows if "TechName" in r and "LIFE" in r)
    lives = {r[head.index("TechName")]: r[head.index("LIFE")] for r in rows[rows.index(head) + 1:]
             if len(r) > head.index("LIFE") and r[head.index("TechName")].upper().startswith("LOWAF_")}
    assert all(v == "1" for k, v in lives.items() if k.upper().startswith("LOWAF_EEPP_")) and len(lives) > 7
    assert any(v not in ("", "1") for k, v in lives.items() if not k.upper().startswith("LOWAF_EEPP_"))


def test_uc_rebase_regions_column(tmp_path):
    """uc_rebase.csv's optional regions limit a rule: Sweden alone could not meet UC_FORECASTHEAT's fixed district
    heat (2016 Reference) with 2019's heating mix and imported 10 PJ a year of dummy heat; the others keep it."""
    from datapipe.veda import run_folder
    rules = tmp_path / "rules.csv"
    rules.write_text("uc,action,regions,reason\nUC_HEAT,drop,SE,x\nUC_ADEQ,skip_start_year,AT,y\n")
    dd = tmp_path / "output.dd"
    dd.write_text("PARAMETER\nUC_RHSRT ' '/\n'SE'.'UC_HEAT'.'2030'.'FX' 153.8\n'DE'.'UC_HEAT'.'2030'.'FX' 1139.7\n/;\n"
                  "SET UC_R_EACH\n/\n'AT'.'UC_ADEQ'\n'BE'.'UC_ADEQ'\n/;\n")
    log = run_folder.rebase_ucs(dd, 2019, rules)
    text = dd.read_text()
    assert len(log) == 1 and "153.8" not in text and "1139.7" in text
    assert run_folder.skip_start_year(dd, [2019, 2020], rules) == ["'AT'.'UC_ADEQ'.'2020'"]


def test_pumped_storage_has_its_storage_part():
    """UC_PHS-STG_DischLimit couples pumped storage's power part (P_ESTHYDPS101, fixed in 2010 from JRC-IDEES) with its
    storage part (ESTHYDPS101 = 6 x); the published model built the storage part in 2010 for the coupling, v5 makes
    the 2010 investments past capacity and the storage part had none (slack in 21 regions in 2019). powerplants.py
    gives it the matching fixed investment."""
    import csv
    from datapipe.build import powerplants
    rows = list(csv.reader(open(powerplants.ROOT / "model" / "v5" / "SuppXLS" / "Scen_UC_STORAGE" / "Sheet1.csv")))
    head = next(r for r in rows if "Attribute" in r and "PSET_PN" in r)
    p = next(r for r in rows if len(r) > 4 and r[head.index("PSET_PN")] == "P_ESTHYDPS101" and r[1] == "NCAP_BND")
    e = next(r for r in rows if len(r) > 4 and r[head.index("PSET_PN")] == "ESTHYDPS101" and r[1] == "NCAP_BND")
    assert abs(float(e[head.index("DE")]) - 6 * float(p[head.index("DE")])) < 1e-9 and e[3] == "2010" and e[2] == "FX"


def test_uc_skip_until_and_hydro_potential(tmp_path):
    """skip_until:<year> makes a UC apply after that year (the coal cap without CCS, on the 2016 Reference path below
    the 2019 fleet, which cannot retire early: slack in 2019-2020); the pumped-storage potential is at least the
    existing capacity (Norway's potential was below its stations: slack in every period)."""
    import csv
    from datapipe.veda import run_folder
    from datapipe.build import powerplants
    rules = tmp_path / "rules.csv"
    rules.write_text("uc,action,regions,reason\nUC_COAL,skip_until:2020,,x\n")
    dd = tmp_path / "output.dd"
    dd.write_text("SET UC_R_EACH\n/\n'PL'.'UC_COAL'\n/;\n")
    assert run_folder.skip_start_year(dd, [2019, 2020, 2023, 2025], rules) == ["'PL'.'UC_COAL'.'2023'", "'PL'.'UC_COAL'.'2025'"]
    rows = list(csv.reader(open(powerplants.ROOT / "model" / "v5" / "SuppXLS" / "Scen_UC_ElcPot" / "Hydro.csv")))
    head = next(r for r in rows if "UC_N" in r and "Year" in r)
    no = [float(r[head.index("NO")]) for r in rows if len(r) > 4 and r[1].startswith("EUHYDPSOUT") and r[head.index("NO")].strip()]
    assert no and min(no) >= 4.0


def test_gasoline_share_path_from_the_base_year_fleet():
    """TUC_TRA_Car-Gsl's minimum share of gasoline cars (Germany 0.72 in 2011-2015, 0.36 in 2025) bound 2019 above
    the fleet's share in 8 regions; tra.py scales the path through 0.98 x the 2019 share, the 2011 row becoming 2019."""
    import csv
    from datapipe.build import tra
    rows = list(csv.reader(open(tra.ROOT / "model" / "v5" / "SuppXLS" / "Scen_UC_TRA" / "FuelUC.csv")))
    head = next(r for r in rows if "UC_N" in r and "Year" in r)
    i = next(k for k, r in enumerate(rows) if len(r) > 5 and r[head.index("UC_N")] == "TUC_TRA_Car-Gsl")
    path = {r[head.index("Year")]: r[head.index("DE")] for r in rows[i:i + 4]}
    assert set(path) == {"2019", "2015", "2025", "2050"} and path["2015"] == ""
    s = tra.fuel_shares(tra.build(2019))[("DE", "Car-Gas")]
    assert abs(-float(path["2019"]) - 0.98 * s) < 1e-9 and -float(path["2025"]) < -float(path["2019"])


def test_validate_counts_industrial_autoproducer_fuel():
    """Eurostat counts the fuel for heat used on site in industry's final consumption; the model's industrial boilers
    and CHP autoproducers are "Power and heat" processes delivering process heat, so industry's biomass looked 0 in
    Finland. validate.autoproducer_heat_fuel gives industry their fuel in proportion to heat over heat + electricity."""
    import pandas as pd
    from datapipe import validate
    f = pd.DataFrame([
        ("CHPAUTO", "INDBIO", "in", 30.0, "Bioenergy", "Power and heat"),
        ("CHPAUTO", "IPPHTH", "out", 20.0, "Process heat & services", "Power and heat"),
        ("CHPAUTO", "INDELC", "out", 5.0, "Electricity", "Power and heat"),
        ("BOILER", "INDBLQ", "in", 10.0, "Bioenergy", "Power and heat"),
        ("BOILER", "IPPHTH", "out", 9.0, "Process heat & services", "Power and heat"),
        ("ECHP_GAS", "ELCGAS", "in", 50.0, "Natural gas", "Power and heat"),
    ], columns=["process", "commodity", "io", "pj", "c_carrier", "p_sector"])
    g = validate.autoproducer_heat_fuel(f)
    assert list(g["carrier"]) == ["Bioenergy"] and abs(g["value"].iloc[0] - (30 * 0.8 + 10)) < 1e-9


def test_heat_and_gas_calibration_on_2019_2023():
    """Scen_ZATEMP_Calibration's annual bounds (Heat_Calibration: derived heat into each sector's fuel techs, FLO_BND
    UP; Gas_Calibration: residential, services and transport gas, COM_BNDPRD UP; 1.05 x Eurostat 2010-2014) were before
    v5's horizon: industry bought 374 PJ of derived heat in Germany's 2019 against 179 in Eurostat. They become 2019,
    2020 and 2023 bounds from Eurostat (2019 for industry's heat only, the rest from 2020)."""
    import csv
    from datapipe.build import calibration as c
    rows = list(csv.reader(open(c.TARGET / c.HEAT_SHEET)))
    i = next(k for k, r in enumerate(rows) if "Region" in r and "2019" in r)
    head = rows[i]
    ind = next(r for r in rows[i + 1:] if len(r) > 5 and r[1] == "DE" and r[head.index("PSET_PN")] == "IND*")
    rsd = next(r for r in rows[i + 1:] if len(r) > 5 and r[1] == "DE" and r[head.index("PSET_PN")] == "RSD*")
    v = c.heat_gas()
    assert abs(float(ind[head.index("2019")]) - 1.05 * v[("DE", "IND", "HEAT", 2019)]) < 1e-9
    assert rsd[head.index("2019")] == "" and float(rsd[head.index("2023")]) > 0
    assert head[8:13] == ["2019", "2023", "2025", "", ""]                      # D12: 2025 on 2024's statistics
    assert v[("DE", "IND", "HEAT", 2025)] == pytest.approx(c.heat_gas(years=(2024,))[("DE", "IND", "HEAT", 2024)])
    assert float(ind[head.index("2025")]) == pytest.approx(1.05 * v[("DE", "IND", "HEAT", 2025)])


def test_corridor_floors_under_the_annual_statistics():
    """The corridor's floors come from the model's own 2019 (0.9 B, then 0.5 B in 2030); Gas_Calibration caps the
    same aggregates (COM_BNDPRD UP, 1.05 x Eurostat) in 2020 and 2023, after the gas crisis: Finland's services gas
    had a 2023 floor of 1.33 PJ under a cap of 0.59, and the BAU was infeasible in 19 regions. The floors are scaled
    down per region so that their path stays at or below 0.9 x Eurostat in those years; the caps and the other
    rows keep their values."""
    import pandas as pd
    from datapipe.build import calibration as c
    rows = [[""] * 10 for _ in range(3)] + [["Region", "Timeslice", "CSET_CN", "Attribute", "LimType", "2019", "2030", "2050", "0", ""]]
    rows += [["FI", "ANNUAL", "COMGAS", "COM_BNDPRD", "LO", "10.0", "5.0", "", "1", ""],
             ["FI", "ANNUAL", "COMGAS", "COM_BNDPRD", "UP", "12.0", "20.0", "", "5", ""],
             ["DE", "ANNUAL", "COMGAS", "COM_BNDPRD", "LO", "10.0", "5.0", "", "1", ""],
             ["FI", "ANNUAL", "INDFINGAS", "COM_BNDPRD", "LO", "10.0", "5.0", "", "1", ""]]
    v = pd.Series({("FI", "COM", "GAS", 2020): 9.0, ("FI", "COM", "GAS", 2023): 5.0, ("DE", "COM", "GAS", 2023): 50.0})
    out, n = c.reconcile_floors(rows, v, {"GAS": {"COM": [2020, 2023]}})
    lo2023 = 10.0 + (5.0 - 10.0) * 4 / 11
    k = 0.9 * 5.0 / lo2023
    assert n == 1 and abs(float(out[4][5]) - 10.0 * k) < 1e-9 and abs(float(out[4][6]) - 5.0 * k) < 1e-9
    assert out[5] == rows[5] and out[6] == rows[6] and out[7] == rows[7]
    v0 = pd.Series({("FI", "COM", "GAS", 2023): 0.0})
    assert float(c.reconcile_floors(rows, v0, {"GAS": {"COM": [2023]}})[0][4][5]) == 0.0


def test_run_folder_stops_on_a_floor_above_a_cap(tmp_path):
    """A floor above a cap on the same variable is infeasible whatever the dummies (the corridor's gas floors above
    the 2020/2023 caps cost a 70-minute solve and a 70-minute feasibility relaxation): the run folder lists them,
    with TIMES's interpolation options (1: between the given years; 5: and forward), and stops before a solve."""
    import pytest
    from datapipe.veda import run_folder
    dd = tmp_path / "output.dd"
    dd.write_text("PARAMETER\nCOM_BNDPRD ' '/\n'FI'.'0'.'COMGAS'.'ANNUAL'.'LO' 1\n'FI'.'2019'.'COMGAS'.'ANNUAL'.'LO' 10\n"
                  "'FI'.'2030'.'COMGAS'.'ANNUAL'.'LO' 5\n'FI'.'2020'.'COMGAS'.'ANNUAL'.'UP' 8\n"
                  "'DE'.'2019'.'COMGAS'.'ANNUAL'.'LO' 10\n'DE'.'2030'.'COMGAS'.'ANNUAL'.'LO' 5\n"
                  "'DE'.'2020'.'COMGAS'.'ANNUAL'.'UP' 8\n/;\nPARAMETER\nNCAP_BND ' '/\n'AT'.'2020'.'P'.'LO' 3\n/;\n")
    by = tmp_path / "base_year.dd"
    by.write_text("PARAMETER\nNCAP_BND ' '/\n'AT'.'2020'.'P'.'UP' 0\n/;\n")
    bad = run_folder.bound_conflicts([dd, by], [2019, 2020, 2023])
    assert bad == ["COM_BNDPRD FI.2020.'COMGAS'.'ANNUAL' LO 9.54545 > UP 8", "NCAP_BND AT.2020.'P' LO 3 > UP 0"]
    assert run_folder.bound_conflicts([dd], [2019, 2023]) == []
    out, ref = tmp_path / "out", tmp_path / "ref"
    out.mkdir(); ref.mkdir()
    (out / "output.dd").write_text(dd.read_text())
    (ref / "case.run").write_text("$BATINCLUDE base.dd\nSET MILESTONYR /2019,2020,2023/;\n")
    with pytest.raises(SystemExit, match="1 bounds with LO above UP"):
        run_folder.main(str(out), str(ref), str(tmp_path / "case"))


def test_geothermal_resource_covers_recent_production():
    """Scen_UC_ElcPot caps geothermal (AU_ELC_GEOMIN, MINRENGEO*'s activity) at 1 PJ in 2006 and 2020 in most regions,
    below what the base year burns (France's district heat: 13 PJ; Eurostat's production 19 PJ): 8 PJ of dummy
    geothermal in 2019-2020 in France, Austria, Hungary and Iceland. The cap is now at least 1.1 x the largest
    production of 2019-2023 in every year; higher template values (2050's potentials) stay."""
    import csv
    from datapipe.build import powerplants as pp
    prod = pp.geothermal_production()
    assert 15 < prod["FR"] < 25 and prod["IS"] > 150
    v5 = list(csv.reader(open(pp.ROOT / "model" / "v5" / "SuppXLS" / "Scen_UC_ElcPot" / pp.GEOTH.name, newline="")))
    old = list(csv.reader(open(pp.GEOTH, newline="")))
    i = next(k for k, r in enumerate(v5) if "AU_ELC_GEOMIN" in r)
    head = v5[i - 1]
    for k in (i, i + 1, i + 2):
        for c in ("FR", "HU", "AT", "IS"):
            j = head.index(c)
            assert float(v5[k][j]) >= 1.1 * prod[c] - 1e-9 and float(v5[k][j]) >= float(old[k][j])
    assert float(v5[i + 2][head.index("FR")]) == float(old[i + 2][head.index("FR")])     # 2050: GEOELEC's 1,179 PJ


def test_corridor_anchors_on_model_and_statistics():
    """Re-based on the previous solve's base year B alone, the corridor kept that solve's shortfall: Romania's services
    bio (B 0.10 PJ, Eurostat 4.30) was capped at 0.21, its boilers stood idle and 3.2 PJ of office heat was a dummy
    import. The UP side is anchored on max(B, Eurostat), the LO side on min(B, Eurostat); without a statistic, B."""
    import csv
    import pandas as pd
    from datapipe.build import calibration as c
    rows = list(csv.reader(open(c.SOURCE / c.SHEET)))
    base = pd.Series({("RO", "COMBIO"): 0.1, ("RO", "COMGAS"): 40.0, ("RO", "COMFINOIL"): 4.0})
    stats = pd.Series({("RO", "COM", "BIO"): 4.3, ("RO", "COM", "GAS"): 30.0})
    out, n = c.rewrite_on_base_year(rows, base, 2019, regions={"RO"}, stats=stats)
    blocks = c.blocks(out)

    def value(com, lim):
        for b in blocks:
            for r in out[4:]:
                if len(r) > b + 7 and r[b] == "RO" and r[b + 2] == com and r[b + 4] == lim and r[b + 3] == "COM_BNDPRD":
                    return float(r[b + 5])
    assert abs(value("COMBIO", "UP") - (1.1 * 4.3 + 0.1)) < 1e-9 and abs(value("COMBIO", "LO") - 0.9 * 0.1) < 1e-9
    assert abs(value("COMGAS", "UP") - (1.1 * 40 + 0.1)) < 1e-9 and abs(value("COMGAS", "LO") - 0.9 * 30) < 1e-9
    assert abs(value("COMFINOIL", "UP") - (1.1 * 4.0 + 0.1)) < 1e-9
    # households: the UP side on Eurostat alone (their heaters' headroom let the cheap biomass keep its excess)
    base2 = pd.Series({("RO", "RSDBIO"): 400.0, ("RO", "RSDGAS"): 20.0})
    stats2 = pd.Series({("RO", "RSD", "BIO"): 270.0, ("RO", "RSD", "GAS"): 30.0})
    out, n = c.rewrite_on_base_year(rows, base2, 2019, regions={"RO"}, stats=stats2, up_on_stats={"RSDBIO"})
    assert abs(value("RSDBIO", "UP") - (1.1 * 270 + 0.1)) < 1e-9 and abs(value("RSDBIO", "LO") - 0.9 * 270) < 1e-9
    assert abs(value("RSDGAS", "UP") - (1.1 * 30 + 0.1)) < 1e-9 and abs(value("RSDGAS", "LO") - 0.9 * 20) < 1e-9
    base3 = pd.Series({("RO", "RSDGAS"): 40.0})                       # the other household fuels keep max(B, Eurostat)
    out, n = c.rewrite_on_base_year(rows, base3, 2019, regions={"RO"}, stats=stats2, up_on_stats={"RSDBIO"})
    assert abs(value("RSDGAS", "UP") - (1.1 * 40 + 0.1)) < 1e-9


def test_new_nuclear_units_on_their_dates():
    """SubRES_00_Nuc-EU dated the units under construction in 2013 (Olkiluoto 3 in 2013, Flamanville 3 in 2018,
    Mochovce 3-4 in 2012-2013): with the base year 2019 they became past capacity and generated from 2019 (Olkiluoto 3
    46 PJ a year, in operation from 2023); Temelin 3-4, cancelled in 2014, and Hinkley Point C and Sizewell C were
    built in 2023. The overlay dates them from model/v5/nuclear_plans.csv; a cancelled unit loses its fixed
    investment and starts in 2100."""
    import csv
    from datapipe.build import nuclear as nu
    dates = nu.plans()
    assert dates["ENFI_OLKILUOTO-3"] == "2023" and dates["ENCZ_TEMELIN-3"] is None
    assert all(y is None or int(y) >= 2023 for y in dates.values())

    def unit(country, name):
        rows = list(csv.reader(open(nu.V5 / nu.STOCK / f"ELC_{country}.csv", newline="")))
        h = [c.strip() for c in next(r for r in rows if "TechName" in r and "START" in r)]
        r = next(r for r in rows if len(r) > 5 and r[h.index("TechName")] == name)
        return {k: r[h.index(k)] for k in ("Year", "START", "END", "NCAP_BND~FX")}
    assert unit("FI", "ENFI_OLKILUOTO-3") == {"Year": "2023", "START": "2023", "END": "2023", "NCAP_BND~FX": "1.6"}
    assert unit("CZ", "ENCZ_TEMELIN-3")["NCAP_BND~FX"] == "" and unit("CZ", "ENCZ_TEMELIN-3")["START"] == "2100"
    trans = list(csv.reader(open(nu.V5 / nu.TRANS, newline="")))
    assert any(r[3:6] == ["ENFR_FLAMANVILLE-3", "2025", "2024"] for r in trans if len(r) > 5)


def test_fleet_heat_ratios_and_efficiencies_from_2019():
    """Other_charact's power-to-heat ratios (NCAP_CHPR FX, interpolated and extrapolated over every vintage of the
    existing CHP plants) and efficiencies were 2010 values matching no definition of JRC-IDEES 2023 (median 29 % off
    for CHPR). They become JRC-IDEES 2019's distributed heat / net electricity and net electricity / fuel input,
    where the fleet burns at least 1 PJ and the values are plausible (Italy's oil plants at 117 % keep the template's)."""
    import csv
    from datapipe.build import powerplants as pp
    v = pp.charact(2019)
    assert abs(v[("CHPR", "ELCGAS", "ECHP*", "DE")] - 38415.365092 / 62350.087137) < 1e-6
    assert ("EFF", "ELCHFO", "EEPP*", "IT") not in v
    for (attr, f, kind, g), x in v.items():
        assert (pp.EFF_RANGE[f][0] <= x <= pp.EFF_RANGE[f][1]) if attr == "EFF" else 0.1 <= x <= 5
        if attr == "CHPR":
            assert v[("EFF", f, kind, g)] * (1 + x) <= 0.92
    rows = list(csv.reader(open(pp.TARGET / pp.CHARACT, newline="")))
    head = next(r for r in rows if "Attribute" in r and "PSET_PN" in r)
    r = next(r for r in rows if len(r) > 5 and r[head.index("Attribute")] == "CHPR" and r[head.index("PSET_CI")] == "ELCGAS")
    assert abs(float(r[head.index("DE")]) - v[("CHPR", "ELCGAS", "ECHP*", "DE")]) < 1e-12 and r[head.index("Year")] == "2019"


def test_uc_rebase_wildcards(tmp_path):
    """uc_rebase.csv's names may be patterns (fnmatch): the services' district-heat share floors (RCUC-Lo_C_ES-SH-*_HET,
    six building types) are dropped, every share UC (RCUC-*) applies from 2020. A UC's own name wins over a pattern,
    and each function reads only its own actions."""
    from datapipe.veda import run_folder
    rules = tmp_path / "rules.csv"
    rules.write_text("uc,action,regions,reason\nRCUC-LO_C_ES-SH-*_HET,drop,,a\nRCUC-*,skip_start_year,,b\n"
                     "RCUC-UP_R_ES-SH-FL_HET,skip_until:2023,,c\n")
    dd = tmp_path / "output.dd"
    dd.write_text("SET UC_R_EACH\n/\n'AT'.'RCUC-LO_C_ES-SH-OF_HET'\n'AT'.'RCUC-UP_R_ES-SH-FL_HET'\n'AT'.'UC_OTHER'\n/;\n"
                  "PARAMETER\nUC_RHSRTS ' '/\n'AT'.'RCUC-LO_C_ES-SH-OF_HET'.'2019'.'ANNUAL'.'LO' 0\n"
                  "'AT'.'RCUC-LO_C_ES-SH-OF_ELC'.'2019'.'ANNUAL'.'LO' 0\n/;\n")
    each = run_folder.skip_start_year(dd, [2019, 2020, 2030], rules)
    assert sorted(each) == ["'AT'.'RCUC-LO_C_ES-SH-OF_HET'.'2020'", "'AT'.'RCUC-LO_C_ES-SH-OF_HET'.'2030'",
                            "'AT'.'RCUC-UP_R_ES-SH-FL_HET'.'2030'"]
    log = run_folder.rebase_ucs(dd, 2019, rules)
    assert len(log) == 1 and "OF_HET" in log[0] and "OF_ELC" in dd.read_text() and "OF_HET'.'2019'" not in dd.read_text()


def test_cooler_capacity_follows_the_dwellings_cooling_demand():
    """The coolers' capacity was split among dwelling types by dwellings x kW (2 per flat, 5 per house) while a flat
    needs half a house's cooling: at the common availability the flats' coolers covered 82-91 % of their demand (9
    units of dummy cooling a year in 26 regions). Now each type's capacity share is its share of the cooling demand
    (dwelling stock x cooling per dwelling); the total and the availability are unchanged."""
    import csv
    from datapipe.build import cooling as co
    s = co.demand_shares()
    assert abs(s["IT"][3] - 0.592) < 0.002 and abs(sum(s["BE"].values()) - 1) < 1e-12
    rows = list(csv.reader(open(co.V5 / co.TECH, newline="")))
    j = co._columns(rows[2])["IT"]
    caps = {t: float(rows[t][j]) for t in co.KW}
    for t in co.KW:
        assert abs(caps[t] / sum(caps.values()) - s["IT"][t]) < 1e-9
    assert len({rows[r][j] for r in co.AFA_ROWS}) == 1


def test_gate_industry_in_the_old_blast_furnace_convention():
    """The model's iron and steel includes the blast furnaces (the template's old-balance convention); Eurostat's
    FC_IND_E (2019 methodology) leaves their inputs in transformation, so the steel countries' industry coal looked
    2-4 x the statistic (France 42 TWh against 10). The gate's industry is now ind.balance's B_101800: France's coal
    44 TWh; gas and oil as in FC_IND_E (no blast-furnace part)."""
    from datapipe import validate as v
    assert v.old_carrier("2121") == "Coal" and v.old_carrier("4220") == "Coal" and v.old_carrier("4100") == "Natural gas"
    assert v.old_carrier("3260") == "Oil products" and v.old_carrier("5541") == "Bioenergy" and v.old_carrier("55432") is None
    old = v.industry_old_convention([2019]).set_index(["region", "carrier"])["eurostat_twh"]
    assert 40 < old[("FR", "Coal")] < 47 and abs(old[("FR", "Natural gas")] - 118.9) < 1


def test_gate_counts_blended_biofuel_and_ambient_heat():
    """The Sankey counts blended fuels as oil products (transport bio 0 against Eurostat's 214 TWh, oil 3 % high) and has
    no carrier for the heat pumps' ambient heat, which Eurostat counts in final consumption: blended_bio moves each
    sector's share of the blenders' bio input to Bioenergy, ambient_heat takes the buildings' electric heaters' heat
    beyond their electricity (shared between heating and cooling outputs)."""
    import pandas as pd
    from datapipe import validate as v
    cols = ["process", "commodity", "io", "c_carrier", "p_sector", "pj"]
    f = pd.DataFrame([("BLDDSL", "BIOEMHV", "in", "Bioenergy", "Fuel blending", 4.0),
                      ("BLDDSL", "OILDSTKT", "in", "Other energy", "Fuel blending", 0.0),
                      ("BLDDSL", "TRADST", "out", "Oil products", "Fuel blending", 100.0),
                      ("TRUCK", "TRADST", "in", "Oil products", "Transport", 75.0),
                      ("TRACTOR", "TRADST", "in", "Oil products", "Agriculture", 25.0),
                      ("HPA", "RSDELC", "in", "Electricity", "Residential", 2.0),
                      ("HPA", "R_ES-FL-SPHEAT", "out", "Accounting", "Residential", 6.0),
                      ("HPA", "R_ES-FL-SPCOOL", "out", "Accounting", "Residential", 2.0),
                      ("GASB", "RSDGAS", "in", "Natural gas", "Residential", 10.0),
                      ("GASB", "R_ES-FL-SPHEAT", "out", "Accounting", "Residential", 9.0)], columns=cols)
    b = v.blended_bio(f).set_index(["sector", "carrier"])["value"]
    assert abs(b[("Transport", "Bioenergy")] - 3.0) < 1e-9 and abs(b[("Agriculture", "Oil products")] + 1.0) < 1e-9
    a = v.ambient_heat(f)
    assert len(a) == 1 and abs(a["value"].iloc[0] - (6.0 - 2.0 * 6 / 8)) < 1e-9


def test_biofuel_blend_calibrated_on_eurostat():
    """The EU biofuel targets apply from 2020 (uc_rebase), so the 2019 blend was the cheapest one: Germany's diesel 2.6 %
    biodiesel against 5.2 % (Eurostat), transport bio 0.65 x Eurostat. UC_CAL_BIODSL and UC_CAL_BIOGSL (each region,
    2019, 2020 and 2023 only): the blender's green certificates (its biofuel, PJ) at least 0.97 x Eurostat's share
    times its output of the blend."""
    import pandas as pd
    from datapipe.build import calibration as c
    s = c.biofuel_shares()
    assert 0.045 < s.at[("DSL", "DE"), 2019] < 0.06 and 0.06 < s.at[("GSL", "FR"), 2019] < 0.09
    assert list(s.columns) == [2019, 2023, 2025]                              # D12: 2025 on Eurostat's 2024
    assert s.at[("DSL", "SE"), 2025] == pytest.approx(c.biofuel_shares(years=(2024,)).at[("DSL", "SE"), 2024])
    toy = pd.DataFrame({2019: [0.05, 0.04]}, index=pd.MultiIndex.from_tuples([("DSL", "AT"), ("GSL", "AT")]))
    rows = c.biofuel_sheet(toy, ["AT", "CH"])
    head = next(r for r in rows if "UC_N" in r)
    dsl = [r for r in rows if len(r) > 4 and r[2] == "UC_CAL_BIODSL"]
    assert rows[2][5] == "~UC_T: UC_FLO~2019~LO" and dsl[0][head.index("AT")] == "1" and dsl[0][head.index("CH")] == ""
    # (the 2019 floor at the share itself since section 112; 0.97 x in 2020 and 2023)
    assert abs(float(dsl[1][head.index("AT")]) + 1.0 * 0.05) < 1e-12 and dsl[0][head.index("UC_RHSRT~0")] == "1"
    rows = c.biofuel_sheet(pd.DataFrame({2020: [0.05, 0.04]}, index=toy.index), ["AT", "CH"])
    dsl = [r for r in rows if len(r) > 4 and r[2] == "UC_CAL_BIODSL"]
    assert abs(float(dsl[1][head.index("AT")]) + c.BIO_MARGIN * 0.05) < 1e-12
    caps = c.capped(pd.DataFrame({2019: [0.25, 0.073], 2023: [0.27, 0.2]},
                                 index=pd.MultiIndex.from_tuples([("DSL", "SE"), ("GSL", "FR")], names=["blend", "country"])))
    assert caps.loc[("DSL", "SE"), 2019] == 0.085 and caps.loc[("DSL", "SE"), 2023] == 0.27 and caps.loc[("GSL", "FR"), 2023] == 0.13


def test_biofuel_blend_two_sided_in_2019():
    """The template's floors (bio-ETBE at least 7.6 % of the petrol blend's mass, counted whole as biofuel; biodiesel
    3 %) and the E5 wall's cheap ethanol made the 2019 petrol blend 9 % bio everywhere: Italy's 29.7 PJ against
    Eurostat's 1.3, Germany's 66.3 against 30.1 (transport bioenergy off by more than 5 % in 21 of the gate's cells).
    In 2019 the blend is now also at most 1.03 x Eurostat's share (UC_CAL_BIOUP<blend>, uncapped shares), and the
    floors start in 2020 (datapipe/build/blending.py; docs/data/phase1.md section 112)"""
    import csv
    import pandas as pd
    from datapipe.build import blending as B, calibration as c
    toy = pd.DataFrame({2019: [0.25, 0.004]},
                       index=pd.MultiIndex.from_tuples([("DSL", "SE"), ("GSL", "SE")], names=["blend", "country"]))
    rows = c.biofuel_sheet(c.capped(toy), ["SE"], upper=toy)
    tags = [r[5] for r in rows if len(r) > 5 and r[5].startswith("~UC_T")]
    assert tags == ["~UC_T: UC_FLO~2019~LO", "~UC_T: UC_FLO~2019~UP"]
    up = {r[2]: r for r in rows if len(r) > 4 and r[2].startswith("UC_CAL_BIOUP") and r[4] != "GREENCERT-FIN"}
    lo = {r[2]: r for r in rows if len(r) > 4 and r[2].startswith("UC_CAL_BIO") and not r[2].startswith("UC_CAL_BIOUP")
          and r[4] != "GREENCERT-FIN"}
    assert float(up["UC_CAL_BIOUPDSL"][5]) == pytest.approx(-c.BIO_UPPER * 0.25)         # the uncapped share: above the floor
    assert float(lo["UC_CAL_BIODSL"][5]) == pytest.approx(-1.0 * 0.085)            # the 2019 floor: the share itself
    assert float(up["UC_CAL_BIOUPGSL"][5]) == pytest.approx(-c.BIO_UPPER * 0.004)
    sheet = list(csv.reader(open(c.TARGET / c.BIO_SHEET, newline="", encoding="utf-8")))
    assert any(len(r) > 5 and r[5] == "~UC_T: UC_FLO~2019~UP" for r in sheet)
    # (D12, section 126: two-sided in 2023 and 2025 too, whose transport bioenergy was 1.2-1.8 x Eurostat's) until the
    # sixty-sixth; (section 138 item 17) the share bands are 2019's alone now: from 2023 the biofuel's energy is banded
    # on the model's path (UC_CAL_TRABIO in Corridor_Bands, test_transport_biofuel_banded_on_its_path)
    tags = [r[5] for r in sheet if len(r) > 5 and r[5].startswith("~UC_T")]
    assert tags == ["~UC_T: UC_FLO~2019~LO", "~UC_T: UC_FLO~2019~UP"]
    gaps = c.fill_gaps(pd.DataFrame({2019: [0.05, 0.0, 0.04], 2023: [0.0, 0.0, float("nan")], 2025: [0.06, 0.0, 0.03]}))
    assert gaps[2023].tolist() == [0.05, 0.0, 0.04] and gaps[2025].tolist() == [0.06, 0.0, 0.03]
    # the template's floors from 2030 in the overlay (0 in the start year and in 2025); a rerun leaves them
    v5 = list(csv.reader(open(B.V5 / B.SHEET, newline="", encoding="utf-8")))
    again, moved = B.floors_from_2030(v5)
    assert moved == [] and again == v5
    _, moved = B.floors_from_2030(list(csv.reader(open(B.VEDA / B.SHEET, newline="", encoding="utf-8"))))
    assert [(t, com) for t, com, _ in moved] == [("BLDGSLSP95", "BIOETBE"), ("BLDGSLSP95", "BIOETHA"), ("BLDDSL", "BIOEMHV")]
    head = next(r for r in v5 if "TechName" in r and "LO~2030" in r)
    etbe = next(r for r in v5 if len(r) > 5 and r[5] == "BIOETBE")
    assert etbe[head.index("LO")] == "0" and etbe[head.index("LO~2025")] == "0" and etbe[head.index("LO~2020")] == ""
    assert float(etbe[head.index("LO~2030")]) == pytest.approx(0.0762, abs=1e-4)
    rules = {r["uc"]: r["action"] for r in csv.DictReader(open(B.ROOT / "model" / "v5" / "uc_rebase.csv", encoding="utf-8"))}
    assert rules["TUC_EU-BIOFUELTARGET*"] == "skip_until:2025"                    # the EU targets from 2030


def test_base_year_keeps_new_industry_units_out(tmp_path):
    """The IND template's new units have no START, and some no investment cost, so the base-year rule (NCAP_START <=
    start and NCAP_COST > 0) let the fifteenth solve build 771 units of them in 2019 beside idle existing units sized on
    the 2019 balance. Every new industry unit (vintage other than 00) is now bounded at 0 in the start year; the existing
    units, the fuel techs (IND...) and the other sectors keep the old rule."""
    from datapipe.veda import run_folder
    dd = tmp_path / "output.dd"
    dd.write_text("PARAMETER\nNCAP_START ' '/\n'FR'.'TECHNEW' 2011\n'FR'.'TECHFREE' 2011\n/;\n"
                  "PARAMETER\nNCAP_COST ' '/\n'FR'.'2019'.'TECHNEW'.'EUR10' 100\n/;\n"
                  "SET TOP\n/\n'FR'.'IOIPRCGAS01'.'INDGAS'.'IN'\n'FR'.'IPPHIGQUA05'.'IPPHIG'.'OUT'\n'FR'.'IOIPRCGAS00'.'INDGAS'.'IN'\n"
                  "'FR'.'INDGAS00'.'INDGAS'.'OUT'\n'FR'.'TECHFREE'.'X'.'OUT'\n/;\nSET TOP_IRE\n/\n'IMPEXP'.'IOIPRC01'.'FR'.'X'.'P'\n/;\n")
    b = run_folder.base_year_bounds(dd, 2019)
    assert sorted(b) == ["'FR'.'2019'.'IOIPRCGAS01'.'UP' 0", "'FR'.'2019'.'IPPHIGQUA05'.'UP' 0", "'FR'.'2019'.'TECHNEW'.'UP' 0"]


def test_cement_slag_within_the_furnaces_supply():
    """The existing cement (ICMFINPRO00) takes blast-furnace slag in a fixed share (2010 default 0.233; Germany 0.228)
    and the slag comes only from the country's blast and ferrochrome furnaces (0.25 and 1.2 t per t): 11.5 Mt of dummy
    slag in 2019 once the new units were out of the base year. The share is capped at 0.98 x the furnaces' slag over the
    cement production, the rest going to clinker; countries without furnaces take none."""
    import csv
    from datapipe.build import cement as ce
    iis = list(csv.reader(open(ce.IIS, newline="")))
    supply = ce.slag_supply(iis)
    head0 = next(r for r in iis if len(r) > 6 and r[2] == "TechName")
    stock = {r[2]: float(r[head0.index("DE")] or 0) for r in iis if len(r) > 6 and r[3] == "STOCK"}
    # (Germany's furnaces 22.1 Mt of iron and 0.22 of ferrochrome since the steel routes are JRC-IDEES's, section 99)
    assert abs(supply["DE"] - (stock["IISBLAFUR00"] * 0.25 + stock["IISFECRFR00"] * 1.2)) < 0.05 and supply["EL"] == 0
    icm = list(csv.reader(open(ce.ICM, newline="")))
    head, t = ce._table(icm)
    slag, clk = t[("ICMFINPRO00", "INPUT", "MISBFS")], t[("ICMFINPRO00", "INPUT", "MCMCLK")]
    prod = ce._value(t[("ICMFINPRO00", "STOCK", "-")], head, "DE")
    assert abs(ce._value(slag, head, "DE") - 0.98 * supply["DE"] / prod) < 1e-9
    assert abs(ce._value(slag, head, "DE") + ce._value(clk, head, "DE") - (0.228286157791442 + 0.771713842208558)) < 1e-9
    # no slag: an empty cell and no 2010 default (xl2times drops a 0, which let the default 0.233 through)
    assert ce._value(slag, head, "EL") is None and ce._value(clk, head, "EL") == 1.0
    assert ce.rewrite(icm, supply)[1] == {}                                                    # idempotent


def test_existing_hydro_from_2019_capacity():
    """BY_Trans' HYDRO_CAP_ACTBND held every region's existing dams and run-of-river at the template's 2010 capacity to
    2100 (Germany's dams 1.17 GW, run-of-river 2.98; JRC-IDEES 2019: 0.41 and 3.71), and Iceland's dams (1.16 GW)
    could not produce its 2019 hydro power (48.5 PJ): short of electricity, the model imported 5.1 PJ of dummy
    low-voltage power. EU-27 from JRC-IDEES 2019 net capacity, Iceland on Eurostat's generation."""
    import csv
    from datapipe.build import powerplants as pp
    c = pp.hydro_capacity()
    assert abs(c[("EUHYDDAM00", "DE")] - 0.412) < 0.001 and abs(c[("EUHYDRUN00", "DE")] - 3.714) < 0.001
    assert abs(c[("EUHYDDAM00", "IS")] * pp.PJ_PER_GW_YEAR * pp.ICELAND_DAM_AF - 48.461) < 0.01
    rows = list(csv.reader(open(pp.ROOT / "model" / "v5" / "BY_Trans" / pp.HYDRO_STOCK.name, newline="")))
    head = next(r for r in rows if "Pset_PN" in r)
    dam = [r for r in rows if len(r) > 5 and r[head.index("Attribute")] == "STOCK" and r[head.index("Pset_PN")] == "EUHYDDAM00"]
    assert len(dam) == 10 and all(abs(float(r[head.index("DE")]) - 0.412) < 0.001 for r in dam)
    assert all(r[head.index("NO")] == "21.23316" for r in dam)                     # no JRC-IDEES: kept
    # the potentials of large dams and run-of-river (UC_CAP, existing and new) at least the 2019 capacity
    pot = list(csv.reader(open(pp.ROOT / "model" / "v5" / "SuppXLS" / "Scen_UC_ElcPot" / pp.HYDRO.name, newline="")))
    h = next(r for r in pot if "UC_N" in r and "Year" in r)
    i = next(k for k, r in enumerate(pot) if "AU_ELC_HYRCAP" in r)
    assert float(pot[i][h.index("FR")]) >= c[("EUHYDRUN00", "FR")] - 1e-9


def test_service_floor_area_demand_on_the_recalculated_stock():
    """ServBldg_Projection's 2019 floor-area demand (COM_PROJ of NR_*) kept the published 2010 value while com.py
    recalculates the buildings' stock (Building_stock's NCAP_PASTI): Belgium's offices 86.9 against 83.8, the
    difference built new in 2019 and its space heat a dummy import (the base year's heaters are stocks). The 2019
    demand is now the overlay's stock. (Belgium has no ENTRANZE floor area: the template scales a reference country's
    by their thermal consumption, so the services' reconciliation with Eurostat moved it to 92.7, section 94; the
    build runs dwellings after com.)"""
    import csv
    from datapipe.build import dwellings as dw
    s = dw.service_stock(dw._read(dw.BUILDINGS))
    rows = list(csv.reader(open(dw.V5 / dw.SERV, newline="")))
    head = next(r for r in rows if "Attribute" in r and "CSET_CN" in r and "Year" in r)
    off = next(r for r in rows if len(r) > 5 and r[head.index("CSET_CN")] == "NR_Offic" and r[head.index("Year")] == "2019")
    assert abs(float(off[head.index("BE")]) - s[("BE", "NR_Offic")]) < 1e-9 and abs(s[("BE", "NR_Offic")] - 92.69) < 0.01
    from datapipe.build.all import ORDER
    assert ORDER.index("com") < ORDER.index("dwellings")


def test_gate_bioenergy_closes_the_balance():
    """nrg_bal_c's aggregate BIOE does not close the sectors' totals (Germany's households 93.1 TWh of BIOE, 74.8 of
    components; Sweden's services 12.5 against 1.1): the gate's Bioenergy is its components, with which the
    households', services' and industry's final consumption add up to TOTAL."""
    import pandas as pd
    from datapipe import validate as v
    d = pd.read_parquet(v.ROOT / "data" / "sources" / "eurostat" / "nrg_bal_c.parquet")
    assert "BIOE" not in v.CARRIERS["Bioenergy"]
    x = d[(d.nrg_bal == "FC_OTH_HH_E") & (d.time.astype(int) == 2019) & (d.unit == "TJ") & (d.geo == "DE")].set_index("siec")["value"]
    parts = [s for ss in v.CARRIERS.values() for s in ss] + ["W6100_6220"]
    assert abs(x.reindex(parts).fillna(0).sum() - x["TOTAL"]) < 1e-6 * x["TOTAL"]


def test_household_heaters_on_their_useful_heat():
    """TechHeat-RES's heaters could give 1.3-1.4 x their fuel's 2019 useful heat (stock x availability x activity-flow),
    so the base-year mix was the model's choice and the cheap biomass ran at its limit (France's households 113 TWh
    against 76). Each fuel's heaters now give at most 1.05 x JRC-IDEES's useful space heat; rerunning changes nothing."""
    import csv
    from datapipe.build import heaters as h
    heat = h.useful_heat()
    rows = list(csv.reader(open(h.SHEET, newline="")))
    t = h._tables(rows)
    (hs, stock), (ha, afa), (hf, actflo) = t["Stock"], t["NCAP_AFA"], t["PRC_ACTFLO"]
    most = 0.0
    for p, row in afa.items():
        if h.SYSTEM[h.HEATER.match(p).group(2)] == "Biomass" and row[ha.index("FR")].strip():
            most += float(stock[p][hs.index("FR")]) * float(row[ha.index("FR")]) * float(actflo[p][hf.index("FR")] or 1)
    assert most <= 1.05 * heat[("FR", "Biomass")] + 1e-6 and most > 0.95 * heat[("FR", "Biomass")]
    # up as well: France's heat pumps could give 42 PJ against JRC-IDEES's 154 (81 PJ of space heat short)
    hp = sum(float(stock[p][hs.index("FR")]) * float(row[ha.index("FR")]) * float(actflo[p][hf.index("FR")] or 1)
             for p, row in afa.items() if h.SYSTEM[h.HEATER.match(p).group(2)] == "AdvElc" and row[ha.index("FR")].strip())
    assert abs(hp - h.HEADROOM * heat[("FR", "AdvElc")]) < 1e-3 * hp
    assert h.scale(rows, heat)[1] == {}


def test_fast_case_cuts_periods(tmp_path):
    """the base-year debugging case (datapipe/veda/fast_case.py, docs/data/phase1.md section 71): the run file's
    milestones cut, the UC periods of the dropped years removed, a (region, UC) left without a period dropped (TIMES
    would give it every period: the first fast solve's coal and car-share slack), the other DD files linked"""
    from datapipe.veda import fast_case
    case = tmp_path / "case"
    case.mkdir()
    (case / "case.run").write_text("$BATINCLUDE base_year.dd\n\nSET MILESTONYR /2019,2020,2023,2025,2030/;\n$SET RUN_NAME 'case'\n")
    (case / "ts.dd").write_text("SET ALL_TS\n/\n'ANNUAL'\n/;\n")
    (case / "output.dd").write_text("PARAMETER\nUC_RHSRT ' '/\n'AT'.'UC1'.'2019'.'UP' 5\n'AT'.'UC3'.'2030'.'LO' 1\n"
                                    "'BE'.'UC3'.'2030'.'LO' 2\n/;\nCOM_PROJ ' '/\n'AT'.'2030'.'DEM' 1\n/;\n")
    (case / "base_year.dd").write_text("SET UC_T_EACH\n/\n'AT'.'UC1'.'2019'\n'AT'.'UC1'.'2030'\n'AT'.'UC2'.'2020'\n"
                                       "'AT'.'UC3'.'2023'\n'AT'.'UC3'.'2030'\n/;\n"
                                       "PARAMETER\nNCAP_BND ' '/\n'AT'.'2030'.'P'.'UP' 0\n/;\n")
    d = fast_case.make(case, tmp_path / "fast", [2019, 2020])
    assert "SET MILESTONYR /2019,2020/;" in (d / "case.run").read_text()
    by = (d / "base_year.dd").read_text()
    assert "'AT'.'UC1'.'2019'" in by and "'AT'.'UC2'.'2020'" in by and "'UC1'.'2030'" not in by and "UC3" not in by
    assert "'AT'.'2030'.'P'.'UP' 0" in by                     # parameters of later years stay (interpolation)
    out = (d / "output.dd").read_text()
    assert "'AT'.'UC1'.'2019'.'UP' 5" in out and "'AT'.'UC3'" not in out
    assert "'BE'.'UC3'.'2030'.'LO' 2" in out                  # BE gives UC3 no period: TIMES's default, as in the full case
    assert "'AT'.'2030'.'DEM' 1" in out and not (d / "output.dd").is_symlink()
    assert (d / "ts.dd").is_symlink()
    assert (d / "fast_case.log").read_text().splitlines()[1:] == ["AT,UC3"]
    with pytest.raises(ValueError):
        fast_case.cut_run("no milestones here", [2019])


def test_space_heat_winter_peak_from_the_country_sheets():
    """the uniform 8.37 % winter-peak share of space heat was fitted to the observed peaks of 18 countries; the 12
    without one (Sweden, Finland, Norway...) get their own sheet's share back (datapipe/build/loadcurve.py,
    docs/data/phase1.md section 72): the fast 2019 solve imported 31 PJ of Nordic space heat as dummies otherwise"""
    from datapipe.build import loadcurve as L
    missing = L.without_observed_peak()
    assert {"SE", "FI", "NO", "DK", "UK"} <= set(missing) and "DE" not in missing and "AT" not in missing
    rows = L._rows(L.SOURCE / L.TABLE)
    out, changed = L.restore(rows, {"SE": L.sheet_shares("SE")})
    head = out[2]
    assert changed == ["SE res", "SE com"]
    se = L.sheet_shares("SE")
    assert se["res"]["WP"] == pytest.approx(0.0338, abs=1e-4) and se["com"]["WP"] == pytest.approx(0.0387, abs=1e-4)
    for c in ("SE", "DE"):                                    # every heat profile still sums to one
        j = head.index(c)
        for start in (3, 87):
            assert sum(float(out[i][j]) for i in range(start, start + 12)) == pytest.approx(1.0, abs=1e-9)
    assert float(out[5][head.index("SE")]) == pytest.approx(se["res"]["WP"])            # households, WP
    assert float(out[5][head.index("DE")]) == pytest.approx(0.08371385083713867)        # calibrated: kept
    bad = {"SE": {"res": {**se["res"], "WD": se["res"]["WD"] + 0.01}}}
    with pytest.raises(ValueError):
        L.restore(rows, bad)


def test_wood_potential_where_no_wood_is_traded():
    """Croatia (and Iceland) have no wood trade link; Croatia's own potential, 24 PJ, was far below its 62 PJ of 2019
    production and the fast solve ran out of wood (datapipe/build/biomass.py, docs/data/phase1.md section 73)"""
    import csv
    from datapipe.build import biomass as B
    assert B.untraded() == {"HR", "IS"}
    rows = list(csv.reader(open(B.SOURCE, newline="", encoding="utf-8")))
    out, added = B.floor(rows, {"HR": 70.0, "AT": 1.0})
    head = out[2]
    hr = head.index("HR")
    total = lambda year: sum(B._num(r[hr]) for r in out[3:] if len(r) > 6 and r[4] == "ACT_BND"
                             and r[6].strip().upper() in B.WOOD and r[5] == year)
    assert set(added) == {"HR"} and added["HR"] == pytest.approx(77.0 - 24.016, abs=0.01)
    assert total("2010") == pytest.approx(77.0) and total("2020") == pytest.approx(77.0)
    assert total("2030") == pytest.approx(23.10, abs=0.01)                       # the scenario's from 2030
    row23 = next(r for r in out if len(r) > 6 and r[5] == "2023")
    assert row23[6] == "MINBIOWOO" and row23[head.index("AT")] == ""             # only the raised regions
    others = sum(B._num(a[hr]) + 0.3 * (B._num(b[hr]) - B._num(a[hr])) for a in out[3:] for b in out[3:]
                 if len(a) > 6 and len(b) > 6 and a[4] == b[4] == "ACT_BND" and a[6] == b[6] and a[5] == "2020"
                 and b[5] == "2030" and a[6].strip().upper() in B.WOOD - {"MINBIOWOO"})
    assert B._num(row23[hr]) + others == pytest.approx(77.0)                    # with the others interpolated
    assert B.floor(out, {"HR": 70.0})[1] == {}                                   # rerunning adds nothing


def test_electricity_trade_calibrated_on_2019_2023():
    """the trade calibration of the 2010 base year (2010-2014 statistics) dropped, each country's imports and exports
    bounded on Eurostat in the calibration years (2019, 2023, and 2025 on 2024's since D12; datapipe/build/trade.py),
    the imports out of the residual-load method
    (model/v5/uc_rebase.csv UC_VAR4_IMP): priced, it had blocked the trade (docs/data/phase1.md section 74)"""
    import csv
    from datapipe.build import trade as T
    f = T.flows()
    assert f.at[("DE", "EXP"), 2019] == pytest.approx(262.1, abs=0.1) and ("CH", "IMP") not in f.index
    rows = T.sheet(f)
    head = rows[3]
    assert head[:9] == ["UC_N", "PSET_Set", "PSET_PN", "Pset_CO", "Attribute", "CSET_CN", "Year", "2019", "AllRegions"]
    assert "CH" not in head and "DE" in head
    names = [r[0] for r in rows if r and r[0].startswith("UCE_CAL")]
    assert names == ["UCE_CAL-IMP-MIN", "UCE_CAL-EXP-MIN", "UCE_CAL-IMP-MAX", "UCE_CAL-EXP-MAX"]
    lo = next(i for i, r in enumerate(rows) if r and r[0] == "UCE_CAL-IMP-MIN")
    assert rows[lo][4] == "UC_IRE-I" and rows[lo][7] == "1" and rows[lo + 1][6:9] == ["0", "", "1"]   # option 1
    de = head.index("DE")
    assert [r[6] for r in rows[lo + 2:lo + 5]] == ["2019", "2023", "2025"]
    assert f.at[("DE", "IMP"), 2025] == pytest.approx(T.flows(years=(2024,)).at[("DE", "IMP"), 2024])
    assert float(rows[lo + 2][de]) == pytest.approx(T.LOW * f.at[("DE", "IMP"), 2019])
    up = next(i for i, r in enumerate(rows) if r and r[0] == "UCE_CAL-EXP-MAX")
    assert float(rows[up + 2][de]) == pytest.approx(T.HIGH * f.at[("DE", "EXP"), 2019] + T.PLUS)
    rules = {r["uc"]: r["action"] for r in csv.DictReader(open(T.ROOT / "model" / "v5" / "uc_rebase.csv", encoding="utf-8"))}
    assert rules["UC_VAR4_IMP"] == "drop" and not any(k.startswith("UCE_BASE") for k in rules)
    # (section 138) Romania's transit: imports and exports both at their floors in 2025 with 10.1 units of UC slack in
    # every solve since D12; its floors at LOW_TRANSIT x the flow, its caps as elsewhere
    ro = head.index("RO")
    assert float(rows[lo + 4][ro]) == pytest.approx(T.LOW_TRANSIT * f.at[("RO", "IMP"), 2025]) and T.TRANSIT == {"RO"}
    assert float(rows[lo + 2][ro]) == pytest.approx(T.LOW * f.at[("RO", "IMP"), 2019])
    exp = next(i for i, r in enumerate(rows) if r and r[0] == "UCE_CAL-EXP-MIN")
    assert float(rows[exp + 4][ro]) == pytest.approx(T.LOW_TRANSIT * f.at[("RO", "EXP"), 2025])
    assert float(rows[exp + 4][de]) == pytest.approx(T.LOW * f.at[("DE", "EXP"), 2025])


def test_sector_electricity_on_eurostat():
    """every carrier of the buildings had its band in 2023 and 2025 but electricity: the households stood at 0.80 x
    Eurostat in Austria and 1.26 x in Cyprus (10 of 27 cells within 5 % in 2023), the services at 1.21 x in 2025. Each
    country's RSDELC and COMELC consumed by the sector's processes (only they take these: the constraint is the gate's
    figure) within 0.95-1.05 x Eurostat's in 2023 and 2025 (on 2024's; D12), nothing after 2025
    (datapipe/build/sectorelc.py; docs/data/phase1.md section 138)"""
    import csv
    from datapipe.build import all as A, sectorelc as S
    assert "sectorelc" in A.ORDER and S.YEARS == {2023: 2023, 2025: 2024}
    e = S.electricity()
    assert e.at[("RSD", "DE"), 2023] == pytest.approx(131.454 * 3.6, abs=0.1) and e.at[("COM", "DE"), 2025] == pytest.approx(120.77 * 3.6, abs=0.1)
    rows = list(csv.reader(open(S.V5 / S.BOOK / S.SHEET, newline="", encoding="utf-8")))
    head = next(r for r in rows if r and r[0] == "UC_N")
    lo = {r[3]: r for r in rows if r and r[0] == "UC_CAL_SELCRSD"}
    up = {r[3]: r for r in rows if r and r[0] == "UC_CAL_SELCRSDUP"}
    assert lo["2023"][1] == S.SECTORS["RSD"][1] and "R_ES-*" in lo["2023"][1] and lo["2023"][2] == "RSDELC"
    assert float(lo["2023"][head.index("DE")]) == pytest.approx(S.LOW * e.at[("RSD", "DE"), 2023], rel=1e-6)
    assert float(up["2025"][head.index("DE")]) == pytest.approx(S.HIGH * e.at[("RSD", "DE"), 2025] + S.PLUS, rel=1e-6)
    assert lo["2023"][head.index("UK")] == "" and lo["2023"][head.index("CH")] == "" and set(lo) == {"2023", "2025"}
    com = {r[3]: r for r in rows if r and r[0] == "UC_CAL_SELCCOM"}
    assert com["2023"][1] == "C_ES-*,NRBLDG_*" and com["2023"][2] == "COMELC"
    assert float(com["2023"][head.index("DE")]) == pytest.approx(S.LOW * e.at[("COM", "DE"), 2023], rel=1e-6)
    tags = [r[5] for r in rows if len(r) > 5 and r[5].startswith("~UC_T")]
    assert tags == ["~UC_T: UC_RHSRT~LO", "~UC_T: UC_RHSRT~UP"] * 2 and lo["2025"][5] == "" and com["2023"][5] == "1"


def test_fleet_availability_on_2019_capacity_factors():
    """the existing fleet's availability caps (Other_charact AFA UP, by fuel and EEPP*/ECHP*) were 2010's capacity
    factors: 108 of 234 fleets ran exactly at them in the fast 2019 solve (Cyprus's oil plants, 2010: 0.515, 2019: 0.674;
    docs/data/phase1.md section 76); now 1.1 x 2019's, within 0.02-0.95 (datapipe/build/powerplants.py availability)"""
    from datapipe.build import powerplants as P
    a = P.availability()
    assert a[("AFA", "ELCHFO", "EEPP*", "CY")] == pytest.approx(1.1 * 3094.0 / (524.0 * 8.76), rel=0.01)
    assert all(P.AFA_MIN <= v <= P.AFA_MAX for v in a.values())
    assert a[("AFA", "ELCHFO", "ECHP*", "CY")] == P.AFA_MIN                         # 37 MW, nothing generated in 2019
    rows = [["", "Attribute", "LimType", "PSET_CI", "PSET_PN", "Year", "AllRegions", "CY", "DE"],
            ["", "AFA", "UP", "ELCHFO", "EEPP*", "2019", "", "0.5146", "0.2"],
            ["", "EFF", "FX", "ELCHFO", "EEPP*", "2019", "", "0.4", "0.4"],
            ["", "AFA", "UP", "ELCHFO", "ECHP*", "2019", "", "", "0.3"]]
    out, n = P.recalibrate(rows, {k: v for k, v in a.items() if k[3] in ("CY", "DE")}, combine=max)
    assert float(out[1][7]) == pytest.approx(a[("AFA", "ELCHFO", "EEPP*", "CY")])          # raised from 0.5146
    assert float(out[1][8]) == pytest.approx(max(0.2, a[("AFA", "ELCHFO", "EEPP*", "DE")]))  # never lowered
    assert out[2][7] == "0.4"                                                     # efficiencies untouched here
    assert out[3][7] == ""                       # Cyprus's oil CHP: no value in the sheet, its default (0.9) stays


def test_water_heaters_and_cookers_with_headroom():
    """cooking stocks gave exactly JRC-IDEES 2019's useful cooking of each fuel (availabilities all 1) and Cyprus's
    solar water heaters 0.92 x theirs, so a demand 1-3 % above JRC-IDEES met a dummy (check C03); each fuel's devices
    now give at least 1.05 x (the stock takes over when the availability is at 1; scaled up only)
    (datapipe/build/heaters.py, docs/data/phase1.md section 77)"""
    import csv
    from datapipe.build import heaters as H
    for name, use, regex, system, factor, down in H.END_USES[1:]:
        rows = list(csv.reader(open(H.SHEET.parent / name, newline="", encoding="utf-8")))
        heat = H.useful(2019, use)
        t = H._tables(rows, regex)
        (hs, stock), (ha, afa), (hf, fac) = t["Stock"], t["NCAP_AFA"], t[factor]
        num = lambda row, head, c: float(row[head.index(c)]) if row is not None and c in head and \
            len(row) > head.index(c) and row[head.index(c)].strip() else 0.0
        for c, s in (("IT", "Gas"), ("CY", "Solar") if use == "WH" else ("CY", "Elc")):
            most = sum(num(stock.get(p), hs, c) * num(row, ha, c) * (num(fac.get(p), hf, c) or 1.0)
                       for p, row in afa.items() if system[regex.match(p).group(2)] == s)
            # (to the scaling's own tolerance, 1e-4: Cyprus's solar 2e-5 short in the rebuild of section 110)
            assert most >= H.HEADROOM_BY.get(s, H.HEADROOM) * heat[(c, s)] * (1 - 1e-4), (use, c, s)   # solar: 1.0
        assert all(num(row, ha, c) <= 1.0 for row in afa.values() for c in ("IT", "CY", "EL"))
        assert H.scale(rows, heat, regex=regex, system=system, factor=factor, down=down)[1] == {}   # a fixed point


def test_heat_pumps_seeded_where_jrc_idees_has_them():
    """Greece, Slovenia, Croatia, Cyprus, Romania, Malta and Luxembourg have heat-pump heat in JRC-IDEES 2019 (Greece
    4.4 PJ) but no heat-pump stock in TechHeat-RES, which the availability scaling cannot raise: their space heat was
    short (the fast solve's dummies in Cyprus, Greece, Slovenia); a stock is seeded at 1.05 x the useful heat
    (datapipe/build/heaters.py seed, docs/data/phase1.md section 77)"""
    import csv
    from datapipe.build import heaters as H
    rows = list(csv.reader(open(H.SHEET, newline="", encoding="utf-8")))
    heat = H.useful(2019, "SH")
    t = H._tables(rows)
    (hs, stock), (ha, afa), (hf, fl) = t["Stock"], t["NCAP_AFA"], t["PRC_ACTFLO"]
    num = lambda row, head, c: float(row[head.index(c)]) if row is not None and c in head and \
        len(row) > head.index(c) and row[head.index(c)].strip() else 0.0
    for c in ("CY", "EL", "SI", "HR"):
        most = sum(num(stock.get(p), hs, c) * num(r, ha, c) * (num(fl.get(p), hf, c) or 1.0)
                   for p, r in afa.items() if H.SYSTEM[H.HEATER.match(p).group(2)] == "AdvElc")
        assert most == pytest.approx(H.HEADROOM * heat[(c, "AdvElc")], rel=1e-3), c
    assert H.seed(rows, heat)[1] == {}                                           # rerunning seeds nothing
    # at least the device's median availability: Malta's own (0.005-0.02) needed more heat pumps than the template
    # lets its dwellings have (UC_RSD_HPCAP-SD_MAX 22.8 thousand; the twenty-ninth fast solve: 66 units of slack)
    mt_sd = sum(num(stock[p], hs, "MT") for p in stock if H.HEATER.match(p).group(1) == "SD" and "ELC-HP" in p)
    assert mt_sd < 22.8
    blank = [list(r) for r in rows]
    tb = H._tables(blank)
    for p in tb["Stock"][1]:
        if "ELC-HP" in p:
            tb["Stock"][1][p][tb["Stock"][0].index("CY")] = "0"
    seeded = H.seed(blank, heat)[1]
    assert set(k for k in seeded if k[0] == "CY") == {("CY", "AdvElc")}


def test_households_outside_jrc_idees_on_eurostat_end_uses():
    """the UK's and Norway's households kept the template's 2010 inputs (JRC-IDEES covers the EU-27): Norway's space
    heat demand 56 PJ against about 118 from Eurostat's end uses (nrg_d_hhq) at the model's efficiencies, its cooking 18
    against 2.5; the per-dwelling inputs and the devices now on them (datapipe/build/outside.py, section 82)"""
    import csv
    from datapipe.build import heaters as H, outside as O
    f = O.final()
    assert f.loc[("UK", "SH"), "G3000"] == pytest.approx(755.1, abs=0.1)
    u = O.useful(2019, "SH")
    e = O.efficiencies("SH")[("UK", "Gas")]                     # the model's gas boilers: 0.9 x ACTFLO (0.755 ...)
    assert 0.6 < e < 0.75 and u[("UK", "Gas")] == pytest.approx(755.1 * e, rel=1e-3)
    cop = O.efficiencies("SH")[("NO", "AdvElc")]                                      # air 2.5 and ground 3.0: 2.75
    assert u[("NO", "AdvElc")] == pytest.approx(f.loc[("NO", "SH"), "RA600"] * cop / (cop - 1), rel=1e-6)
    rows = list(csv.reader(open(O.RSD / "All_Stock.csv", newline="", encoding="utf-8")))
    for c in O.COUNTRIES:
        d = O.demand(rows, c)
        for use in O.DEMAND:
            target = sum(v for (cc, _), v in O.useful(2019, use).items() if cc == c) * (O.adjustment(c) if use == "SH" else 1)
            assert d[use] == pytest.approx(target, rel=1e-6), (c, use)
    assert O.adjustment("UK") == pytest.approx(0.915284, abs=1e-5) and O.adjustment("NO") == 1.0
    assert O.scale_demand(rows, {(c, use): O.demand(rows, c)[use] for c in O.COUNTRIES for use in O.DEMAND})[1] == {}
    assert ("UK", "Gas") in H.useful(2019, "SH") and ("DE", "Gas") in H.useful(2019, "SH")


def test_appliances_outside_jrc_idees_and_their_projection():
    """the UK's and Norway's lighting and appliances on Eurostat's electricity (nrg_d_hhq FC_OTH_HH_E_LE: Norway 35 PJ,
    the model's 61), and every country's appliance projection from the base year's own demands (TechELC-RES), not an
    older build's: Switzerland's 2020 demands were 1.22 x its 2019 ones, Norway's 0.83 x (section 86)"""
    import csv
    from datapipe.build import demand as D, outside as O
    rows = list(csv.reader(open(O.RSD / O.APPLIANCE, newline="", encoding="utf-8")))
    total = O.lighting_and_appliances()
    for c in O.COUNTRIES:
        assert O.appliance_electricity(rows, c) == pytest.approx(total[c], rel=1e-5)
    assert O.scale_appliances(rows, O.appliance_targets(rows))[1] == {}               # a fixed point
    # every EU-27 country's appliances on JRC-IDEES 2023's electricity, appliance by appliance (section 91)
    j = O.jrc_appliances()
    for c in ("PL", "HU", "FR"):
        assert O.appliance_electricity(rows, c) == pytest.approx(sum(v for (cc, _), v in j.items() if cc == c), rel=1e-5)
    assert j[("PL", "ROEL")] == pytest.approx(43.73, abs=0.01)                       # TV, IT and other appliances
    app = D.appliance_demands()
    pr = list(csv.reader(open(D.TARGET / "Projection.csv", newline="", encoding="utf-8")))
    hp = next(r for r in pr if "UK" in r and "NO" in r)
    ix = D.milestone_index()        # 2023 and 2025 on Eurostat's change since 2019 where it has one (sections 124, 126)
    for c in ("CH", "NO", "IS", "UK", "DE"):
        p20 = next(float(r[hp.index(c)]) for r in pr if len(r) > 4 and r[3] == "2020" and r[4] == "RLIG")
        assert p20 / app[(c, "RLIG")] == pytest.approx(1.0, abs=0.02), c            # the projection through 2019's
        if (c, "RLIG", 2023) in ix:
            p23 = next(float(r[hp.index(c)]) for r in pr if len(r) > 4 and r[3] == "2023" and r[4] == "RLIG")
            assert p23 == pytest.approx(app[(c, "RLIG")] * ix[(c, "RLIG", 2023)], rel=1e-6), c


def test_water_heaters_and_cookers_outside_jrc_idees_both_ways():
    """the UK's and Norway's water heaters and cookers are the template's: the UK's electric water heaters could give
    2.9 x their useful heat, Norway's cookers 5.8 x, so the cheap fuels' headroom left the UK's household electricity at
    0.82 x Eurostat; they are now scaled both ways, and a fuel without devices seeded (the UK's biomass water heaters,
    12 PJ) (datapipe/build/heaters.py, section 88)"""
    import csv
    from datapipe.build import heaters as H
    for name, use, regex, system, factor, down in H.END_USES[1:]:
        assert down is True                                   # both ways everywhere since section 89
        rows = list(csv.reader(open(H.SHEET.parent / name, newline="", encoding="utf-8")))
        t = H._tables(rows, regex)
        (hs, st), (ha, af), (hf, fc) = t["Stock"], t["NCAP_AFA"], t[factor]
        num = lambda row, head, c: float(row[head.index(c)]) if row is not None and c in head and \
            len(row) > head.index(c) and row[head.index(c)].strip() else 0.0
        u = H.useful(2019, use)
        for c in ("UK", "NO"):
            for s in {system[k] for k in system}:
                most = sum(num(st.get(p), hs, c) * num(r, ha, c) * (num(fc.get(p), hf, c) or 1.0)
                           for p, r in af.items() if system[regex.match(p).group(2)] == s)
                want = H.HEADROOM_BY.get(s, H.HEADROOM) * u.get((c, s), 0.0)
                if want > 0.05:
                    assert most == pytest.approx(want, rel=2e-3), (use, c, s)
                elif most > 0.01:
                    assert most < 0.01 * sum(u.get((c, x), 0.0) for x in system.values()) + 0.05, (use, c, s)


def test_household_devices_fitted_to_fuels_and_dwelling_groups():
    """with one per cent of headroom, devices spread over the dwelling groups unlike their demand left groups short
    (Poland's detached houses' space heat, 1.6 PJ in the thirty-fourth fast solve): each end use's devices are fitted to
    both each fuel's useful energy and each group's need (stock x per-dwelling input, / the weather adjustment for space
    heat), systems without devices (JRC-IDEES's "TotalCirculation") left out of the groups' total (section 90)"""
    import csv
    from datapipe.build import heaters as H, outside as O
    stock_rows = list(csv.reader(open(H.SHEET.parent / "All_Stock.csv", newline="", encoding="utf-8")))
    for name, use, regex, system, factor, down in H.END_USES:
        rows = list(csv.reader(open(H.SHEET.parent / name, newline="", encoding="utf-8")))
        heat = H.useful(2019, use)
        t = H._tables(rows, regex)
        (hs, st), (ha, af), (hf, fc) = t["Stock"], t["NCAP_AFA"], t[factor]
        num = lambda row, head, c: float(row[head.index(c)]) if row is not None and c in head and \
            len(row) > head.index(c) and row[head.index(c)].strip() else 0.0
        for c in ("PL", "IT", "DE", "UK"):
            need = O.type_need(stock_rows, c, use)
            most, present = {}, set()
            for p, r in af.items():
                m, a = regex.match(p), num(r, ha, c)
                if a > H.TINY:
                    most[m.group(1)] = most.get(m.group(1), 0.0) + num(st.get(p), hs, c) * a * (num(fc.get(p), hf, c) or 1)
                    present.add(system[m.group(2)])
            total = sum(H.HEADROOM_BY.get(s, H.HEADROOM) * v for (cc, s), v in heat.items() if cc == c and s in present)
            for g, v in need.items():
                assert most[g] == pytest.approx(total * v / sum(need.values()), rel=2e-3), (use, c, g)
                assert most[g] >= v * 0.999, (use, c, g)                          # every group can meet its need


def test_household_device_efficiencies_on_jrc_idees():
    """the households' devices delivered JRC-IDEES's useful energy but at their template efficiencies (heat pumps 1.9-2.4
    against JRC-IDEES's 2.7-3.2, biomass water heaters 0.42-0.55 against 0.71-0.82, gas cookers 0.44-0.49 against
    0.58-0.63), so they burned more fuel than Eurostat: each country's system efficiency (EFF, x PRC_ACTFLO for space
    heat) is now JRC-IDEES's useful over final energy (heaters.calibrate_efficiency, section 92)"""
    import csv
    from datapipe.build import heaters as H
    for name, use, regex, system, factor, down in H.END_USES:
        rows = list(csv.reader(open(H.SHEET.parent / name, newline="", encoding="utf-8")))
        heat, fec = H.useful(2019, use), H.final_energy(2019, use)
        assert H.calibrate_efficiency(rows, heat, fec, regex=regex, system=system, flow=(use == "SH"))[1] == {}
        t = H._tables(rows, regex)
        he, eff = t["EFF"]
        hf, fl = t.get("PRC_ACTFLO", ([], {})) if use == "SH" else ([], {})
        s = {"SH": "AdvElc", "WH": "Biomass", "CO": "Gas"}[use]
        e = [float(r[he.index("PT")]) * (float(fl[p][hf.index("PT")]) if fl.get(p) is not None and fl[p][hf.index("PT")].strip() else 1)
             for p, r in eff.items() if system[regex.match(p).group(2)] == s and r[he.index("PT")].strip()]
        assert sum(e) / len(e) == pytest.approx(heat[("PT", s)] / fec[("PT", s)], rel=1e-3), use


def test_zero_efficiency_devices_get_jrc_idees_efficiency():
    """the template's biomass cookers had EFF 0 in Italy, Croatia and Slovakia (stock 532 in Italy's flats, AFA 0.96):
    xl2times creates no base-year process with EFF 0, and calibrate_efficiency skipped the system (a factor keeps 0 at
    0), so their cooking took dummies in the forty-fourth to forty-seventh solves; now an EFF of 0 is set to
    JRC-IDEES's useful over final energy (over PRC_ACTFLO for space heat; section 110)"""
    import csv
    from datapipe.build import heaters as H
    rows = list(csv.reader(open(H.SHEET.parent / "TechCook-RES.csv", newline="", encoding="utf-8")))
    he, eff = H._tables(rows, H.COOKER)["EFF"]
    heat, fec = H.useful(2019, "CO"), H.final_energy(2019, "CO")
    for c in ("IT", "HR", "SK"):
        for d in ("FL", "DH", "SD"):
            assert float(eff[f"R_ES-CK-{d}_BIO"][he.index(c)]) == pytest.approx(
                heat[(c, "Biomass")] / fec[(c, "Biomass")], rel=1e-6), (c, d)
    # a system whose devices are all at 0, and one with a device at 0 beside a device at 0.5: both on the target
    head = ["", "", "TechName", "IT", "FR"]
    toy = [["~FI_T: EFF"], head, ["", "", "R_ES-CK-FL_BIO", "0", "0.5"], ["", "", "R_ES-CK-DH_BIO", "0", "0"], []]
    out, f = H.calibrate_efficiency(toy, {("IT", "Biomass"): 0.6, ("FR", "Biomass"): 0.6},
                                    {("IT", "Biomass"): 1.0, ("FR", "Biomass"): 1.0}, regex=H.COOKER,
                                    system=H.CK_SYSTEM, flow=False)
    assert [float(r[k]) for r in out[2:4] for k in (3, 4)] == pytest.approx([0.6] * 4)
    assert H.calibrate_efficiency(out, {("IT", "Biomass"): 0.6, ("FR", "Biomass"): 0.6},
                                  {("IT", "Biomass"): 1.0, ("FR", "Biomass"): 1.0}, regex=H.COOKER,
                                  system=H.CK_SYSTEM, flow=False)[1] == {}


def test_extra_eu_trade_on_eurostat():
    """the trade with the countries outside the model was fixed at the 2010s' projections: Romania imported 31.7 PJ
    from Moldova, Turkey and Ukraine in 2019 (Eurostat 7.5 PJ, from Serbia and Ukraine), its trade bound took 11.3 PJ
    of slack; now Eurostat's partner flows in 2019-2023 (2025: 2024's), new processes where a partner had none,
    Russia and Belarus 0 from 2025 (datapipe/build/extratrade.py, docs/data/phase1.md section 93)"""
    from datapipe.build import extratrade as X
    f = X.flows()
    assert f.at[("IMP", "RO", "RS"), 2019] == pytest.approx(5.65, abs=0.01)
    assert ("IMP", "RO", "TR") not in f.index or f.at[("IMP", "RO", "TR"), 2019] == 0
    assert f.at[("IMP", "FI", "RU"), 2019] == pytest.approx(27.34, abs=0.01) and f.at[("IMP", "FI", "RU"), 2025] == 0
    need = X.needed(f)
    assert {"IT"} <= need["IMPELC-ME"] and {"HU", "PL", "RO", "SK"} <= need["EXPELC-UA"]
    ava = X.availability(X._read(X.AVA[X.EXTRA]))
    assert ava["IMPELC-MD"] == {"RO"} and "IMPELC-ME" not in ava
    rows, n = X.with_bounds(X._read(X.BOUNDS[X.EXTRA]), f, {**ava, "IMPELC-ME": {"IT"}})
    h, c0, end = X._table(rows, "~TFM_DINS")
    head = rows[h]
    val = lambda p, y, g: next(r[head.index(g)] for r in rows[h + 1:end] if r[c0 + 4] == p and r[c0 + 3] == str(y))
    assert float(val("IMPELC-MD", 2019, "RO")) == 0 and float(val("IMPELC-TR", 2019, "RO")) == 0
    assert float(val("IMPELC-ME", 2023, "IT")) == pytest.approx(15.11, abs=0.01)
    assert float(val("IMPELC-RU", 2030, "FI")) == 0                                # Russia's projection cut
    assert float(val("IMPELC-MD", 2030, "RO")) == pytest.approx(27.0)             # the other projections kept
    assert sum(1 for r in rows[h + 1:end] if r[c0 + 4] == "IMPELC-MD" and r[c0 + 3] == "2020") == 1
    sup = X.with_processes(X._read(X.SUP), ["IMPELC-ME", "EXPELC-TR"])
    assert [",".join(r[1:5]) for r in sup if "IMPELC-ME" in r][0] == "IMPELC-ME,Electricity import from Montenegro,,ELCHIG"
    assert any(r[1:4] == ["EXP", "EXPELC-TR", "Electricity export to Turkey"] for r in sup)


def test_services_reconciled_with_eurostat():
    """JRC-IDEES 2023's services against Eurostat's balance: Romania's oil 12.5 PJ against 4.5, France's 2.3 x; the
    devices sized on JRC-IDEES ran into the oil corridor and the heat was imported as a dummy. Each carrier's systems
    scaled to Eurostat, final and useful energy together, the totals consistent (datapipe/build/com.py, docs/data/
    phase1.md section 94)"""
    from datapipe.build import com
    ix = com.index_2023(2019)
    out, f = com.reconciled(ix, 2019)
    e = com.eurostat(2019)
    assert f[("RO", "Oil products")] == pytest.approx(0.36, abs=0.01)
    pj = lambda d, c, car: (sum(d.get(("FEC", c, u, s), 0) for u in com.THERMAL for s in com.SYSTEMS[car])
                            + (d.get(("SEU", c, "ALL"), 0) if car == "Electricity" else 0)) * com.KTOE_PJ
    for c, car in (("RO", "Oil products"), ("FR", "Oil products"), ("AT", "Electricity"), ("SE", "Bioenergy")):
        assert pj(out, c, car) == pytest.approx(e[(c, car)], rel=1e-9)
    for kind in ("FEC", "TES"):                                     # the efficiencies kept, the totals consistent
        assert out[(kind, "RO", "SH", "Oil")] / ix[(kind, "RO", "SH", "Oil")] == pytest.approx(f[("RO", "Oil products")])
        for u in com.THERMAL:
            parts = sum(v for k, v in out.items() if len(k) == 4 and k[:3] == (kind, "RO", u) and k[3] is not None)
            assert parts == pytest.approx(out[(kind, "RO", u, None)], rel=1e-6)
    assert out[("TES", "RO", "SH", "Oil")] / out[("FEC", "RO", "SH", "Oil")] == pytest.approx(
        ix[("TES", "RO", "SH", "Oil")] / ix[("FEC", "RO", "SH", "Oil")])
    assert com.reconciled(out, 2019)[1] == {} or max(abs(v - 1) for v in com.reconciled(out, 2019)[1].values()) < 1e-6


def test_recovered_paper_caps_on_the_2019_need():
    """Austria's recycled pulp (85 % of its pulp in the IND template) needed 4.0 Mt of recovered paper in 2019 against a
    2005 cap of 2.31: the plants ran part-loaded and 1.5 Mt of pulp was a dummy (and Hungary's, Slovakia's, Czechia's).
    The caps are now at least 1.01 x the need (datapipe/build/paper.py, docs/data/phase1.md section 95)"""
    import pandas as pd
    from datapipe.build import paper as P
    n = P.need()
    assert n["AT"] == pytest.approx(1.15 * 3.085629 + 0.09 * 4.98471, rel=1e-3)
    rows = P._rows(P.RESERVES, P.VEDA)
    out, changed = P.raised(rows, n)
    assert set(changed) == {"AT", "CZ", "HU", "SK"}                    # Germany's 15.3 is above its 11.0
    assert changed["AT"][0] == pytest.approx(2.3135, abs=1e-4) and changed["AT"][1] == pytest.approx(1.01 * n["AT"], abs=1e-6)
    caps = [r for r in out if len(r) > 6 and r[2] == "MINMPPRYC1" and r[3] == "BNDACT"]
    assert [r[6] for r in caps] == ["2005", "2050"] and caps[0][8] == caps[1][8]
    assert P.raised(out, n)[1] == {}                                   # rerunning changes nothing
    assert P.raised(rows, pd.Series({"AT": 1.0}))[1] == {}             # a cap above the need is kept


def test_liquid_biofuels_with_the_oil_devices():
    """Sweden's services: Eurostat's bioenergy is 1.6 PJ of solid biomass and 2.2 of liquid biofuels, which the model
    blends into the oil its oil heaters burn; reconciled as bioenergy (x 2.4) they went to biomass boilers that the
    corridor (solid biomass and biogas) capped, and their heat was a dummy. Liquid biofuels count with the oil, in the
    reconciliation and in the buildings' corridor (com.products, calibration.BUILDINGS; phase1.md section 97)"""
    from datapipe.build import calibration as C, com
    from datapipe.validate import CARRIERS, LIQUID_BIO
    assert set(LIQUID_BIO) <= set(CARRIERS["Bioenergy"]) and C.BUILDINGS["OIL"] == LIQUID_BIO
    assert "R5220B" in com.products("Oil products") and "R5220B" not in com.products("Bioenergy")
    f = com.reconciled(com.index_2023(2019), 2019)[1]
    assert abs(f.get(("SE", "Bioenergy"), 1) - 1) < 0.01 and abs(f.get(("SE", "Oil products"), 1) - 1) < 0.01
    e = C.final_energy(2019)
    assert e[("SE", "COM", "BIO")] == pytest.approx(1.58, abs=0.01)
    assert e[("SE", "COM", "OIL")] == pytest.approx(com.eurostat(2019)[("SE", "Oil products")], rel=1e-6)  # with 2.2 PJ of biofuels
    assert e[("FR", "COM", "BIO")] == pytest.approx(com.eurostat(2019)[("FR", "Bioenergy")], rel=1e-6)


def test_steel_routes_on_jrc_idees():
    """IIS's crude-steel routes were hard-coded 2010 shares: Germany 55 % electric (21.8 Mt against JRC-IDEES's 11.9),
    so its blast furnaces made 12.7 Mt of iron and burnt half the coal of the balance (section 83); Austria 90 % argon-
    oxygen (stainless) steel and no blast furnace. The oxygen-converter and electric groups now take JRC-IDEES's 2019
    output, split within the group as the template does (datapipe/build/ind.py, docs/data/phase1.md section 99)"""
    from datapipe.build import ind
    t = {"AOD": 0.05, "BOF": 0.3, "BOFSCR": 0.1, "EAF": 0.55}
    s = ind.route_shares(t, 27722, 11905)                       # Germany 2019 (kt)
    assert sum(s.values()) == pytest.approx(1.0)
    assert s["BOF"] + s["BOFSCR"] == pytest.approx(27722 / 39627) and s["BOF"] / s["BOFSCR"] == pytest.approx(3.0)
    assert s["AOD"] / s["EAF"] == pytest.approx(0.05 / 0.55)
    a = ind.route_shares({"AOD": 0.9, "EAF": 0.1}, 6882, 710)  # Austria: no converter in the template -> BOF
    assert a["BOF"] == pytest.approx(6882 / 7592) and a["BOFSCR"] == 0
    assert ind.route_shares(t, 0, 0) == t
    import csv
    rows = list(csv.reader(open(ind.ROOT / "model" / "v5" / "VT_EUReg_IND_V2p0" / "IIS.csv", newline="")))
    head = rows[ind.IIS_HEADER - 1]
    bf = next(r for r in rows if len(r) > 4 and r[2] == "IISBLAFUR00" and r[3] == "STOCK")
    assert float(bf[head.index("AT")]) > 5.0 and float(bf[head.index("DE")]) > 20.0   # Mt of iron, 2019


def test_wind_fleet_vintages_and_potentials():
    """Germany's onshore wind of 2000 was spread over the vintages 1970-2000 like a thermal plant's: with a life of 30
    the 1970 and 1980 shares were dead in 2019 (51.1 GW against JRC-IDEES's 54.2) and the 1990 share retired in 2020,
    1.5 GW of UC_NonDecrWinONCAP slack. Wind and solar of 2000 are now the 2000 vintage; the onshore potentials of the
    medium and high classes (each counting half the existing stock) at least half the fleet alive (France's 2020
    potential 7.5 GW against 16.5 GW of turbines). datapipe/build/powerplants.py, docs/data/phase1.md section 100"""
    import csv
    from datapipe.build import powerplants as P
    v = P.pasti(P.capacities())
    de = v.loc[("DE", "ElecOnly", "EEPP_windON")]
    assert de[1970] == de[1980] == de[1990] == 0 and de[2000] > 5
    coal = v.loc[("DE", "ElecOnly", "EEPP_lignite_thermal")]
    assert coal[1970] == coal[1980] == coal[1990] == coal[2000]                       # thermal plants unchanged
    alive = P.onshore_alive(v, 2020)
    assert alive["DE"] == pytest.approx(sum(de[y] for y in de.index), rel=1e-9)      # nothing retires in 2020
    rows = list(csv.reader(open(P.WIND, newline="", encoding="utf-8")))
    out, n = P.wind_potential_existing(rows, v)
    head = next(r for r in out if "UC_N" in r and "Year" in r)
    m = next(r for r in out if r and r[0] == "AU_ELC_WONCAP_M")
    assert float(m[head.index("FR")]) == pytest.approx(1.01 * 0.5 * alive["FR"], rel=1e-5)
    assert float(m[head.index("DE")]) == pytest.approx(27.733156, rel=1e-6)          # above half Germany's fleet
    assert P.wind_potential_existing(out, v)[1] == 0                                   # rerunning changes nothing


def test_blast_furnaces_on_eurostat():
    """With the steel routes on JRC-IDEES the blast furnaces' iron doubled in Germany and appeared in Austria, but their
    hard-coded coke and coal per tonne (the Netherlands' 18.8 GJ/t against Eurostat's 15.1) and the corridor's old-
    convention industry solids (the coke equal to the furnaces' gas left out: the Netherlands' 65 PJ against 99 of
    FC_IND_E + TI_BF_E) capped them: 8.5 Mt of dummy iron in the fortieth fast case. The coefficients are now TI_BF_E
    over the furnaces' iron, the corridor's industry solids FC_IND_E + TI_BF_E, and an override of a table's constant
    reaches the CSV (evaluate.table_cells `also`). docs/data/phase1.md section 101"""
    import csv
    from datapipe.build import calibration as C, ind
    i = ind.blast_furnace_inputs(2019)
    assert i.at["NL", "INDCOK"] == pytest.approx(48.3, abs=0.1) and i.at["NL", "INDCOA"] == pytest.approx(42.4, abs=0.1)
    rows = list(csv.reader(open(ind.ROOT / "model" / "v5" / "VT_EUReg_IND_V2p0" / "IIS.csv", newline="")))
    head = rows[ind.IIS_HEADER - 1]
    get = lambda att, com: next(r for r in rows if len(r) > 4 and r[2] == "IISBLAFUR00" and r[3] == att and r[4] == com)
    stock = get("STOCK", "-")
    for c in ("NL", "DE", "AT"):
        k = head.index(c)
        burnt = float(stock[k]) * (float(get("INPUT", "INDCOK")[k]) + float(get("INPUT", "INDCOA")[k]))
        assert burnt == pytest.approx(i.loc[c].sum(), rel=1e-6)                        # = Eurostat's TI_BF_E solids
    e = C.final_energy(2019)
    assert e[("NL", "IND", "SOLID")] == pytest.approx(99.4, abs=0.1)


def test_steel_other_solids_on_eurostat():
    """With the blast furnaces on TI_BF_E (section 101), the other iron and steel processes still burnt the template's
    solids: the finishing mills' coke and coal (the old balance's residual: Austria 17.2 PJ of coke, France 33.4 of
    coal), sinter, pellets, ferro-chrome; Austria's 28.3 PJ against FC_IND_IS_E's 6.8. Under the corridor's industry
    solids (FC_IND_E + TI_BF_E) they held the furnaces at 0.85-0.97 of their iron: dummy iron (MISRIR) in Austria,
    Finland, France, Spain. Now these processes burn FC_IND_IS_E's solids at their stock: the finishing mills the rest
    after the others (0 where none is left), the others scaled down where they alone exceed it; their coke-oven gas
    likewise (ind.py, section 111)"""
    import csv
    from datapipe.build import ind
    t = ind.steel_final_solids(2019)
    assert t.loc["AT"].sum() == pytest.approx(6.79, abs=0.01) and t.loc["FR"].sum() == pytest.approx(4.16, abs=0.01)
    rows = list(csv.reader(open(ind.ROOT / "model" / "v5" / "VT_EUReg_IND_V2p0" / "IIS.csv", newline="")))
    head = rows[ind.IIS_HEADER - 1]
    body = rows[ind.IIS_HEADER:206]
    stock = {r[2]: r for r in body if len(r) > 4 and r[3] == "STOCK"}
    num = lambda row, k: float(row[k]) if k < len(row) and row[k].strip() else None
    for c in ("AT", "FR", "FI", "DE", "RO", "IT", "UK"):
        k = head.index(c)
        need, fin = 0.0, 0.0
        for r in body:
            if len(r) > 5 and r[3] == "INPUT" and r[4] in ind.SOLID_COMS and r[2].startswith("IIS") \
                    and not r[2].startswith("IISBLAFUR"):
                a = num(r, k) if num(r, k) is not None else (num(r, 5) or 0.0)
                v = a * (num(stock.get(r[2], []), k) or 0.0)
                need += v
                fin += v if r[2] == ind.FINISHING else 0.0
        assert need == pytest.approx(t.loc[c].sum(), rel=1e-6), c
        if c in ("AT", "FR", "FI", "DE"):
            assert fin == 0.0, c                                     # the others alone exceed Eurostat's
    # their coke-oven gas the same, where Eurostat has coke-oven gas (Austria's sinter and finishing burnt 9.1 PJ against
    # 3.2, more than its coke ovens made: dummy gas)
    g = ind.steel_final_cog(2019)
    assert "FR" not in g.index and g.at["AT", "INDCOG"] == pytest.approx(3.19, abs=0.01)
    for c in ("AT", "DE", "FI"):
        k = head.index(c)
        need = sum((num(r, k) if num(r, k) is not None else (num(r, 5) or 0.0)) * (num(stock.get(r[2], []), k) or 0.0)
                   for r in body if len(r) > 5 and r[3] == "INPUT" and r[4] == "INDCOG" and r[2].startswith("IIS")
                   and not r[2].startswith("IISBLAFUR"))
        assert need == pytest.approx(g.at[c, "INDCOG"], rel=1e-6), c
    # the overrides depend on the template and the routes only: the same on a rebuild
    o = ind.steel_solid_overrides(2019)
    from openpyxl.utils.cell import coordinate_from_string, column_index_from_string
    for (_, cell), v in o.items():
        col, row = coordinate_from_string(cell)
        assert float(rows[row - 1][column_index_from_string(col) - 1]) == pytest.approx(v, rel=1e-9), cell


def test_nuclear_life_extensions_may_retire():
    """The life-extension retrofits (EUNUCLIFEEXT, 20 years) bought in the 2040s outlived the fleet's licence path
    (AU_NUC_CAPLifeExt: 0 from 2052 in Bulgaria, falling to a few GW in France): UC slack in 2050-2060 in BAU (BG, FR,
    SK) and NetZero (six countries). An RCAP_BND (LO 0) puts them in PRC_RCAP, so they may retire early
    (datapipe/build/nuclear.py, docs/data/phase1.md section 116)"""
    import csv
    from datapipe.build import nuclear as N
    rows = list(csv.reader(open(N.V5 / N.EXTENSION, newline="", encoding="utf-8")))
    i = next(i for i, r in enumerate(rows) if N.RETIRABLE in r)
    head = rows[i - 1]
    assert rows[i - 2][1] == "~TFM_INS" and rows[i][head.index("Attribute")] == "RCAP_BND"
    assert rows[i][head.index("LimType")] == "LO" and rows[i][head.index("AllRegions")] == "0"
    assert N.retirable(rows) == rows                                   # once
    assert any("AU_NUC_CAPLIFEEXT" == c.strip().upper() for r in rows for c in r)  # the path's table is still there


def test_nuclear_extension_path_in_steps():
    """AU_NUC_CAPLifeExt bounds the existing reactors and their retrofits by the fleet's retirement path: France's path
    gives each fall's year before and year, Bulgaria's, Romania's and Slovenia's one point per level, which the
    interpolation made a ramp under the running units (Bulgaria's cap 1.79 GW in 2019 against Kozloduy 5-6's 1.91): UC
    slack in 2019-2035. Each fall is now held until the year before (datapipe/build/nuclear.py, phase1.md section 102)"""
    import csv
    from datapipe.build import nuclear as N
    rows = list(csv.reader(open(N.VEDA / N.EXTENSION, newline="", encoding="utf-8")))
    out, n = N.extension_steps(rows)
    assert n == 5
    path = lambda reg: [(int(r[9]), float(r[11])) for r in out if len(r) > 11 and r[8] == reg and r[9].isdigit()]
    assert path("BG") == [(2015, 1.91), (2047, 1.91), (2048, 0.95), (2051, 0.95), (2052, 0.0)]
    assert path("SI")[:2] == [(2015, 0.69), (2041, 0.69)]
    assert path("FR") == [(int(r[9]), float(r[11])) for r in rows if len(r) > 11 and r[8] == "FR" and r[9].isdigit()]
    assert N.extension_steps(out)[1] == 0                                              # rerunning adds nothing


def test_interconnection_target_reaches_ireland():
    """UC_Interconn_INV_MS_15pct weights each country's interconnectors against 0.1 x its generating capacity; Ireland's
    coefficient (0.53) sat after an empty column past UK's, outside the table for Veda (the published DD) and xl2times:
    Ireland's side had no interconnector and its requirement was all UC slack (5.8 over 2030-2060). The column is moved
    into the table (datapipe/build/trade.py, docs/data/phase1.md section 102)"""
    import csv
    from datapipe.build import trade as T
    rows = list(csv.reader(open(T.ROOT / "model" / "veda" / T.INTERCONNECTION, newline="", encoding="utf-8")))
    out, moved = T.interconnection_target(rows)
    assert moved == ["IE"]
    head = out[4]
    k = head.index("IE")
    assert head[k - 1] == "UK" and float(out[5][k]) == pytest.approx(0.5333, abs=1e-4)
    assert "IE" not in head[k + 1:] and out[5][k + 1] == ""
    assert T.interconnection_target(out)[1] == []                                     # rerunning moves nothing
    # Ireland out of the target's regions, as the sheet's note says (islands and non-EU; NetZero's Irish wind took it
    # past its links' potential: slack in 2050-2060; section 122)
    sets = next(c for r in out for c in r if c.strip().startswith("~UC_SETS:") and "R_E:" in c)
    regs = [g.strip() for g in sets.split("R_E:")[1].split(",")]
    assert "IE" not in regs and "DE" in regs and "UK" in regs and len(regs) == 25


def test_steel_share_floors_follow_the_routes():
    """Scen_UC-IND's crude-steel share floors (0.97 x the template's base share of each route) were UC slack once the
    routes followed JRC-IDEES: Italy's converters fell from 38 to 18 % of its steel. A floor is lowered with its route's
    share, never raised (its basis is not exactly the share: Germany's converters 0.306 against 0.30).
    datapipe/build/ind.py, docs/data/phase1.md section 103"""
    import csv
    from datapipe.build import ind
    r = ind.route_ratios(ind.outputs(2019))
    assert r[("IT", "BOF")] == pytest.approx(0.473, abs=0.001) and r[("DE", "BOF")] > 1
    rows = list(csv.reader(open(ind.ROOT / "model" / "veda" / ind.FLOORS, newline="", encoding="utf-8")))
    out, n = ind.route_floors(rows, r)
    head = next(x for x in out if x and x[0] == "UC_N")
    bfu = lambda rr: next(x for x in rr if x and x[0] == "TUC_Istruc_CST-BFU")
    it, de = head.index("IT"), head.index("DE")
    assert float(bfu(out)[it]) == pytest.approx(float(bfu(rows)[it]) * r[("IT", "BOF")])
    assert bfu(out)[de] == bfu(rows)[de]                                              # Germany's grew: kept
    assert n > 0 and ind.route_floors(rows, {})[1] == 0


def test_agriculture_projection_through_its_2019_base():
    """Agriculture's demand has no COM_PROJ in the base year, and demand.py kept its projection as published: every
    country's agriculture followed the 2010 Reference's level (Germany 33 PJ in 2020 against JRC-IDEES's 153 and
    Eurostat's 150; the gate's agriculture 9 of 56 cells within 5 %). Its 2019 base is now JRC-IDEES's (EU-27) or
    Eurostat's (the UK, Norway), and the projection passes through it (datapipe/build/demand.py, phase1.md section 105)"""
    import csv
    from datapipe.build import demand as D
    a = D.agriculture_demands()
    assert a[("DE", D.AGRICULTURE)] == pytest.approx(147.0, abs=0.2)                 # reconciled (section 107)
    assert a[("NO", D.AGRICULTURE)] == pytest.approx(13.6, abs=0.1) and ("CH", D.AGRICULTURE) not in a.index
    rows = list(csv.reader(open(D.TARGET / "Projection.csv", newline="", encoding="utf-8")))
    head = next(r for r in rows if "AT" in r and "DE" in r)
    v2020 = next(r for r in rows if len(r) > 4 and r[4] == "AGR_Agr_For_Fis" and r[3] == "2020")
    assert float(v2020[head.index("DE")]) == pytest.approx(147.3, abs=0.5)               # through 147.0 in 2019
    assert float(v2020[head.index("CH")]) == pytest.approx(6.84, abs=0.01)               # kept as published


def test_aluminium_routes_on_jrc_idees():
    """IAL's aluminium routes were hard-coded 2010 shares: Poland 25 % Hall-Heroult (no primary smelter since 2009;
    JRC-IDEES: all secondary), Greece 5 % and Sweden 15 % primary (JRC-IDEES: all), Slovakia 60 % inert anodes (not
    commercial); the route floors (TUC_Istruc_ALU-*) were UC slack. Primary and secondary now follow JRC-IDEES, inert
    anodes 0 in the base year, the floors lowered with the routes (datapipe/build/ind.py, phase1.md section 106)"""
    import csv
    from datapipe.build import ind
    o = ind.outputs(2019)
    t = ind.aluminium_table(o)
    assert t["PL"][2]["RCY"] == pytest.approx(1.0) and t["PL"][2]["HHREG"] == 0
    assert t["EL"][2]["HHREG"] == pytest.approx(1.0) and all(t[c][2]["INERT"] == 0 for c in t)
    de = t["DE"][2]
    assert de["HHREG"] + de["HHPF"] == pytest.approx(508 / 1200, rel=1e-6)
    assert de["HHPF"] / de["HHREG"] == pytest.approx(0.1345 / 0.06, rel=1e-6)                # the template's split
    rows = list(csv.reader(open(ind.ROOT / "model" / "veda" / ind.AL_FLOORS, newline="", encoding="utf-8")))
    out, n = ind.aluminium_floors(rows, o)
    head = next(r for r in out if r and r[0] == "UC_N")
    hhe = lambda rr: next(r for r in rr if r and r[0] == "TUC_Istruc_ALU-HHE")
    k = head.index("PL")
    assert float(hhe(rows)[k]) < 0 and float(hhe(out)[k]) == 0                               # no smelter, no floor
    assert n > 0 and ind.aluminium_floors(out, o)[1] <= n


def test_agriculture_fuels_reconciled_with_eurostat():
    """JRC-IDEES's agriculture burns "NG_BIOGAS" and "DIESEL_LIQBIO", which the template's fuels put on AGRGAS and
    AGRDST: Germany's gas came out 3.18 x Eurostat's natural gas (23.5 of its 34.3 PJ are biogas) and its bioenergy 0.13
    x; Denmark's whole agriculture 30 PJ against Eurostat's 24. NG_BIOGAS is split by Eurostat's ratio, the biogas
    burnt as AGRBIO in the specific heat uses, every carrier scaled to Eurostat's FC_OTH_AF_E (datapipe/build/agr.py,
    phase1.md section 107)"""
    from datapipe.build import agr
    e = agr.eurostat_agriculture(2019)
    d, uses, fuels = agr.from_jrc_idees(2019)
    heat = fuels["HEAT_USE"]
    assert heat.at["AGRBIO", "DE"] * agr.KTOE_PJ == pytest.approx(25.1, abs=0.2)             # biomass 4.2 + biogas 20.9
    assert heat.at["AGRGAS", "DE"] == pytest.approx(0.0, abs=1e-9)
    assert d["DK"] == pytest.approx(e.loc["DK"].sum() * agr.KTOE_PJ, rel=1e-4)                # 30.0 -> 24.3 (solar, geothermal as given)
    raw = agr.from_jrc_idees(2019, eurostat=False)[0]
    assert raw["DE"] == pytest.approx(153.1, abs=0.1)                                         # the template path unchanged


def test_gate_transport_without_pipelines():
    """Eurostat's transport includes pipeline transport (FC_TRA_PIPE_E: the gas compressors, Germany 26.8 PJ), which the
    model does not represent (its pipelines' own use is a small supply-side coefficient on part of the gas, and making
    it carry the compressors gave 6-33 % of that throughput: the transit is not in the model). The gate's transport
    leaves pipeline transport out on Eurostat's side (datapipe/validate.py WITHOUT; phase1.md section 108)"""
    from datapipe import validate as v
    assert v.WITHOUT == {"Transport": ["FC_TRA_PIPE_E"]}
    assert "FC_TRA_PIPE_E" not in v.SECTORS["Transport"]


def test_agriculture_uk_norway_on_a_proxy():
    """The UK's and Norway's agriculture (in Eurostat, not in JRC-IDEES) kept the template's end-use and fuel split
    (Norway's electricity 0.13 x Eurostat, the UK's oil 0.52 x); they take a proxy's structure (France's, Sweden's)
    reconciled with their own Eurostat totals, the proxy's solar and geothermal not borrowed, a carrier Eurostat has
    none of dropped (Sweden's biomass for Norway). datapipe/build/agr.py PROXY, phase1.md section 109"""
    from datapipe.build import agr
    d, uses, fuels = agr.from_jrc_idees(2019)
    e = agr.eurostat_agriculture(2019) * agr.KTOE_PJ
    assert d["NO"] == pytest.approx(e.loc["NO"].sum(), rel=1e-3)                  # 13.6 PJ, no biomass
    assert d["UK"] == pytest.approx(e.loc["UK"].sum(), rel=0.02)
    assert "CH" not in d.index and agr.PROXY == {"UK": "FR", "NO": "SE"}


def test_netzero_structure_floors_from_2030():
    """NetZero took UC slack on three industry structure floors (primary aluminium 2025-2060, inert anodes 2035-2060,
    mechanical pulp 2050) that the published NetZero never kept (its UC slack was free): from 2030 their output
    coefficient is 0 in a sheet of Scen_Z_DAC_Limit, a scenario only NetZero reads, after Scen_UC-IND; BAU keeps them
    (datapipe/build/netzero.py, docs/data/phase1.md section 117)"""
    import csv
    import json
    from datapipe.build import netzero as Z
    rows = list(csv.reader(open(Z.V5 / Z.BOOK / Z.SHEET, newline="", encoding="utf-8")))
    head = next(r for r in rows if r and r[0] == "UC_N")
    body = [r for r in rows[rows.index(head) + 1:] if r and r[0]]
    assert {(r[0], r[1], r[2]) for r in body} == {(uc, c, str(y)) for uc, c in Z.RELAX.items() for y in Z.YEARS}
    assert all(v == "0" for r in body for v in r[3:]) and {"DE", "SE", "UK", "CH"} <= set(head)
    book = json.loads((Z.V5 / Z.BOOK / "_workbook.json").read_text())
    assert any(s["csv"] == Z.SHEET for s in book["sheets"])
    # a scenario of NetZero's list only, read after Scen_UC-IND
    import re
    bau = (Z.ROOT / "TIMES-OS-models/JRC-EU-TIMES/JRC_BAU").glob("*.run")
    nz = (Z.ROOT / "TIMES-OS-models/JRC-EU-TIMES/JRC_NetZero").glob("*.run")
    scen = lambda p: re.findall(r"(?im)^\$BATINCLUDE\s+(\S+)\.dd", next(p).read_text(errors="ignore").lower())
    nz, bau = scen(nz), scen(bau)
    assert "z_dac_limit" in nz and "z_dac_limit" not in bau and nz.index("z_dac_limit") > nz.index("uc-ind")


def test_no_steel_gas_plants_without_furnaces():
    """Norway (no blast furnace) built 0.11 GW of a steel-gas power plant with CO2 capture (EUSTIISGASCS101) in the
    fifty-first NetZero and fed it with dummy top-gas-recycling gas (ELCBFT, 2.3 PJ in 2050-2060). The steel-gas plants
    get no new capacity (NCAP_BND UP 0, extrapolated) in the regions whose blast furnaces have no stock
    (datapipe/build/steelgas.py, docs/data/phase1.md section 118)"""
    import csv
    import json
    from datapipe.build import steelgas as G
    regions = G.without_furnaces()
    assert {"NO", "IE", "DK", "PT", "CH"} <= set(regions) and not {"DE", "AT", "FR", "SE"} & set(regions)
    rows = list(csv.reader(open(G.V5 / G.BOOK / G.SHEET, newline="", encoding="utf-8")))
    head = rows[1]
    assert rows[0][1] == "~TFM_INS" and head[6:] == regions
    bound = next(r for r in rows if len(r) > 4 and r[4] == "2019")
    option = next(r for r in rows if len(r) > 4 and r[4] == "0")
    assert bound[2:6] == ["UP", "NCAP_BND", "2019", G.PLANTS] and set(bound[6:]) == {"0"} and set(option[6:]) == {"5"}
    book = json.loads((G.V5 / G.BOOK / "_workbook.json").read_text())
    assert [s["csv"] for s in book["sheets"]].count(G.SHEET) == 1 and any(s["csv"] == "INS.csv" for s in book["sheets"])


def test_calibration_years_free_of_structural_shares(tmp_path):
    """The fifty-second BAU's UC slack in 2019-2023 besides the UK's fleet: Finland's 2001-era caps on the fossil share
    of industry's machine drive (S_ICHM 8 %: the 2019 balance gives 17 %), Lithuania's minimum share of centralised
    electricity in industry (2023) and the plug-in hybrids' charging links (2020). They apply after the calibration
    years now (model/v5/uc_rebase.csv, skip_until; docs/data/phase1.md section 119)."""
    import csv
    from datapipe.veda import run_folder
    rules = {r["uc"]: r for r in csv.DictReader(open(run_folder.UC_REBASE, newline="", encoding="utf-8"))}
    for uc in ("S_ICHM", "S_INFM", "S_INMM", "S_IOIM"):
        assert rules[uc]["action"] == "skip_until:2023" and rules[uc]["regions"] == "FI"
    assert rules["TUC_MINSHAREOFCENELCININDELC"]["regions"] == "LT"
    assert rules["UC_TRABATCHGSTN_LNKTO_EVS_PIH"]["action"] == "skip_until:2020"
    assert all(r["reason"].strip() == r["reason"] and r["reason"] for r in rules.values())
    dd = tmp_path / "output.dd"
    dd.write_text("SET UC_R_EACH\n/\n'FI'.'S_ICHM'\n'LT'.'TUC_MINSHAREOFCENELCININDELC'\n"
                  "'DE'.'TUC_MINSHAREOFCENELCININDELC'\n/;\n")
    got = run_folder.skip_start_year(dd, [2019, 2020, 2023, 2025, 2030])
    assert "'FI'.'S_ICHM'.'2025'" in got and "'FI'.'S_ICHM'.'2023'" not in got
    assert "'LT'.'TUC_MINSHAREOFCENELCININDELC'.'2025'" in got
    assert not any("'DE'.'TUC_MINSHAREOFCENELCININDELC'" in g for g in got)                    # Lithuania only


def test_kilns_cover_the_clinker():
    """The kilns (ICMDRYPRD00) were sized 1:1 on the cement output, short where the clinker share exceeds 1 after the
    slag cap: Portugal 1.028 t per t, 0.12 Mt of dummy clinker in 2019. They now give at least 1.01 x the existing
    cement's clinker; a country without kilns keeps none (Iceland; datapipe/build/cement.py, phase1.md section 120)"""
    import csv
    from datapipe.build import cement as C
    rows = list(csv.reader(open(C.ICM, newline="", encoding="utf-8")))
    head, t = C._table(rows)
    v = lambda key, c: C._value(t[key], head, c)
    for c in ("PT", "DE", "ES", "IE"):
        k = v(("ICMFINPRO00", "INPUT", "MCMCLK"), c) or v(("ICMFINPRO00", "INPUT", "MCMCLK"), "2010")
        assert (v(("ICMDRYPRD00", "STOCK", "-"), c) or 0.0) >= C.KILN_MARGIN * v(("ICMFINPRO00", "STOCK", "-"), c) * k - 1e-6, c
    assert not v(("ICMDRYPRD00", "STOCK", "-"), "IS")
    assert C.kilns(rows)[1] == {}                                       # once


def test_industry_solids_without_a_floor():
    """The corridor's industry solids LO (min(B, FC_IND_E + TI_BF_E)) took Eurostat's ferro-alloy reductants in
    Norway (24.2 PJ), which the model has no solid-fuel user for: its finishing mills over-produced steel on dummy crude
    steel to burn them. Dropped in every region, the fast case's gate and industry cells did not move: the base-year LO
    of INDFINSOLID is 0 (calibration.NO_LO, drop_lo; docs/data/phase1.md section 121)"""
    import csv
    import pandas as pd
    from datapipe.build import calibration as c
    written = list(csv.reader(open(c.TARGET / c.SHEET, newline="", encoding="utf-8")))
    assert c.drop_lo(written)[1] == 0                                    # done, and once
    lo = [r[b + 5] for b in c.blocks(written) for r in written[4:]
          if len(r) > b + 7 and r[b + 3] == "COM_BNDPRD" and r[b + 4] == "LO" and r[b + 2] == "INDFINSOLID"]
    assert lo and all(v in ("0", "") for v in lo)
    rows = list(csv.reader(open(c.SOURCE / c.SHEET)))
    out, _ = c.rewrite_on_base_year(rows, pd.Series({("NO", "INDFINSOLID"): 30.0, ("NO", "TRAFINOIL"): 100.0}), 2019,
                                    regions={"NO"})
    for b in c.blocks(out):
        for r in out[4:]:
            if len(r) > b + 7 and r[b] == "NO" and r[b + 3] == "COM_BNDPRD" and r[b + 4] == "LO" and r[b + 5]:
                assert (r[b + 5] == "0") == (r[b + 2] == "INDFINSOLID"), r[b + 2]


def test_vehicle_fuel_caps_outside_jrc_idees_from_2023(tmp_path):
    """The LPG and CNG shares of cars, buses and vans are capped at their 2011 values in the countries JRC-IDEES lacks
    (tra.py re-bases the EU-27's on the 2019 fleet): the UK's template fleet gives exactly its 2019 car demand at full
    availability, with 0.21 % LPG against the cap's 0.09 %: 1.2 units of UC slack in 2019. As the gasoline floor
    there, these caps apply from 2023 in CH, IS, NO and UK (uc_rebase.csv; docs/data/phase1.md section 123)"""
    from datapipe.veda import run_folder
    dd = tmp_path / "output.dd"
    dd.write_text("SET UC_R_EACH\n/\n'UK'.'TUC_TRA_CAR-LPG'\n'UK'.'TUC_TRA_BUS-CNG'\n'DE'.'TUC_TRA_CAR-LPG'\n/;\n")
    got = run_folder.skip_start_year(dd, [2019, 2020, 2023, 2025])
    assert "'UK'.'TUC_TRA_CAR-LPG'.'2023'" in got and "'UK'.'TUC_TRA_CAR-LPG'.'2020'" not in got
    assert "'UK'.'TUC_TRA_BUS-CNG'.'2025'" in got
    assert not any("'DE'." in g for g in got)                                     # the EU-27 keep theirs


def test_milestone_demands_on_eurostat():
    """The 2016 Reference's path through 2019 had no COVID year nor energy crisis (2020's transport 1.12 x Eurostat,
    2023's industry 1.05): each demand's value in the calibration years after 2019 (D12: 2023, and 2025 on 2024's) is
    its 2019 base times its balance line's change in Eurostat, 2023 in a row of its own, 2025 in the projection's;
    without a statistic (the UK after 2019) the projection stays, 2023 between 2020 and 2025 (datapipe/build/demand.py
    milestones; docs/data/phase1.md sections 124, 126)"""
    import pandas as pd
    from datapipe.build import demand as D
    assert D.MILESTONES == {2023: 2023, 2025: 2024}
    rows = [[], ["~TFM_DINS"], ["TimeSlice", "LimType", "Attribute", "Year", "Cset_CN", "DE", "UK"],
            ["", "", "COM_PROJ", "2020", "TCar", "100", "50"], ["", "", "COM_PROJ", "2025", "TCar", "110", "60"],
            ["", "", "COM_PROJ", "2030", "TCar", "120", "70"]]
    base = pd.Series({("DE", "TCAR"): 90.0, ("UK", "TCAR"): 48.0})
    out, n = D.milestones(rows, base, {("DE", "TCar", 2023): 0.95, ("DE", "TCar", 2025): 0.97})
    get = lambda y: next(r for r in out if len(r) > 4 and r[3] == y and r[4] == "TCar")
    assert n == 2 and float(get("2023")[5]) == pytest.approx(85.5) and float(get("2025")[5]) == pytest.approx(87.3)
    assert float(get("2020")[5]) == 100 and float(get("2030")[5]) == 120                   # the projection's
    assert float(get("2023")[6]) == pytest.approx(50 + 10 * 3 / 5) and float(get("2025")[6]) == 60    # the UK
    assert sum(1 for r in out if len(r) > 4 and r[4] == "TCar") == 4
    ix = D.milestone_index()
    assert ("UK", "TCar", 2023) not in ix and 0.85 < ix[("DE", "TCar", 2023)] < 1.0
    # 2025 is 2024's change since 2019
    assert ix[("DE", "TCar", 2025)] == pytest.approx(D.milestone_index(years={2024: 2024})[("DE", "TCar", 2024)])
    assert 0.3 <= D.milestone_index(years=(2020,))[("DE", "TAvi_Pas_Intra-EU", 2020)] < 0.6


def test_household_heat_on_the_years_weather():
    """The households' weather adjustment (Adj_*-SpHeat's efficiency: the heaters' output into the dwellings' need)
    kept 2019's in every later year, so 2020 and 2023 heated as 2019 (households 0.95 x Eurostat in both): in the
    calibration years after 2019 it is 2019's x HDD 2019 / HDD of the year (2025: 2024's), back to 2019's in 2030
    (datapipe/build/weather.py; sections 125, 126)"""
    import csv
    from datapipe.build import weather as W
    # (built, not in the build's order: the households were already below Eurostat in 2020 and 2023 without it)
    eff = W.base_efficiency(list(csv.reader(open(W.V5 / W.HEAT, newline="", encoding="utf-8"))))
    hdd = W.hdd()
    rows = W.sheet(eff, hdd)[0]
    head = rows[1]
    get = lambda y, c: float(next(r for r in rows if len(r) > 4 and r[4] == str(y))[head.index(c)])
    assert get(2023, "FR") == pytest.approx(eff["FR"] * hdd.at["FR", 2019] / hdd.at["FR", 2023], rel=1e-5)
    # (D12) 2025 on 2024's weather, as on 2024's statistics; back to 2019's in 2030
    assert get(2025, "DE") == pytest.approx(eff["DE"] * hdd.at["DE", 2019] / hdd.at["DE", 2024], rel=1e-5)
    assert get(2030, "DE") == pytest.approx(eff["DE"], rel=1e-5) and rows[2][3] == "EFF" and rows[2][5] == "Adj_*-SpHeat"


def test_gate_holds_2025_to_2024():
    """Decision D12 (docs/data/phase1.md section 126): the model's 2025 is compared with Eurostat's 2024 until 2025 is
    published (datapipe.validate, column stat_year), industry in 2024's old blast-furnace convention too; --own-years
    compares each milestone with its own year only"""
    from datapipe import validate as v
    assert v.held_years() == {2025: 2024} and v.held_years(own=True) == {}
    a = v.industry_old_convention([2025], {2025: 2024})
    b = v.industry_old_convention([2024])
    assert a["year"].unique().tolist() == [2025] and len(a) == len(b)
    assert a["eurostat_twh"].sum() == pytest.approx(b["eurostat_twh"].sum())


def test_capacity_types_and_eurostat():
    """the power fleet against Eurostat's capacities (datapipe/capacity.py, docs/data/phase1.md section 127): a
    generator's type from its main input or its name, resource supplies and gas deliveries out, Eurostat's net
    capacity of all operators in GW, 2025 on 2024's (D12), wind as one type before Eurostat's split"""
    from datapipe import capacity as C
    assert C.kind("EEPP_PV", "ELCSOL") == "Solar PV" and C.kind("EEPP_CSP", "ELCSOL") == "Solar thermal"
    assert C.kind("EEPP_WINDOFF", "ELCWIN") == "Wind offshore" and C.kind("EUWINONH01", "ELCWIN") == "Wind onshore"
    assert C.kind("ENDE_ISAR-2_KKI2_00", None) == "Nuclear" and C.kind("ELCWIN00", "RENWIN") is None
    assert C.kind("ECHP_NATURALGAS_CCGT", "ELCGAS") == "Gas" and C.kind("ECHP_LIGNITE_THERMAL", "ELCCOL") == "Coal"
    assert C.kind("CHPAUTOGENBLQ00", "INDBLQ") == "Bio and waste" and C.kind("EEPP_HFO_THERMAL", "ELCHFO") == "Oil"
    assert C.kind("EEHP_DISTHEATING", "ELCGAS") is None
    e = C.eurostat_capacity({2023: 2023, 2025: 2024}).set_index(["region", "year", "type"])["eurostat_gw"]
    assert e[("DE", 2025, "Solar PV")] == pytest.approx(91.204) and e[("DE", 2023, "Wind onshore")] == pytest.approx(60.965)
    assert e[("DE", 2023, "Hydro")] == pytest.approx((4566 + 1040) / 1000)
    w = C.eurostat_capacity({2019: 2019}).set_index(["region", "type"])["eurostat_gw"]
    assert w[("DE", "Wind")] == pytest.approx(60.742) and ("DE", "Wind onshore") not in w.index


def test_solar_and_wind_generation_on_eurostat():
    """the model built almost no PV or wind before 2030 (2023: 148 GW of PV against Eurostat's 247): each country's
    solar and wind generation is held to 0.95-1.05 x Eurostat's gross production in 2023 and 2025 (on 2024's; D12),
    as UC tables in Wind.csv's layout, nothing after 2025 (datapipe/build/generation.py; docs/data/phase1.md 127)"""
    import csv
    from datapipe.build import all as A, generation as G
    assert A.ORDER.index("generation") > A.ORDER.index("settings") and G.YEARS == {2023: 2023, 2025: 2024}
    p = G.production()
    assert p.at[("PV", "DE"), 2023] == pytest.approx(64299 * 0.0036) and p.at[("PV", "DE"), 2025] == pytest.approx(75379 * 0.0036)
    rows = list(csv.reader(open(G.V5 / G.BOOK / G.SHEET, newline="", encoding="utf-8")))
    tags = [r[2] for r in rows if len(r) > 2 and r[2].startswith("~UC_T")]
    assert tags == ["~UC_T: UC_RHSRT~LO"] * 2 + ["~UC_T: UC_RHSRT~UP"] * 2
    head = next(r for r in rows if r and r[0] == "UC_N")
    pv = {r[2]: r for r in rows if r and r[0] == "UC_CAL_GENPV"}
    up = {r[2]: r for r in rows if r and r[0] == "UC_CAL_GENPVUP"}
    assert pv["2023"][1] == "EEPP_PV,ECHP_PV,EUPVSOL*" and pv["2023"][3] == "1" and pv["2023"][4] == "1" and pv["2025"][4] == ""
    assert float(pv["2025"][head.index("DE")]) == pytest.approx(G.BANDS["PV"][0] * 75379 * 0.0036, rel=1e-6)
    assert float(up["2023"][head.index("DE")]) == pytest.approx(G.BANDS["PV"][1] * 64299 * 0.0036, rel=1e-6)
    assert pv["2023"][head.index("CH")] == "" and pv["2023"][head.index("UK")] == ""          # no statistics
    assert "2019" not in pv and "2030" not in pv
    # (section 130) wind within 0.85-1.15 (weather), nothing below 0.5 PJ (Iceland's wind); its potentials from 2030
    win = {r[2]: r for r in rows if r and r[0] == "UC_CAL_GENWINUP"}
    assert float(win["2025"][head.index("RO")]) == pytest.approx(G.BANDS["WIN"][1] * p.at[("WIN", "RO"), 2025], rel=1e-6)
    assert win["2023"][head.index("IS")] == "" and G.BANDS["WIN"] == (0.90, 1.10) and G.BANDS["PV"] == (0.98, 1.02)     # inside the gate's tolerance (section 138)
    from datapipe.veda import run_folder
    rules = {r["uc"]: r["action"] for r in csv.DictReader(open(run_folder.UC_REBASE, newline="", encoding="utf-8"))}
    assert rules["AU_ELC_WONCAP_*"] == rules["AU_ELC_WOFCAP_*"] == "skip_until:2025"
    # (section 138 item 14) the old target's floor made the charging stations push electricity through and discard it
    assert rules["TUC_EU-ELCTRANSCONS-R"] == "skip_until:2025" and rules["TUC_EU-BIOFUELTARGET*"] == "skip_until:2025"
    # (section 138 item 18) the "non increasing" import constraints are floors on the imports: dropped, as UC_FORECASTHEAT
    assert rules["UC_Coal_Imp_Growth"] == rules["UC_Oil_Imp_Growth"] == rules["UC_FORECASTHEAT"] == "drop"


def test_existing_fleet_kept_through_the_calibration_years():
    """the existing non-coal power and CHP plants retired early from 2023 (their retirement fixed at 0 only over
    2000-2020): Germany's gas CHP combined cycles 11.8 -> 2.2 GW in 2023, 19 GW of new ones built; now none retires
    before 2030 except coal and lignite (datapipe/build/retirement.py; docs/data/phase1.md section 127)"""
    import csv
    from datapipe.build import all as A, retirement as R
    assert A.ORDER.index("retirement") > A.ORDER.index("powerplants")
    rows = list(csv.reader(open(R.V5 / R.SHEET, newline="", encoding="utf-8")))
    again, n = R.rows_v5(rows)
    assert n == 0 and again == rows                                               # a rerun changes nothing
    head = next(r for r in rows if "Pset_CI" in r)
    fx = {r[head.index("Pset_CI")]: r[head.index("Year")] for r in rows[rows.index(head) + 1:]
          if len(r) > head.index("Pset_CI") and r[head.index("Attribute")] == "RCAP_BND" and r[head.index("LimType")] == "FX"}
    assert fx["-ELCSOL,-ELCWIN,-ELCCOH,-ELCCOL"] == "2000,2025" and fx["ELCCOH,ELCCOL"] == "2000,2020"
    assert fx["ELCSOL,ELCWIN"] == "2000,2030" and "-ELCSOL,-ELCWIN" not in fx


def test_road_electricity_on_eurostat():
    """the model's electric cars and vans took off from 2020 (road electricity 74 TWh in 2023 against Eurostat's 19):
    each country's road vehicles' electricity (TRAELC and TRAELC_EV into TRA_CAR/LCV/BUS/MOP/MOT/HDT_*, rail outside)
    within 0.95-1.05 x Eurostat's FC_TRA_ROAD_E in 2023 and 2025 (on 2024's; D12), nothing after 2025
    (datapipe/build/roadelc.py; docs/data/phase1.md section 127)"""
    import csv
    from datapipe.build import all as A, roadelc as R
    assert "roadelc" in A.ORDER and R.YEARS == {2023: 2023, 2025: 2024}
    e = R.road_electricity()
    assert e.at["DE", 2023] == pytest.approx(4.52 * 3.6, abs=0.05) and e.at["DE", 2025] == pytest.approx(5.91 * 3.6, abs=0.05)
    rows = list(csv.reader(open(R.V5 / R.BOOK / R.SHEET, newline="", encoding="utf-8")))
    head = next(r for r in rows if r and r[0] == "UC_N")
    lo = {r[3]: r for r in rows if r and r[0] == "UC_CAL_ROADELC"}
    up = {r[3]: r for r in rows if r and r[0] == "UC_CAL_ROADELCUP"}
    assert lo["2023"][1] == R.VEHICLES and "TRA_RAI" not in lo["2023"][1] and lo["2023"][2] == "TRAELC,TRAELC_EV"
    assert float(lo["2023"][head.index("DE")]) == pytest.approx(R.LOW * e.at["DE", 2023], rel=1e-6)
    assert float(up["2025"][head.index("DE")]) == pytest.approx(R.HIGH * e.at["DE", 2025] + R.PLUS, rel=1e-6)
    assert lo["2023"][head.index("UK")] == "" and lo["2023"][head.index("CH")] == "" and set(lo) == {"2023", "2025"}


def test_base_period_bounds_cover_its_end(tmp_path):
    """TIMES lets a process invest in the period that holds its START; since D12 the base period 2019 runs to 2021
    (halfway to 2023), and the first D12 fast case built 12 million dwelling retrofits of START 2020-2021 in 2019 (UC
    slack on the old stock's paths in 31 regions): the base-year rule bounds every technology with a START up to the
    base period's end (datapipe/veda/run_folder.py base_year_bounds; docs/data/phase1.md section 128)"""
    from datapipe.veda import run_folder
    dd = tmp_path / "output.dd"
    dd.write_text("PARAMETER\nNCAP_START ' '/\n'FR'.'RETRO20' 2020\n'FR'.'RETRO21' 2021\n'FR'.'TECH22' 2022\n/;\n"
                  "PARAMETER\nNCAP_COST ' '/\n'FR'.'2019'.'RETRO20'.'EUR10' 1\n'FR'.'2019'.'RETRO21'.'EUR10' 1\n"
                  "'FR'.'2019'.'TECH22'.'EUR10' 1\n/;\nSET TOP\n/\n/;\n")
    assert run_folder.base_year_bounds(dd, 2019) == []                                  # the start year alone
    assert sorted(run_folder.base_year_bounds(dd, 2019, 2021)) == ["'FR'.'2019'.'RETRO20'.'UP' 0", "'FR'.'2019'.'RETRO21'.'UP' 0"]


def test_old_dwelling_paths_start_after_the_base_period():
    """UCR_OldStock-* fix the old dwellings every second year (2018, 2020 ...) without an interpolation option, and
    TIMES migrates a point into the period that holds it: the base period 2019-2021 (D12) took 2020's value, one year of
    demolition below the stock (442 units of UC slack in 31 regions); they now apply from 2023 (uc_rebase.csv;
    docs/data/phase1.md section 128)"""
    import csv
    from datapipe.veda import run_folder
    rules = [r for r in csv.DictReader(open(run_folder.UC_REBASE, newline="", encoding="utf-8"))]
    rule = next(r for r in rules if r["uc"] == "UCR_OLDSTOCK-*")
    assert rule["action"] == "skip_start_year" and not rule["regions"]
    assert run_folder._rule("UCR_OLDSTOCK-FLAT", {r["uc"].upper() for r in rules}) == "UCR_OLDSTOCK-*"


def test_industry_gas_held_in_the_calibration_years():
    """the corridor held nothing in 2023 and 2025 (interpolated toward 2030's wide band): industry burned 0.77 x
    Eurostat's gas in 2023 and 0.72 x 2024's in 2025. Industry's gas is held both ways and its solids capped
    (datapipe/build/calibration.py milestone_bounds; docs/data/phase1.md section 130); since section 138 on INDGAS
    (natural gas alone), within 0.98-1.03 of the model's path (its 2019 value times Eurostat's change) and no longer
    of the range between Eurostat's value and the path: the corridor measures production and the gate consumption, and
    the floor at 0.95 x Eurostat showed 0.79 x in the gate for Germany, whose 2019 is at 1.01 (0.82 x together)"""
    import csv
    import pandas as pd
    from datapipe.build import calibration as c
    base = pd.Series({("DE", "INDGAS"): 110.0, ("DE", "INDFINSOLID"): 50.0, ("DE", "RSDGAS"): 9.0, ("DE", "RSDFINOIL"): 40.0,
                      ("DE", "RSDBIO"): 100.0})
    stats = {2019: pd.Series({("DE", "IND", "GASNAT"): 100.0, ("DE", "IND", "SOLID"): 50.0, ("DE", "RSD", "OIL"): 40.0,
                              ("DE", "RSD", "BIO"): 100.0}),
             2023: pd.Series({("DE", "IND", "GASNAT"): 90.0, ("DE", "IND", "SOLID"): 40.0, ("DE", "RSD", "OIL"): 34.0,
                              ("DE", "RSD", "BIO"): 90.0}),
             2025: pd.Series({("DE", "IND", "GASNAT"): 80.0})}
    b = c.milestone_bounds(base, stats)
    # the buildings' biomass may be in surplus: no production floor (it was met by throwing the fuel away), the floor
    # on what the sector's processes take, the cap on the production (section 138)
    assert b[("DE", "RSDBIO", "LO", 2023)] == 0.0 and b[("DE", "RSDBIO", "USE", 2023)] == pytest.approx(c.MS_BAND[0] * 90.0)
    assert b[("DE", "RSDBIO", "UP", 2023)] == pytest.approx(1.03 * 90.0) and ("DE", "INDGAS", "USE", 2023) not in b
    assert b[("DE", "INDGAS", "LO", 2023)] == pytest.approx(c.MS_BAND[0] * 99.0)                 # 110 x 0.9: the model's path
    assert b[("DE", "INDGAS", "UP", 2023)] == pytest.approx(1.03 * 99.0)                 # not 1.05 x max(99, 90)
    assert b[("DE", "INDFINSOLID", "UP", 2023)] == pytest.approx(1.03 * 40.0)
    assert b[("DE", "INDFINSOLID", "LO", 2023)] == 0.0 and ("DE", "INDFINSOLID", "UP", 2025) not in b   # section 133
    assert b[("DE", "RSDFINOIL", "LO", 2023)] == pytest.approx(c.MS_BAND[0] * 34.0)              # section 138: both ways
    assert b[("DE", "RSDFINOIL", "UP", 2023)] == pytest.approx(1.03 * 34.0)
    assert not any(k[1] == "RSDGAS" for k in b) and not any(k[3] == 2019 for k in b)
    # the bands are user constraints (the sixtieth regeneration was infeasible with them as hard bounds): UC_COMPRD on
    # the aggregate's production, UC_FLO on what the sector takes for the biomass; the insert table keeps only the
    # production floors at 0 that override the corridor's own interpolation
    rows = list(csv.reader(open(c.TARGET / c.MS_SHEET, newline="", encoding="utf-8")))
    head = rows[1]
    # every banded aggregate: the corridor's own floor, interpolated by TIMES between 2019 and 2030, bound under the
    # new caps (Germany's services' oil at exactly the interpolated floor, 108.9 PJ in 2023 against a cap of 69)
    assert {(r[2], r[4], r[5]) for r in rows[2:]} == {("LO", y, com) for com in c.MS_AGG for y in ("2023", "2025")}
    assert all(float(r[head.index("DE")]) == 0.0 for r in rows[2:]) and len(rows) == 2 + 2 * len(c.MS_AGG)
    bands = list(csv.reader(open(c.TARGET / c.BAND_SHEET, newline="", encoding="utf-8")))
    uh = next(r for r in bands if r and r[0] == "UC_N")
    tags = [r[5] for r in bands if len(r) > 5 and r[5].startswith("~UC_T")]
    assert tags == [f"~UC_T: UC_RHSRT~{lim}" for com in (*c.MS_AGG, *c.MS_FLO) for lim in (("UP",) if com in c.CAP_ONLY else ("LO", "UP"))]
    assert uh[:6] == ["UC_N", "Pset_PN", "Cset_CN", "Year", "UC_COMCON", "UC_RHSRT~LO~0"] and "UK" not in uh and "CH" not in uh
    rows_by: dict = {}
    for r in bands:
        if r and r[0].startswith("UC_CAL_"):
            rows_by.setdefault((r[0], r[3]), []).append(r)
    attrs = [r[4] for r in bands if r and r[0] == "UC_N"]                  # the tables in MS_AGG's order: LO, UP each
    assert attrs == [a for com in (*c.MS_AGG, *c.MS_FLO) for a in (("UC_COMCON",) if com in c.CAP_ONLY else
                                                   ("UC_FLO", "UC_FLO") if com in c.MS_UC or com in c.MS_FLO else
                                                   ("UC_COMCON", "UC_COMCON") if com in c.MS_CONS else ("UC_COMPRD", "UC_COMPRD"))]
    for com, (_, _, lims) in c.MS_AGG.items():
        assert lims == ("LO", "UP")
        for lim, suffix in (("LO", ""), ("UP", "UP")):
            if lim == "LO" and com in c.CAP_ONLY:                              # capped only in the calibration years (CAP_ONLY)
                assert (f"UC_CAL_{com}", "2023") not in rows_by and (f"UC_CAL_{com}", "2025") not in rows_by
                continue
            for y in ("2023", "2025"):
                rr = rows_by[(f"UC_CAL_{com}{suffix}", y)]
                r = rr[0]
                assert float(r[uh.index("DE")]) > 0 and all(x[2] in (com, *c.MS_CONS.get(com, ())) for x in rr)
                assert all((x[1], x[4]) == ((c.MS_UC[com][2] if com in c.MS_UC else "IRE"), "1") for x in rr)
                assert all(x[uh.index("DE")] == "" for x in rr[1:]) and len(rr) == len(c.MS_CONS.get(com, (com,)))
            assert rows_by[(f"UC_CAL_{com}{suffix}", "2025")][0][5] == "" and rows_by[(f"UC_CAL_{com}{suffix}", "2023")][0][5] == "1"
        if com not in (*c.CAP_ONLY, *c.MS_UC):
            assert float(rows_by[(f"UC_CAL_{com}", "2023")][0][uh.index("DE")]) < float(rows_by[(f"UC_CAL_{com}UP", "2023")][0][uh.index("DE")])
    # (section 138 item 17) the blenders' biofuel on its path: the certificates of the BLD* processes, one row per
    # table, the banded regions alone in the table's header
    i = next(k for k, r in enumerate(bands) if r and r[0] == "UC_CAL_TRABIO")
    hdr = bands[i - 1]
    assert hdr[:6] == ["UC_N", "Pset_PN", "Cset_CN", "Year", "UC_FLO", "UC_RHSRT~LO~0"] and set(hdr[6:]) <= set(uh[6:])
    assert "DE" in hdr[6:] and "FR" in hdr[6:] and not {"HR", "EL", "CY", "EE", "IS", "LV", "MT"} & set(hdr[6:])
    for uc in ("UC_CAL_TRABIO", "UC_CAL_TRABIOUP"):
        for y in ("2023", "2025"):
            rr = rows_by[(uc, y)]
            assert len(rr) == 1 and rr[0][:6] == [uc, "BLD*", "GREENCERT-FIN", y, "1", "1" if y == "2023" else ""]   # the option once
    f = c.model_base_flows("JRC_BAU_v5", 2019, "BLD*", "GREENCERT-FIN")
    e = {m: c.transport_bio(s) for m, s in c.CALIBRATION.items()}
    path = f["DE"] * e[2023]["DE"] / e[2019]["DE"]
    lo, hi = rows_by[("UC_CAL_TRABIO", "2023")][0], rows_by[("UC_CAL_TRABIOUP", "2023")][0]
    assert float(lo[hdr.index("DE")]) == pytest.approx(c.BIO_BAND[0] * path, rel=1e-6)
    assert float(hi[hdr.index("DE")]) == pytest.approx(c.BIO_BAND[1] * path, rel=1e-6)

    # (the sixty-fifth cycle) the buildings' gas, heat, coal and solar thermal heat and transport's gas on their paths,
    # on what is consumed; the solar on Eurostat's change of its solar thermal heat (RA410), a group of the buildings
    assert {"RSDGAS", "COMGAS", "RSDHET", "COMHET", "RSDCOA", "COMCOA", "RSDSOL", "COMSOL", "TRAGAS"} <= set(c.MS_AGG)
    assert all(c.MS_CONS[k] == (k,) for k in ("RSDGAS", "RSDSOL", "TRAGAS")) and c.BUILDINGS["SOL"] == ["RA410"]
    solar = rows_by[("UC_CAL_RSDSOL", "2023")][0][uh.index("DE")]
    e23, e19 = c.final_energy(2023), c.final_energy(2019)
    path_solar = c.model_base_year("JRC_BAU_v5")[("DE", "RSDSOL")] * e23[("DE", "RSD", "SOL")] / e19[("DE", "RSD", "SOL")]
    assert float(solar) == pytest.approx(c.MS_BAND[0] * path_solar, rel=1e-6) and float(rows_by[("UC_CAL_RSDSOLUP", "2023")][0][uh.index("DE")]) > float(solar)
    # the coal and transport's gas are capped only (the sixty-fifth fast case: their floors took 103 and 15 units of slack)
    assert c.CAP_ONLY == {"INDFINSOLID", "RSDCOA", "COMCOA", "TRAGAS"} and c.NO_LO == {"INDFINSOLID"}
    assert float(rows_by[("UC_CAL_RSDCOAUP", "2023")][0][uh.index("FR")]) > 0 and float(rows_by[("UC_CAL_TRAGASUP", "2023")][0][uh.index("DE")]) > 0
    assert ("UC_CAL_RSDCOA", "2023") not in rows_by and ("UC_CAL_TRAGAS", "2025") not in rows_by and ("UC_CAL_COMCOA", "2023") not in rows_by
    # (the sixty-second cycle) industry's oil on what is burnt: a row per member, the right-hand side on the first
    assert [x[2] for x in rows_by[("UC_CAL_INDFINOIL", "2023")]] == list(c.MS_CONS["INDFINOIL"]) and c.MS_CONS["INDGAS"] == ("INDGAS",)
    assert rows_by[("UC_CAL_INDFINOIL", "2023")][1][uh.index("DE")] == "" and float(rows_by[("UC_CAL_INDFINOIL", "2023")][0][uh.index("DE")]) > 150
    assert c.MS_UC == {"RSDBIO": ("RSD", "BIO", "R_ES-*"), "COMBIO": ("COM", "BIO", "C_ES-*")}
    book = json.load(open(c.TARGET / "_workbook.json"))
    listed = {sh["csv"] for sh in book["sheets"]}
    assert {c.BAND_SHEET, c.MS_SHEET} <= listed and c.UC_SHEET not in listed
    assert "UK" not in head and "CH" not in head                                            # no statistics after 2019
    # the annual cap on industry's gas is gone: 1.05 x Eurostat's gas with the derived gases, it sat under the path's
    # floor in nine countries (Italy 428 PJ against 541), and the run folder stops on a floor above a cap
    gas = list(csv.reader(open(c.TARGET / c.GAS_SHEET, newline="", encoding="utf-8")))
    gi = next(k for k, r in enumerate(gas) if "Region" in r and "2019" in r)
    ind = [r for r in gas[gi + 1:] if len(r) > 8 and r[2] == "INDGAS"]
    assert c.NO_CAP == {("GAS", "IND")} and len(ind) >= 29
    assert all(r[gas[gi].index(y)] == "" for r in ind for y in ("2019", "2023", "2025"))
    other = [r for r in gas[gi + 1:] if len(r) > 8 and r[2].strip() and r[2] != "INDGAS" and r[1] in head]
    assert sum(r[gas[gi].index("2023")].strip() != "" for r in other) > 20          # the other sectors keep theirs


def test_transport_oil_counts_the_biofuels_and_industry_oil_its_members(tmp_path):
    """section 138: the corridor's transport oil is the fossil oil and the liquid biofuels blended into it, as
    TRAFINOIL counts the blends whole (the floor sat at 0.95 x the fossil statistic with 85 % bio E85 meeting it);
    industry's oil (INDFINOIL, no bound before: no VAR_Comprd of its own) is the sum of its members' in a solved
    case, net of the dummy imports; an aggregate with a record of its own is not summed again over its members"""
    import pandas as pd
    from datapipe.build import calibration as c
    e = c.final_energy(2019)
    d = pd.read_parquet(c.EUROSTAT, columns=["nrg_bal", "siec", "geo", "time", "value"])
    d = d[(d["geo"] == "DE") & (d["time"].astype(int) == 2019)]
    v = d.groupby(["nrg_bal", "siec"])["value"].sum()
    fossil = (v.get(("FC_TRA_E", "O4000XBIO"), 0.0) + v.get(("INTAVI", "O4000XBIO"), 0.0)
              + v.get(("INTMARB", "O4000XBIO"), 0.0) - v.get(("INTMARB", "O4680"), 0.0)) / 1000
    bio = sum(v.get((b, s), 0.0) for b in ("FC_TRA_E", "INTAVI", "INTMARB") for s in c.BUILDINGS["OIL"]) / 1000
    assert 0.02 < bio / (fossil + bio) < 0.08 and e[("DE", "TRA", "OIL")] == pytest.approx(fossil + bio, rel=1e-9)
    assert e[("DE", "IND", "GAS")] == pytest.approx(e[("DE", "IND", "GASNAT")] + e[("DE", "IND", "GASDER")])
    assert e[("DE", "IND", "GASNAT")] < e[("DE", "IND", "GAS")]
    r = pd.DataFrame([("VAR_Comprd", "INDHFO", "-", "2019", "DE", 60.0), ("VAR_Comprd", "INDLFO", "-", "2019", "DE", 40.0),
                      ("VAR_FOut", "INDLFO", "IMPNRGZ", "2019", "DE", 5.0), ("VAR_Comprd", "INDFINGAS", "-", "2019", "DE", 100.0),
                      ("VAR_Comprd", "INDGAS", "-", "2019", "DE", 80.0), ("VAR_Comprd", "INDCOG", "-", "2019", "DE", 20.0),
                      ("VAR_Comprd", "INDLFO", "-", "2023", "DE", 30.0), ("VAR_Comprd", "INDHFO", "-", "2019", "FR", 1.0)],
                     columns=["attribute", "commodity", "process", "period", "region", "value"])
    r = pd.concat([r, pd.DataFrame([("VAR_Comprd", "INDFINOIL", "-", "2019", "FR", 0.0), ("VAR_Comprd", "INDFINOIL", "-", "2023", "DE", 50.0)],
                                   columns=r.columns)], ignore_index=True)      # a zero own record; a surplus read as its own
    case = tmp_path / "case"
    case.mkdir()
    r.to_parquet(case / "results.parquet")
    pd.DataFrame({"param": ["COM_AGG"] * 7, "d1": ["DE"] * 7, "d3": ["INDHFO", "INDLFO", "INDGAS", "INDCOG", "INDHFO", "INDLFO", "RSDOIL"],
                  "d4": ["INDFINOIL", "INDFINOIL", "INDFINGAS", "INDFINGAS", "INDFINOIL", "INDFINOIL", "RSDFINOIL"]}).to_parquet(
        case / "inputs_params.parquet")
    b = c.model_base_year("case", data=tmp_path)
    assert b[("DE", "INDFINOIL")] == pytest.approx(95.0) and ("DE", "INDFINOIL") in b.index
    assert b[("DE", "INDFINGAS")] == pytest.approx(100.0) and b[("DE", "INDGAS")] == pytest.approx(80.0)   # the members' sum: not 200
    assert b[("FR", "INDFINOIL")] == pytest.approx(1.0)                             # its own record of 0: the members' sum
    real = c.model_base_year("JRC_BAU_v5") if (c.ROOT / "data" / "JRC_BAU_v5").exists() else None
    if real is not None:
        assert real[("DE", "INDFINOIL")] == pytest.approx(170.4, abs=0.2) and real[("DE", "TRAFINOIL")] > 2500


def _tagged(sheet):
    """(table tag, row) for the rows of a UC sheet in the effort-sharing layout"""
    tag = None
    for r in sheet:
        if len(r) > 5 and r[5].startswith("~UC_T"):
            tag = r[5]
        elif len(r) > 5 and r[2]:
            yield tag, r


def test_e85_in_the_petrol_biofuel_band():
    """E85 (TRAGSLE85, a member of TRAFINOIL) met the new transport-oil floor outside the petrol band: Germany's E85
    blender took 6,166 kt of ethanol in 2025 on the fifty-ninth fast case, the gate's transport bioenergy 2.46 x
    Eurostat's. The E85 blender's certificates and its output are in UC_CAL_BIOGSL and UC_CAL_BIOUPGSL, with the
    petrol blender's coefficients (datapipe/build/calibration.py EXTRA_BLENDERS; docs/data/phase1.md section 138)"""
    import csv
    import pandas as pd
    from datapipe.build import calibration as c
    toy = pd.DataFrame({2019: [0.05, 0.06]}, index=pd.MultiIndex.from_tuples([("DSL", "DE"), ("GSL", "DE")], names=["blend", "country"]))
    rows = c.biofuel_sheet(toy, ["DE", "CH"], upper=toy)
    head = next(r for r in rows if "UC_N" in r)
    gsl = [r for r in rows if len(r) > 5 and r[2] == "UC_CAL_BIOGSL"]
    assert [(r[3], r[4]) for r in gsl] == [("BLDGSLSP95", "GREENCERT-FIN"), ("BLDGSLSP95", "TRAGSLSP95"),
                                           ("BLDGSLE85", "GREENCERT-FIN"), ("BLDGSLE85", "TRAGSLE85")]
    assert gsl[2][head.index("DE")] == "1" and gsl[2][head.index("CH")] == "" and gsl[2][-2:] == ["0", ""]   # the option once
    assert float(gsl[3][head.index("DE")]) == pytest.approx(-1.0 * 0.06) == float(gsl[1][head.index("DE")])
    assert not any(r[3] == "BLDGSLE85" and r[2].startswith("UC_CAL_BIODSL") for r in rows if len(r) > 4)
    sheet = list(csv.reader(open(c.TARGET / c.BIO_SHEET, newline="", encoding="utf-8")))
    tag, by = None, {}
    for r in sheet:
        if len(r) > 5 and r[5].startswith("~UC_T"):
            tag = r[5]
        elif len(r) > 5 and r[2] == "UC_CAL_BIOGSL" and r[4] == "TRAGSLE85":
            by[tag] = r
    hs = next(r for r in sheet if "UC_N" in r)
    assert set(by) == {"~UC_T: UC_FLO~2019~LO"}                   # the share bands are 2019's alone (section 138 item 17)
    sp95 = {(t, r[4]): r for t, r in _tagged(sheet) if r[2] == "UC_CAL_BIOGSL"}
    for tag, r in by.items():
        assert float(r[hs.index("DE")]) == pytest.approx(float(sp95[(tag, "TRAGSLSP95")][hs.index("DE")]))   # of its output, the same share
    up = {r[4]: r for t, r in _tagged(sheet) if r[2] == "UC_CAL_BIOUPGSL" and t == "~UC_T: UC_FLO~2019~UP"}
    assert float(up["TRAGSLE85"][hs.index("DE")]) == pytest.approx(float(up["TRAGSLSP95"][hs.index("DE")]))
    assert up["TRAGSLE85"][hs.index("UK")] == up["TRAGSLSP95"][hs.index("UK")] != ""      # the UK has 2019 statistics


def test_services_new_electricity_uses_at_the_stock_intensity():
    """The services' new appliances took the 2010 stock's efficiency from SubRES_30's update rows while the COM
    template's INPUT coefficients are 2019's: 1.2-6.8 times the stock's electricity per unit, and the sector's
    electricity rose on its own as the old stock retired (Germany 1.43 x Eurostat in 2025). The six update rows now
    carry the reciprocal of the base year's INPUT (datapipe/build/appliances.py; docs/data/phase1.md section 138)"""
    import csv
    from datapipe.build import all as A, appliances as P
    assert A.ORDER.index("com") < A.ORDER.index("appliances") < A.ORDER.index("dwellings")
    old, new = P.inputs(P.VEDA / P.TECH), P.inputs(P.V5 / P.TECH)
    assert new.at["NRbldg_BuildLight", "DE"] == pytest.approx(0.0390008847946337)
    assert old.at["NRbldg_BuildLight", "DE"] == pytest.approx(0.0865631238551332, abs=1e-6)
    upd = list(csv.reader(open(P.V5 / P.UPD, newline="", encoding="utf-8")))
    pub = list(csv.reader(open(P.VEDA / P.UPD, newline="", encoding="utf-8")))
    head = next(r for r in upd if "PSET_PN" in r and "Attribute" in r)
    rows = {r[0]: r for r in upd if r and r[0].startswith("NRbldg_") and "EFF" in r[:3]}
    pubs = {r[0]: r for r in pub if r and r[0].startswith("NRbldg_") and "EFF" in r[:3]}
    assert set(rows) == {f"NRbldg_{u}*" for u in P.USES} and len(upd) == len(pub)
    assert float(rows["NRbldg_Vent*"][head.index("DE")][1:]) == pytest.approx(1 / new.at["NRbldg_Vent", "DE"], rel=1e-9)
    # the template's own ratio kept: the published factor times the published coefficient, on the base year's stock
    for name, proc in P.USES.items():
        for g in ("DE", "AT", "ES", "LT"):
            k_new, k_pub = (float(r[head.index(g)][1:]) for r in (rows[f"NRbldg_{name}*"], pubs[f"NRbldg_{name}*"]))
            assert k_new * new.at[proc, g] == pytest.approx(k_pub * old.at[proc, g], rel=1e-9)
        assert rows[f"NRbldg_{name}*"][head.index("CH")] == pubs[f"NRbldg_{name}*"][head.index("CH")]      # not recalculated
    changed = [(i, j) for i, (x, y) in enumerate(zip(pub, upd)) for j, (u, v) in enumerate(zip(x, y)) if u != v]
    assert {i for i, _ in changed} == {i for i, r in enumerate(pub) if r and r[0].startswith("NRbldg_") and "EFF" in r[:3]}
    assert len({j for _, j in changed}) == 27                                                 # the EU-27
    again, f = P.rewrite_upd(pub, old, new)
    assert again == upd and int((f != 1).sum().sum()) == 27 * 6 and f.shape == (37, 6)
    # in the DD's terms: the fluorescent lighting system (relative EFF 1.1919 in SubRES_30's COM_Other) uses 0.84 of the
    # stock's 2019 electricity per unit, as the template meant it to against the stock of the base year
    k_new = float(rows["NRbldg_BuildLight*"][head.index("DE")][1:])
    assert abs(1 / (k_new * 1.1919 * new.at["NRbldg_BuildLight", "DE"]) - 1 / 1.1919) < 1e-9
    t = P.table()
    assert t.shape == (37, 6) and (t - 1.0).abs().max().max() < 1e-9 and P.table(P.VEDA / P.UPD).loc["DE"].max() > 6
    # the households' rows untouched: their coefficients are still the published ones
    other = lambda book: [r for r in book if not (r and r[0].startswith("NRbldg_") and "EFF" in r[:3])]
    assert other(pub) == other(upd)


def test_high_wind_potential_covers_history():
    """the calibration years hold wind to its generation and their turbines outlive 2025: Norway's high-wind onshore
    potential (1.2 GW in 2030) took 3.6 units of slack in the fifty-sixth BAU (Eurostat: 5.1 GW in 2024). From 2030 it is
    at least 1.15 x (what history built beyond the existing fleet, + half the fleet alive), the countries outside
    JRC-IDEES on the sheet's own existing fleet (datapipe/build/powerplants.py; docs/data/phase1.md section 131)"""
    import csv
    from datapipe.build import powerplants as P
    rows = list(csv.reader(open(P.ROOT / "model" / "v5" / "SuppXLS" / "Scen_UC_ElcPot" / "Wind.csv", newline="", encoding="utf-8")))
    head = next(r for r in rows if "UC_N" in r and "Year" in r)
    h30 = next(r for r in rows if len(r) > 2 and r[1] == "EUWINONH*" and r[2] == "2030")
    on = P.eurostat_onshore()
    outside = P.sheet_existing_onshore(list(csv.reader(open(P.WIND, newline="", encoding="utf-8"))))
    assert outside["NO"] == pytest.approx(1.1)
    assert float(h30[head.index("NO")]) == pytest.approx(1.15 * (on["NO"] - 1.1 + 0.5 * 1.1), rel=1e-5)
    assert float(h30[head.index("DE")]) >= 15.0                                 # Germany's template value kept
    toy = [["UC_N", "Pset_PN", "Year", "UC_CAP", "x", "NO"], ["AU_ELC_WONCAP_H", "EUWINONH*", "2020", "1", "15", "0.6"],
           ["", "EUWINONH*", "2030", "", "", "1.2"], ["AU_ELC_WONCAP_M", "EUWINONM*", "2030", "1", "", "1.2"]]
    import pandas as pd
    out, n = P.wind_potential_history(toy, pd.DataFrame(), {"NO": 5.0})
    assert n == 1 and out[1][5] == "0.6" and float(out[2][5]) == pytest.approx(1.15 * 5.0) and out[3][5] == "1.2"


def test_heat_pumps_on_eurostat_ambient_heat():
    """the buildings' ambient heat (the gate's: the electric heaters' heat beyond their electricity, Eurostat's RA600)
    was 92 TWh in the households' 2023 against 126: a UC per sector, UC_FLO +1 on the heat-pump families' space heat and
    -1 on their electricity, within 0.85-1.15 x Eurostat in 2023 and 2025 (on 2024's) (datapipe/build/heatpumps.py;
    docs/data/phase1.md section 132)"""
    import csv
    from datapipe.build import all as A, heatpumps as H
    assert "heatpumps" in A.ORDER and H.YEARS == {2023: 2023, 2025: 2024}
    e = H.ambient()
    assert e.at[("RSD", "FR"), 2023] == pytest.approx(46.33 * 3.6, abs=0.1)
    rows = list(csv.reader(open(H.V5 / H.BOOK / H.SHEET, newline="", encoding="utf-8")))
    head = next(r for r in rows if r and r[0] == "UC_N")
    rsd = [r for r in rows if r and r[0] == "UC_CAL_AMBRSD"]
    assert [(r[2], r[3], r[4]) for r in rsd] == [("R_ES-*-SPHEAT", "2023", "1"), ("RSDELC", "2023", "-1"),
                                                 ("RSDAHT,RSDGHT", "2023", "1"),
                                                 ("R_ES-*-SPHEAT", "2025", "1"), ("RSDELC", "2025", "-1"),
                                                 ("RSDAHT,RSDGHT", "2025", "1")]
    assert rsd[2][1] == "R_ES-*"                     # the new heat pumps' explicit ambient heat (section 134)
    assert float(rsd[0][head.index("FR")]) == pytest.approx(0.96 * e.at[("RSD", "FR"), 2023], rel=1e-6)   # inside the gate's tolerance (was 0.85: every cell on the floor)
    assert rsd[1][head.index("FR")] == "" and rsd[0][head.index("SE")] == ""          # Sweden reports none
    up = [r for r in rows if r and r[0] == "UC_CAL_AMBCOMUP"]
    assert up[0][1] == "C_ES-SH-*_ELC,C_ES-SH-*_ELC02,C_ES-SH-*_ELC03" and up[1][2] == "COMELC"


def test_services_heat_per_floor_area_on_eurostat():
    """the services' heat followed their 2019 intensity while Eurostat's services' fuels fell from 2019 to 2023 (Germany
    0.83): each building type's space and water heat per floor area in 2023 and 2025 (on 2024's) is 2019's times
    Eurostat's change over the floor area's growth (datapipe/build/services_heat.py; docs/data/phase1.md section 135)"""
    import csv
    from datapipe.build import all as A, services_heat as S
    assert A.ORDER.index("services_heat") > A.ORDER.index("dwellings")
    ix = S.thermal_index()
    assert ix[("DE", 2023)] == pytest.approx(0.83, abs=0.01) and ("UK", 2023) not in ix
    toy = [["", "Attribute", "Year", "CSET_CN", "DE"], ["", "COM_PROJ", "2019", "NR_Offic", "100"],
           ["", "COM_PROJ", "2060", "NR_Offic", "141"]]
    g = S.floor_growth(toy)
    assert g[("DE", "NR_Offic", 2023)] == pytest.approx(1.04) and g[("DE", "NR_Offic", 2025)] == pytest.approx(1.06)
    rows, n = S.sheet({("DE", "NRBLDG-OFFIC", "NR_ES-OF-SPHEAT"): 0.3}, {("DE", 2023): 0.832, ("DE", 2025): 0.5}, g)
    vals = {(r[4], r[6]): r[7] for r in rows[2:]}
    assert float(vals[("2023", "NR_ES-OF-SpHeat")]) == pytest.approx(0.3 * 0.832 / 1.04)
    assert float(vals[("2025", "NR_ES-OF-SpHeat")]) == pytest.approx(0.3 * 0.6)                 # clipped at 0.6
    assert vals[("2023", "NR_ES-OF-WatHeat")] == "" and rows[2][3] == "INPUT" and n == 2
    sheet = list(csv.reader(open(S.V5 / S.BOOK / S.SHEET, newline="", encoding="utf-8")))
    assert sheet[1][:7] == ["", "TimeSlice", "LimType", "Attribute", "Year", "Pset_PN", "Cset_CN"] and len(sheet) == 2 + 6 * 2 * 2


def test_agriculture_shares_and_transport_oil_in_the_calibration_years():
    """agriculture kept 2019's fuel mix (17 of 53 cells within 5 % in 2023): FLO_SHAR LO of its end uses and its two
    multi-fuel end uses' fuels in 2023 (JRC-IDEES 2023 on Eurostat 2023) and 2025 (on Eurostat 2024); transport's oil
    (TRAFINOIL, FX balances) held in the milestone corridor (datapipe/build/agr.py, calibration.py; section 137)"""
    import csv
    from datapipe.build import agr, calibration as c
    rows = list(csv.reader(open(agr.MS_BOOK / agr.MS_SHEET, newline="", encoding="utf-8")))
    head = rows[1]
    body = rows[2:]
    assert {r[4] for r in body} == {"2023", "2025"} and {r[3] for r in body} == {"FLO_SHAR"} and {r[2] for r in body} == {"LO"}
    assert {r[5] for r in body} == {"AGR_Agr_For_Fis-Tech", "AGR_Low_Ent_Het-Tech", "AGR_Spe_Het_Use-Tech"}
    at = head.index("AT")
    end_uses = [float(r[at]) for r in body if r[4] == "2023" and r[5] == "AGR_Agr_For_Fis-Tech" and r[at]]
    assert sum(end_uses) == pytest.approx(0.999, abs=1e-3)
    assert "CH" not in head and "UK" not in head and "NO" in head    # no Eurostat for the UK after 2019; Norway's proxy
    assert c.MS_AGG["TRAFINOIL"] == ("TRA", "OIL", ("LO", "UP"))
    bands = list(csv.reader(open(c.TARGET / c.BAND_SHEET, newline="", encoding="utf-8")))
    assert any(len(r) > 3 and r[0] == "UC_CAL_TRAFINOIL" and r[3] == "2025" for r in bands)     # a band as a UC (section 138)


def test_industry_gap_by_subsector():
    """datapipe.industry_gap: the industry's fuels by branch against Eurostat's (the old convention), the scope of
    the IND port (decision D11): on the sixty-fourth BAU's 2019 the paper branch burnt 35 PJ of biomass against
    Eurostat's 591, the other industries 771 PJ of gas against 1,339, steel 1,724 PJ of coal against 1,184"""
    import pandas as pd
    from datapipe import industry_gap as G
    assert G.BRANCH["IIS"] == ("steel", "B_101805") and G.BRANCH["INF"][0] == "nonferrous" and G.BRANCH["ICL"][0] == "chemicals"
    assert G.BRANCH["ICM"][0] == "minerals" and "IOI" not in G.BRANCH and "IND" not in G.BRANCH     # IOI: the others; IND*: the fuel techs, left out
    toy = pd.DataFrame([("DE", "paper", "Bioenergy", 35.0, 591.0, 0.06), ("FR", "paper", "Bioenergy", 0.0, 100.0, 0.0),
                        ("DE", "steel", "Coal", 900.0, 600.0, 1.5), ("DE", "steel", "Heat", 0.0, 0.0, float("nan"))],
                       columns=["region", "subsector", "carrier", "model", "eurostat", "ratio"])
    text = G.summary(toy)
    assert "paper" in text and "steel" in text and "Heat" not in text.splitlines()[-1]     # rows below 5 PJ left out
    assert G.summary(toy, regions=["FR"]).splitlines()[-1].split()[0] == "paper"
    if (G.ROOT / "data" / "JRC_BAU_v5" / "flows.parquet").exists():
        g = G.gap("JRC_BAU_v5")
        assert {"steel", "paper", "chemicals", "minerals", "nonferrous", "other"} <= set(g.subsector)
        t = g.groupby(["subsector", "carrier"])[["model", "eurostat"]].sum()
        assert t.loc[("steel", "Coal"), "model"] > 1000 and t.loc[("paper", "Bioenergy"), "model"] < 0.5 * t.loc[("paper", "Bioenergy"), "eurostat"]



def test_coke_ovens_activity_is_capped_not_fixed():
    """(phase1.md section 138 item 15) the SUP template's coke-oven table fixes the ovens' activity at the 2015 values
    and at a 2030 projection; with the base year 2019 TIMES held the 2015 level through the base period and interpolated
    it to 2030: coke over-produced against the 2019-2025 demand and discarded as supply coal (131 PJ in Poland in 2023),
    steel's coal 540 PJ above Eurostat in 2019. The v5 table caps it (LimType UP on every ACT_BND row)"""
    import csv
    from datapipe.build import sup

    def oven_rows(path):        # the coke-oven table's activity rows: ~FI_T layout (LimType, Year, Comm-IN-A, Comm-IN, TechName, ...)
        rows = list(csv.reader(open(path, newline="", encoding="utf-8")))
        return [r for r in rows if len(r) > 8 and r[6] == "ACT_BND"]        # the refinery table carries its ACT_BND in column 4

    act = oven_rows(sup.ROOT / "model" / "v5" / "VT_EUReg_SUP_V2p0" / "Builder.csv")
    old = oven_rows(sup.TEMPLATE / "VEDA_Tables.csv")
    assert len(act) >= 7 and {r[1] for r in act} >= {"2010", "2015", "2030", "2035"} and len({r[4] for r in act}) == 1
    assert {r[4] for r in act} == {r[4] for r in old}                     # the template's ovens, by the template's own spelling
    assert all(r[0] == "UP" for r in act if r[1] != "0")
    assert any(r[0] == "" for r in old if r[1] == "2030")            # the template's 2030 row: fixed (the table's tag)


def test_transport_biofuel_banded_on_its_path():
    """(section 138 item 17) the blenders' total biofuel within MS_BAND of its 2019 value x Eurostat's change in 2023 and
    2025 (flow_bounds: the certificates of the BLD* processes, the gate's statistic with the bunkers), no band where the
    statistic is below the gate's 1 TWh in a banded year; the share bands are 2019's alone. On the sixty-sixth every blend
    sat at its share floor and transport's bioenergy stood at 0.84-0.94 x Eurostat in 17 countries (5 of 22 cells)"""
    import pandas as pd
    from datapipe.build import calibration as c
    base = pd.Series({"DE": 109.2, "FR": 129.6, "HR": 2.6, "LT": 3.2, "UK": 17.0})
    stats = {2019: pd.Series({"DE": 112.2, "FR": 133.7, "HR": 2.6, "LT": 3.1}),
             2023: pd.Series({"DE": 124.8, "FR": 135.6, "HR": 0.01, "LT": 4.9}),
             2025: pd.Series({"DE": 108.9, "FR": 138.5, "HR": 0.02, "LT": 5.9})}
    b = c.flow_bounds("TRABIO", base, stats)
    assert c.BIO_BAND == (1.0, 1.03)                       # the floor on the path itself (France and Germany at 0.94 with 0.97)
    assert b[("DE", "TRABIO", "LO", 2023)] == pytest.approx(109.2 * 124.8 / 112.2)
    assert b[("FR", "TRABIO", "UP", 2025)] == pytest.approx(c.BIO_BAND[1] * 129.6 * 138.5 / 133.7)
    assert ("LT", "TRABIO", "LO", 2023) in b and b[("LT", "TRABIO", "LO", 2023)] == pytest.approx(3.2 * 4.9 / 3.1)
    assert not any(k[0] in ("HR", "UK") for k in b)            # a reporting gap below 1 TWh: no band; no statistic after 2019
    assert not any(k[3] == 2019 for k in b) and len(b) == 3 * 2 * 2                 # three regions, two milestones, two sides
    # the table: the blenders' certificates, the banded regions alone (a region of the header without a bound would read
    # "at most 0"); the other aggregates' tables keep the sheet's regions
    rows = c.band_sheet({**b, ("UK", "RSDGAS", "LO", 2023): 500.0, ("UK", "RSDGAS", "UP", 2023): 530.0}, ["DE", "FR", "HR", "LT", "UK"])
    i = next(k for k, r in enumerate(rows) if r and r[0] == "UC_CAL_TRABIO")
    assert rows[i - 1][:6] == ["UC_N", "Pset_PN", "Cset_CN", "Year", "UC_FLO", "UC_RHSRT~LO~0"] and rows[i - 1][6:] == ["DE", "FR", "LT"]
    assert rows[i][:6] == ["UC_CAL_TRABIO", "BLD*", "GREENCERT-FIN", "2023", "1", "1"] and float(rows[i][rows[i - 1].index("DE")]) > 0
    j = next(k for k, r in enumerate(rows) if r and r[0] == "UC_CAL_RSDGAS")
    assert rows[j - 1][6:] == ["DE", "FR", "HR", "LT", "UK"] and float(rows[j][rows[j - 1].index("UK")]) == 500.0
    assert c.MS_FLO == {"TRABIO": ("BLD*", "GREENCERT-FIN")} and c.BIO_MIN == 3.6 and c.BIO_LO_YEARS == (2019,) and c.BIO_UP_YEARS == (2019,)
    # the statistic is the gate's: the Eurostat balance of transport with its bunkers under the bioenergy codes
    s = c.transport_bio(2019)
    assert isinstance(s, pd.Series) and s["FR"] == pytest.approx(133.7, abs=0.1) and s["NL"] == pytest.approx(27.4, abs=0.1)
    assert c.transport_bio(2024)["FR"] > c.transport_bio(2019)["FR"] > 0 and "UK" not in c.transport_bio(2024)
    if (c.ROOT / "data" / "JRC_BAU_v5" / "results.parquet").exists():
        f = c.model_base_flows("JRC_BAU_v5", 2019, "BLD*", "GREENCERT-FIN")
        assert f["DE"] == pytest.approx(109.2, abs=0.5) and f["FR"] == pytest.approx(129.6, abs=0.5) and f["HR"] == pytest.approx(2.6, abs=0.2)
        fb = c.flow_bounds("TRABIO", f, {m: c.transport_bio(s) for m, s in c.CALIBRATION.items()})
        assert ("NL", "TRABIO", "LO", 2023) in fb and not any(k[0] in ("HR", "EL", "CY", "EE", "IS") for k in fb) and len({k[0] for k in fb}) == 22


def test_district_heat_plants_floored_in_2025_too():
    """(section 138 item 19) the heat-only district-heating plants (EEHP_DistHeating) are floored at Eurostat's heat
    output per year; the v5 table had the calibration years 2019-2023 (the template's five rows) and nothing in 2025:
    the model's output fell from 723 PJ in 2023 to 285 in 2025 against Eurostat's 717 in 2024, back to 793 in 2030.
    The 2023 rows are repeated for 2025 on 2024's statistics (decision D12): the activity floor and the fuel shares"""
    import csv
    from datapipe.build import elc
    rows = list(csv.reader(open(elc.ROOT / "model" / "v5" / "VT_EUReg_ELC_V2p0" / "Builder.csv", newline="", encoding="utf-8")))
    head = rows[1]
    act = [(k, r) for k, r in enumerate(rows) if len(r) > 8 and r[1] == "ACT_BND"]
    assert [r[3] for _, r in act] == ["2019", "2020", "2021", "2022", "2023", "2025"]
    assert act[4][0] + 1 == act[5][0]                                          # the 2025 row follows the 2023 one
    out = elc.heat_output(elc.nrg_bal_c(), (2023, 2024))
    k23, r23 = act[4]
    _, r25 = act[5]
    for c in ("DE", "PL", "FR"):
        assert abs(float(r25[head.index(c)]) - out.at[2024, c]) < 1e-6 and abs(float(r23[head.index(c)]) - out.at[2023, c]) < 1e-6
    assert abs(float(r25[head.index("DE")]) - 117.179) < 0.01 and float(r25[head.index("PL")]) < float(r23[head.index("PL")])
    y2025 = [r for r in rows[2:] if len(r) > 5 and r[3] == "2025"]
    y2023 = [r for r in rows[2:] if len(r) > 5 and r[3] == "2023"]
    assert len(y2025) == len(y2023) == 1 + len(elc.COMMODITY)                    # the floor and every fuel's share
    assert {r[5] for r in y2025 if r[1] != "ACT_BND"} == set(elc.COMMODITY.values())   # the share rows carry the fuel only
    # the stock delivers every calibrated year's floor: PASTI on the peak of 2019-2024 (Eurostat's 2024 output is above
    # the 2019-2023 peak in nine countries, Spain's 2.2 PJ against a stock of 0: the sixty-eighth cycle was infeasible)
    pasti = next(r for r in rows if len(r) > 6 and r[1] == "PASTI")
    for c in ("DE", "ES", "NL", "BG", "AT"):
        assert float(pasti[head.index(c)]) * elc.AFA * 31.536 >= float(r25[head.index(c)]) - 1e-6


def test_industry_port_heat_and_stocks_on_eurostat():
    """(section 138 item 20) the IND port's step 1: per branch group and country the demand process's heat coefficients
    (k) and the existing single-fuel units' stocks (the carriers' factors) so that the units burn Eurostat's fuel: the
    branch's use less what its other processes burn. k within 0.5-2 (Eurostat's chemicals gas is largely feedstock), the
    stocks delivering exactly the heat demanded (a 5 % margin), paper untouched"""
    import pandas as pd
    from datapipe.build import ind_port as P
    assert P.GROUP["other"] == ("IOIDEMAND00", "IOI.csv") and P.UNIT.match("IOIPRCGAS00") and P.UNIT.match("IOISTMELC00")
    assert not P.UNIT.match("IOIMCHGAS00") and not P.UNIT.match("IOIPRCGAS01") and P.PREFIX["IPP"] == "paper"
    assert (P.K_MIN, P.K_MAX) == (0.5, 2.0) and P.STOCK_MARGIN == 1.05
    # the table rewrite: the demand's heat coefficients times k, the fuel units' stocks times the carriers' factors,
    # the electric unit's stock and every other row untouched
    head = ["", "", "TechName", "Attribute", "CommName", "2010", "AT", "BE", "BG", "", "Service Demand", "AT"]
    rows = [head,
            ["", "", "IOIDEMAND00", "INPUT", "IOIPRC", "", "1.0", "2.0", "4.0", "", "", "9.0"],
            ["", "", "IOIDEMAND00", "INPUT", "IOIHTH", "", "1.0", "2.0", "4.0", "", "", "9.0"],
            ["", "", "IOIDEMAND00", "INPUT", "IOIELE", "", "1.0", "2.0", "4.0", "", "", "9.0"],
            ["", "", "IOIPRCGAS00", "STOCK", "-", "", "10.0", "0", "30.0", "", "", "9.0"],
            ["", "", "IOIPRCELC00", "STOCK", "-", "", "10.0", "20.0", "30.0", "", "", "9.0"],
            ["", "", "IOIPRCGAS01", "STOCK", "-", "", "10.0", "20.0", "30.0", "", "", "9.0"]]
    p = pd.DataFrame({"region": ["AT"] * 2 + ["BE"] * 2 + ["BG"] * 2, "group": ["other"] * 6,
                      "carrier": ["Natural gas", "Coal"] * 3, "k": [1.5, 1.5, 0.5, 0.5, 2.0, 2.0],
                      "factor": [2.1, 0.0, 1.05, float("nan"), 0.0, 3.15]})
    out, n = P.apply(rows, p)
    assert n == 2 * 3 + 2 == 8 and out[0] == head                    # two heat rows x three countries; the gas stock where it is not 0
    assert [float(out[1][i]) for i in (6, 7, 8)] == [1.5, 1.0, 8.0] and out[1][11] == "9.0"          # the heat: k only, the side table alone
    assert [out[2][i] for i in (6, 7, 8)] == ["1.5", "1.0", "8.0"] and [out[3][i] for i in (6, 7, 8)] == ["1.0", "2.0", "4.0"]
    assert float(out[4][6]) == pytest.approx(21.0) and out[4][7] == "0" and float(out[4][8]) == 0.0   # the gas stock: x 2.1, a 0 kept, x 0 (BG's gas factor)
    assert [out[5][i] for i in (6, 7, 8)] == ["10.0", "20.0", "30.0"] and out[6][6] == "10.0"       # the electric unit and the new one
    if (P.ROOT / "data" / "JRC_BAU_v5" / "results.parquet").exists():
        t = P.plan("JRC_BAU_v5")
        g = t.groupby(["region", "group"])
        assert t["k"].dropna().between(0.5, 2.0).all() and t["k"].notna().sum() > 100 and "paper" not in set(t["group"])
        delivered = (t["target"] * t["eff"]).groupby([t["region"], t["group"]]).sum()
        demanded = g["k"].first() * (g["heat"].first() + g["electric"].first()) - g["electric"].first()
        r = (delivered / demanded.where(demanded > 0)).dropna()
        assert len(r) > 60 and r.between(1 - 1e-6, 1 + 1e-6).all()                 # the stocks deliver the heat demanded
        f = t[t["units"] > 0]
        assert (f["factor"] >= 0).all() and ((f["units"] * f["factor"]) / P.STOCK_MARGIN - f["target"]).abs().max() < 1e-6
        eu = t.groupby(["group", "carrier"])[["eurostat", "model", "units", "target"]].sum()
        assert eu.loc[("other", "Natural gas"), "target"] > eu.loc[("other", "Natural gas"), "units"] > 0     # 1,339 / 1,037 / 935
        assert eu.loc[("other", "Natural gas"), "target"] < eu.loc[("other", "Natural gas"), "eurostat"]
