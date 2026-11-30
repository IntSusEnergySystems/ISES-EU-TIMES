"""The calibration corridors of the updated model (phase 1, docs/data/phase1.md section 15): Scen_ZATEMP_Calibration's
"Calibration 2015-2050" re-based on 2019.

The template bounds the production of the sectors' final-energy aggregates (COM_BNDPRD of INDFINSOLID, INDFINGAS,
TRAFINOIL, RSD/COM FINOIL, GAS, HET, BIO, RSDCOA) by Eurostat's 2015 final consumption (nrg_110a, PJ) times factors:
0.95-1.05 in 2015 (bio 0.9), wider bands in 2030 and 2050 (0.5-2; interpolation options 1 and 5). With the base year
2019 the model's first periods sat between 2015's narrow band and 2030's, around consumption the 2019 data no longer
match (Malta's transport oil, now with its maritime bunkers, left 13 units of bunker demand unmet in v5's first solve).

Here every bound is the same factor times Eurostat's 2019 value (nrg_bal_c, in the old balances' definitions), and
the year 2015 becomes 2019:

- industry: final consumption (FC_IND_E) in the old blast-furnace convention (datapipe.build.ind.balance), solid
  fuels = the old products 2xxx (coal, lignite, peat, oil shale and their products), gas = natural gas and derived
  gases (4100, 42xx);
- transport: FC_TRA_E plus international aviation (the old balances counted it in transport, and the model's
  aviation demands include it) plus the maritime bunkers' oil other than fuel oil (the model's bunkers burn diesel,
  TRADST, which TRAFINOIL counts);
- households (FC_OTH_HH_E), services (FC_OTH_CP_E);
- products: solid fuels C0000X0350-0370 + P1000 + S2000, oil O4000XBIO, gas G3000 + C0350-0370, heat H8000, bio
  (the template's "Bio total") R5110-5150_W6000RI + R5300.

Regions without Eurostat 2019 data (the western Balkans, not in the 31-region runs) keep their 2015-based values. The
template's residential solid-fuel UP block was labelled INDFINSOLID (it repeated industry's bound with households'
values; the DD kept industry's): labelled RSDCOA here.

Not applied yet (no overlay written by the build chain): with the 2019 point on the base year itself, a +-5 % band
around Eurostat contradicts the v5 base year wherever it is not calibrated to Eurostat by sector and fuel (on the
first v5 solve 253 of 304 pairs were outside; docs/data/phase1.md section 15). It goes in once the base year is.

    .venv/bin/python -m datapipe.build.calibration [--year 2019] [--write]
"""
import argparse
import csv
import shutil
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "model" / "veda" / "SuppXLS" / "Scen_ZATEMP_Calibration"
TARGET = ROOT / "model" / "v5" / "SuppXLS" / "Scen_ZATEMP_Calibration"
SHEET = "Calibration_2015-2050.csv"
EUROSTAT = ROOT / "data" / "sources" / "eurostat" / "nrg_bal_c.parquet"
SECTOR = {"Industry": "IND", "Transport": "TRA", "Residential": "RSD", "Services": "COM"}
BALANCE = {"TRA": ["FC_TRA_E", "INTAVI"], "RSD": ["FC_OTH_HH_E"], "COM": ["FC_OTH_CP_E"]}
SIEC = {"SOLID": ["C0000X0350-0370", "P1000", "S2000"], "OIL": ["O4000XBIO"], "GAS": ["G3000", "C0350-0370"],
        "HEAT": ["H8000"], "BIO": ["R5110-5150_W6000RI", "R5300"]}
SOURCE_COLS = {"SOLID": 107, "OIL": 108, "GAS": 109, "HEAT": 110, "BIO": 112}   # DD..DI of the sheet: 2015, PJ
REGION_COL, SECTOR_COL = 104, 105                                                 # DA, DB


def group(commodity: str) -> str:
    c = commodity.upper()
    for suffix, g in (("SOLID", "SOLID"), ("COA", "SOLID"), ("OIL", "OIL"), ("GAS", "GAS"), ("HET", "HEAT"),
                      ("BIO", "BIO")):
        if c.endswith(suffix):
            return g
    raise ValueError(commodity)


def _industry_group(product: str) -> str | None:
    if product.startswith("2"):
        return "SOLID"
    if product.startswith("3"):
        return "OIL"
    if product == "4100" or product.startswith("42"):
        return "GAS"
    return {"5200": "HEAT", "5541": "BIO", "5542": "BIO"}.get(product)


