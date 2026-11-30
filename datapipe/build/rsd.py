"""VT_EUReg_RSD (docs/data/phase1.md section 6): the residential template recomputed by its own formulas
(datapipe.build.evaluate) after its JRC-IDEES 2015 inputs (2010 values, sheets "IDEES okt 2017" and
"IDEES okt 2017 template") are overwritten with JRC-IDEES 2023's for the base year, for the EU-27 (the others
keep the template's values until their sources are in). The 2015 labels map to the 2023 codes'
<kind>.<unit>.<country>.Res.HH.Thermal.<end use>.<system>.<fuel>: SYSTEM below.

    .venv/bin/python -m datapipe.build.rsd [--year 2019] [--write]
"""
import argparse
import sys
from pathlib import Path

import openpyxl
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
BOOK = ROOT / "veda-model" / "VT_EUReg_RSD_V2p0.xlsx"
RAW, TEMPLATE = "IDEES okt 2017", "IDEES okt 2017 template"
SYSTEM = {"solids": "Solids", "liquified petroleum gas (lpg)": "LPG", "lpg": "LPG",
          "gas/diesel oil incl. biofuels (gdo)": "Oil", "gdo and other liquids (incl. liq. bio.)": "Oil",
          "gases incl. biogas": "Gas", "gases": "Gas", "biomass and wastes": "Biomass", "geothermal energy": "Geo",
          "derived heat": "DistrHeat", "advanced electric heating": "AdvElc", "advanced el heating": "AdvElc",
          "conventional electric heating": "ConvElc", "electricity in circulation": "TotalCirculation",
          "solar": "Solar", "electricity": "Elc"}
END_USE = {"space heating": "SH", "cooling": "SC", "water heating": "WH", "cooking": "CO",
           "lighting and appliances": "LA"}
APPLIANCES = ["RES_LI", "RES_RF", "RES_WM", "RES_DW", "RES_DR", "RES_TV", "RES_IT", "RES_OA"]


def index_2023(year: int, path: Path = ROOT / "data" / "sources" / "jrc_idees" / "residential.parquet") -> dict:
    """(kind, country, end use, system) -> value (ktoe or number), summed over the code's further parts; (kind,
    country, end use, None) the end use's total; ("FEC", country, "LA", None) lighting and appliances"""
    d = pd.read_parquet(path, columns=["country", "sheet", "code", "year", "value"])
    d = d[(d["year"] == year) & (d["country"].str.len() == 2)]
    out = {}
    # the summary sheets only: the per-system sheets (RES_hh_GDO, RES_hh_BMS...) repeat their codes
    thermal = d[d["sheet"].isin(["RES_hh_num", "RES_hh_fec", "RES_hh_tes"])
                & d["code"].str.contains(".Res.HH.Thermal", regex=False)]
    for code, c, v in zip(thermal["code"], thermal["country"], thermal["value"]):
        p = code.split(".")
        kind = p[0]
        if kind not in ("FEC", "TES", "NUM"):
            continue
        if len(p) == 6:                                   # the thermal total
            out[(kind, c, "ALL", None)] = v
        elif len(p) == 7:                                 # an end use's total
            out[(kind, c, p[6], None)] = v
        elif len(p) >= 8:
            key = (kind, c, p[6], p[7] if p[7] != "TotalSolar" else "Solar")
            out[key] = out.get(key, 0.0) + v if len(p) > 8 else v
    app = d[d["sheet"].isin(APPLIANCES) & d["code"].str.startswith("FEC.") & (d["code"].str.count(r"\.") >= 4)]
    for c, v in app.groupby("country")["value"].sum().items():
        out[("FEC", c, "LA", None)] = v
    return out


def _system(label: str, end_use: str) -> str | None:
    s = SYSTEM.get(label.strip().lower())
    if end_use == "SH" and s == "Elc":
        return "ConvElc"
    if end_use == "SC" and s == "Elc":                     # cooling: air conditioning
        return "AC"
    return s


