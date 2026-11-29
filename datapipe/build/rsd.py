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


def scale_fixed_point(inputs: dict, tol: float = 1e-9, max_iter: int = 40) -> dict:
    """The template's circular reference: each country's dwelling stock (Dwelling stock G46:AQ63) is scaled by its
    row 67, =IF(D23=0, 1, D23) of All Stock (D23 = MIN(1, (heat demand / stock)^0.5), the stock being the scaled
    one). Row 67 fixed as constants, the factors evaluated, fed back until they no longer move (Excel's iteration)."""
    from datapipe.build import evaluate
    stored = openpyxl.load_workbook(BOOK, data_only=True)
    formulas = openpyxl.load_workbook(BOOK, data_only=False)
    ds, al = formulas["Dwelling stock"], stored["All Stock"]
    cols = [j for j in range(7, ds.max_column + 1) if isinstance(ds.cell(67, j).value, str)]
    # the country of each row-67 column (row 45) and its column in All Stock (row 19)
    country = {j: stored["Dwelling stock"].cell(45, j).value for j in cols}
    acol = {al.cell(19, k).value: k for k in range(4, al.max_column + 1)}
    g = {j: stored["Dwelling stock"].cell(67, j).value for j in cols}
    for it in range(max_iter):
        fixed = {("Dwelling stock", ds.cell(67, j).coordinate): v for j, v in g.items()}
        want = {"All Stock": [al.cell(23, acol[country[j]]).coordinate for j in cols if country[j] in acol]}
        vals, _ = evaluate.recompute(BOOK, {**inputs, **fixed}, cells=want)
        new = {}
        for j in cols:
            k = acol.get(country[j])
            d23 = vals.get(("All Stock", al.cell(23, k).coordinate)) if k else None
            new[j] = 1.0 if not isinstance(d23, (int, float)) or d23 == 0 else d23
        delta = max(abs(new[j] - g[j]) for j in cols)
        g = new
        print(f"  iteration {it + 1}: max change of the dwelling-stock scales {delta:.2e}", flush=True)
        if delta < tol:
            break
    return {("Dwelling stock", ds.cell(67, j).coordinate): v for j, v in g.items()}


def write_v5(year: int = 2019) -> Path:
    from datapipe.build import evaluate
    inputs = overrides(year)
    values, failed = evaluate.recompute(BOOK, {**inputs, **scale_fixed_point(inputs)})
    evaluate.write_sheets(BOOK.name, values)
    print(f"{len(values):,} cells recomputed, {len(failed)} kept as stored")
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