def final_energy(year: int, path: Path = EUROSTAT) -> pd.Series:
    """PJ by (country, sector, group) in the template's definitions"""
    from datapipe.build.ind import balance
    out = {}
    b = balance(year, path)
    ind = b.xs("B_101800", level="indic")
    for (p, geo), v in ind.items():
        g = _industry_group(p)
        if g:
            out[(geo, "IND", g)] = out.get((geo, "IND", g), 0.0) + v / 1000
    codes = {s: g for g, ss in SIEC.items() for s in ss}
    d = pd.read_parquet(path, columns=["nrg_bal", "siec", "geo", "time", "value"])
    d = d[(d["time"].astype(int) == year) & d["siec"].isin(list(codes) + ["O4680"])
          & d["nrg_bal"].isin([b for bs in BALANCE.values() for b in bs] + ["INTMARB"])]
    v = d.groupby(["nrg_bal", "siec", "geo"])["value"].sum(min_count=1).fillna(0.0)
    for (bal, siec, geo), x in v.items():
        for sector, bals in BALANCE.items():
            if bal in bals and siec in codes:
                key = (geo, sector, codes[siec])
                out[key] = out.get(key, 0.0) + x / 1000
    for geo in d["geo"].unique():               # the bunkers' oil other than fuel oil: the model's TRADST
        oil, rfo = v.get(("INTMARB", "O4000XBIO", geo), 0.0), v.get(("INTMARB", "O4680", geo), 0.0)
        out[(geo, "TRA", "OIL")] = out.get((geo, "TRA", "OIL"), 0.0) + max(oil - rfo, 0.0) / 1000
    s = pd.Series(out)
    s.index = s.index.set_names(["country", "sector", "group"])
    return s


def blocks(rows: list[list[str]]) -> list[int]:
    """the first column of each ~TFM_DINS-TS table (its Region column)"""
    return [j for j, v in enumerate(rows[3]) if v == "Region"]


def rewrite(rows: list[list[str]], energy: pd.Series, year: int) -> tuple[list[list[str]], int]:
    """the sheet with every bound the factor (row 1) times `energy`, and the first year column `year`"""
    out = [list(r) for r in rows]
    n = 0
    for b in blocks(out):
        out[3][b + 5] = str(year)
        for r in out[4:]:
            if len(r) <= b + 7 or r[b + 3] != "COM_BNDPRD":
                continue
            sector = next((s for k, s in SECTOR.items() if k in r[SECTOR_COL]), None)
            if sector == "RSD" and r[b + 2] == "INDFINSOLID":
                r[b + 2] = "RSDCOA"
            key = (r[b], sector, group(r[b + 2]))
            if key not in energy.index:
                continue
            for j in (b + 5, b + 6, b + 7):
                if r[j] not in ("", None):
                    r[j] = repr(float(out[0][j]) * float(energy[key]))
            n += 1
    return out, n


def template_2015(rows: list[list[str]]) -> pd.Series:
    """the template's own 2015 values (PJ) by (country, sector, group)"""
    out = {}
    for r in rows[4:]:
        sector = next((s for k, s in SECTOR.items() if len(r) > SECTOR_COL and k in r[SECTOR_COL]), None)
        if sector:
            for g, j in SOURCE_COLS.items():
                try:
                    out[(r[REGION_COL], sector, g)] = float(r[j])
                except ValueError:
                    pass
    s = pd.Series(out)
    s.index = s.index.set_names(["country", "sector", "group"])
    return s


def _read() -> list[list[str]]:
    return list(csv.reader(open(SOURCE / SHEET, newline="", encoding="utf-8")))


def write_v5(year: int = 2019) -> Path:
    out, n = rewrite(_read(), final_energy(year), year)
    TARGET.mkdir(parents=True, exist_ok=True)
    with open(TARGET / SHEET, "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh).writerows(out)
    shutil.copy2(SOURCE / "_workbook.json", TARGET / "_workbook.json")
    print(f"{n} bounds rows re-based on {year}")
    return TARGET


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--year", type=int, default=2019)
    p.add_argument("--write", action="store_true")
    a = p.parse_args(argv)
    if a.write:
        print(f"-> {write_v5(a.year)}")
        return
    t = pd.DataFrame({"template_2015": template_2015(_read()), "eurostat_2015": final_energy(2015),
                      f"eurostat_{a.year}": final_energy(a.year)}).dropna(subset=["template_2015"])
    print(t.groupby(level=["sector", "group"]).sum().round(0).to_string())


if __name__ == "__main__":
    sys.exit(main())