def overrides(year: int = 2019) -> dict:
    """{(sheet, cell): value} of the template's input cells: JRC-IDEES energy (idees_overrides), the dwelling stock and
    the degree days (stock_overrides), for the countries JRC-IDEES 2023 has"""
    return {**idees_overrides(year), **stock_overrides(year), **heat_pump_overrides(year)}


def summary(path: Path = ROOT / "data" / "sources" / "jrc_idees" / "residential.parquet") -> pd.DataFrame:
    """RES_summary's households and degree days: (country, year) x {HH, HDD_actual, HDD_mean}"""
    d = pd.read_parquet(path, columns=["country", "sheet", "code", "year", "value"])
    d = d[(d["sheet"] == "RES_summary") & (d["country"].str.len() == 2)]
    out = {}
    for name, pat in (("HH", "NUM.number.{c}.Res.HH"), ("HDD_actual", "HDD.Celsius.{c}.Actual"),
                      ("HDD_mean", "HDD.Celsius.{c}.Mean")):
        rows = d[d["code"] == d["country"].map(lambda c: pat.format(c=c))]
        out[name] = rows.set_index(["country", "year"])["value"]
    return pd.DataFrame(out)


def stock_overrides(year: int = 2019, base: int = 2008) -> dict:
    """Dwelling stock (ENTRANZE, ~2008, thousand dwellings by construction period, rows 4-40) grown by the households'
    growth from 2008 to `year` (JRC-IDEES; the age shares kept, no period after 2008 yet); HDD-by Country: "Adjusted"
    (C) the mean of 2000-2020 and the year's actual degree days (F, the template's "HDD 2010"), so that its factor
    still brings the year's consumption to a normal climate"""
    sm = summary()
    wb = openpyxl.load_workbook(BOOK, data_only=False)
    out = {}
    ws = wb["Dwelling stock"]
    for r in range(4, 41):
        c = ws.cell(r, 1).value
        if (c, year) not in sm.index or (c, base) not in sm.index:
            continue
        growth = sm.at[(c, year), "HH"] / sm.at[(c, base), "HH"]
        for j in range(5, 11):                            # E..J: < 1945 ... 2000-2008
            v = ws.cell(r, j).value
            if isinstance(v, (int, float)):
                out[("Dwelling stock", ws.cell(r, j).coordinate)] = float(v) * growth
    ws = wb["HDD-by Country"]
    for r in range(4, ws.max_row + 1):
        c = ws.cell(r, 1).value
        if (c, year) not in sm.index:
            continue
        if isinstance(ws.cell(r, 3).value, (int, float)):
            out[("HDD-by Country", ws.cell(r, 3).coordinate)] = float(sm.at[(c, year), "HDD_mean"])
        if isinstance(ws.cell(r, 6).value, (int, float)):
            out[("HDD-by Country", ws.cell(r, 6).coordinate)] = float(sm.at[(c, year), "HDD_actual"])
    return out


def heat_pump_overrides(year: int = 2019, base: int = 2010) -> dict:
    """HP-Stock (EHPA, "Stock 2010", units by heat-pump type, rows 5-25) grown by JRC-IDEES's dwellings heated by heat
    pumps (space heating's "advanced electric heating", RES_hh_num) from 2010 to `year`, the type split kept; EU
    countries only (UK, CH, NO keep theirs)"""
    now, then = index_2023(year), index_2023(base)
    wb = openpyxl.load_workbook(BOOK, data_only=False)
    ws = wb["HP-Stock"]
    out = {}
    for r in range(5, 26):
        c = ws.cell(r, 2).value
        a, b = now.get(("NUM", c, "SH", "AdvElc")), then.get(("NUM", c, "SH", "AdvElc"))
        if not a or not b:
            continue
        for j in range(3, 9):                              # C..H: exhaust air ... sanitary hot water
            v = ws.cell(r, j).value
            if isinstance(v, (int, float)):
                out[("HP-Stock", ws.cell(r, j).coordinate)] = float(v) * a / b
    return out


def idees_overrides(year: int = 2019) -> dict:
    """{(sheet, cell): value} of the template's JRC-IDEES input cells, for the countries JRC-IDEES 2023 has"""
    ix = index_2023(year)
    have = {c for (_, c, _, _) in ix}
    wb = openpyxl.load_workbook(BOOK, data_only=False)
    out = {}
    # "IDEES okt 2017": blocks of RES_hh_num / fec / tes (space heating by system), the countries in row 2
    ws = wb[RAW]
    cols = {ws.cell(2, j).value: j for j in range(3, ws.max_column + 1) if ws.cell(2, j).value in have}
    blocks = {"NUM": range(6, 16), "FEC": range(35, 47), "TES": range(63, 75)}
    for kind, rows in blocks.items():
        for r in rows:
            label = str(ws.cell(r, 2).value or "")
            low = label.strip().lower()
            if low.startswith(("final energy", "thermal energy")):
                key = ("ALL", None)
            elif low == "space heating":
                key = ("SH", None)
            else:
                key = ("SH", _system(label, "SH"))
            for c, j in cols.items():
                cell = ws.cell(r, j)
                if isinstance(cell.value, str) and cell.value.startswith("="):
                    continue
                v = ix.get((kind, c, *key))
                if v is not None:
                    out[(RAW, cell.coordinate)] = v
    # "IDEES okt 2017 template": typed final (rows 4-31) and useful (rows 37-63) energy of the other end uses, the
    # countries in row 3
    ws = wb[TEMPLATE]
    cols = {ws.cell(3, j).value: j for j in range(4, ws.max_column + 1) if ws.cell(3, j).value in have}
    for kind, rows in (("FEC", range(4, 32)), ("TES", range(37, 64))):
        end_use = None
        for r in rows:
            b, label = ws.cell(r, 2).value, str(ws.cell(r, 3).value or "")
            if b and str(b).strip().lower() in END_USE:
                end_use = END_USE[str(b).strip().lower()]
            if end_use is None or end_use == "SH":
                continue
            key = (end_use, None) if label.strip().upper().startswith("TOTAL") or end_use == "LA" else (end_use, _system(label, end_use))
            for c, j in cols.items():
                cell = ws.cell(r, j)
                if cell.value is None or (isinstance(cell.value, str) and cell.value.startswith("=")):
                    continue
                v = ix.get((kind, c, *key))
                if v is not None:
                    out[(TEMPLATE, cell.coordinate)] = v
    return out


def write_v5(year: int = 2019) -> Path:
    from datapipe.build import evaluate
    # (no circular reference: All Stock's scale factors (row 23) read the unscaled dwelling stocks (Dwelling stock
    # rows 122-144, through OFFSET), which the factors then scale in G46:AQ63)
    values, failed = evaluate.recompute(BOOK, overrides(year))
    values = evaluate.eu_only(BOOK, values)          # the other countries keep their published values
    evaluate.write_sheets(BOOK.name, values)
    print(f"{len(values):,} cells recomputed, {len(failed)} kept as stored")
    from datapipe.build import cooling
    cooling.write_v5(year)                           # the air conditioners: over TechCool-RES, and the SubRES rows
    return ROOT / "model" / "v5" / BOOK.stem


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--year", type=int, default=2019)
    p.add_argument("--write", action="store_true")
    a = p.parse_args(argv)
    if a.write:
        print(f"-> {write_v5(a.year)}")
        return
    o = overrides(a.year)
    print(f"{len(o)} input cells from JRC-IDEES 2023 ({a.year}):")
    for k in list(o)[:12]:
        print("  ", k, round(o[k], 3))


if __name__ == "__main__":
    sys.exit(main())
