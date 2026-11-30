"""Fuel import and export prices of the updated model, interim step of G1 (docs/data/phase1.md section 10):
Scen_FuelPrices_REF2016's prices (COST of the IMP* and EXP* processes, EUR2010/GJ, 2010-2050, the EU Reference
Scenario 2016 with country factors; exports 1 % below imports) given the price history from 2019: the rows of 2010
and 2015 become 2019 and 2023, those of 2020 and 2025 keep their years, all four with the 2015 price indexed by the
World Bank's real prices (constant 2010 US$: Brent for crude and oil products, European gas for pipeline gas and
LNG, the mean of the Australian and South African coal prices for coal): p(t) = p(2015) x index(t) / index(2015).
2030-2050 stay the 2016 Reference's until the projection of decision D5 (futures to ~2030, then trends) replaces them.

Without it, the base year 2019 took the base-year templates' import prices (2010 values) while exports took 2016-2020
interpolations, higher: the v5 smoke test imported and re-exported oil products at a profit (~1e11 per period).

    .venv/bin/python -m datapipe.build.prices [--write]
"""
import argparse
import csv
import shutil
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "model" / "veda" / "SuppXLS" / "Scen_FuelPrices_REF2016"
TARGET = ROOT / "model" / "v5" / "SuppXLS" / "Scen_FuelPrices_REF2016"
CMO = ROOT / "data" / "sources" / "worldbank" / "cmo_real.parquet"
FILES = ["INPUTtoVEDA_importpriceNT.csv", "INPUTtoVEDA_importprice_TR.csv"]
YEARS = {2010: 2019, 2015: 2023, 2020: 2020, 2025: 2025}           # old row -> new year (history)
MARKER = {"OIL": ["Crude oil, Brent"], "GAS": ["Natural gas, Europe"], "COA": ["Coal, Australian", "Coal, South African"]}


def marker(commodity: str) -> str | None:
    c = commodity.upper()
    if c.startswith("OIL"):
        return "OIL"
    if c.startswith(("GAS", "LNG")):
        return "GAS"
    if c.startswith("COA"):
        return "COA"
    return None


def index(path: Path = CMO) -> pd.DataFrame:
    """year x marker: the real price relative to 2015"""
    d = pd.read_parquet(path)
    out = {}
    for m, names in MARKER.items():
        s = d[d["commodity"].isin(names)].groupby("year")["value"].mean()
        out[m] = s / s[2015]
    return pd.DataFrame(out)


def rewrite(rows: list[list[str]], idx: pd.DataFrame) -> tuple[list[list[str]], int]:
    """the sheet's price rows of 2010-2025 re-dated and indexed from their 2015 value; the count of changed rows"""
    out, changed = [list(r) for r in rows], 0
    head = None
    base = {}
    for r in out:                                       # the 2015 values, by (table header position, process, commodity)
        if "Attribute" in r and "Year" in r:
            head = r
            continue
        if head is None or len(r) < len(head):
            continue
        row = dict(zip(head, r))
        if row.get("Year", "").strip() == "2015" and row.get("Attribute", "").strip().upper() == "COST":
            base[(row.get("Pset_PN"), row.get("Cset_CN"))] = {k: v for k, v in row.items() if len(k) == 2 and k.isupper()}
    head = None
    for r in out:
        if "Attribute" in r and "Year" in r:
            head = r
            continue
        if head is None or len(r) < len(head):
            continue
        row = dict(zip(head, r))
        try:
            year = int(float(row.get("Year", "")))
        except ValueError:
            continue
        m = marker(row.get("Cset_CN", ""))
        key = (row.get("Pset_PN"), row.get("Cset_CN"))
        if year not in YEARS or row.get("Attribute", "").strip().upper() != "COST" or m is None or key not in base:
            continue
        new_year = YEARS[year]
        f = float(idx.at[new_year, m])
        for j, col in enumerate(head):
            if len(col) == 2 and col.isupper() and base[key].get(col, "") not in ("", None):
                try:
                    r[j] = repr(float(float(base[key][col]) * f))
                except ValueError:
                    pass
        r[head.index("Year")] = str(new_year)
        changed += 1
    return out, changed


def write_v5() -> Path:
    idx = index()
    TARGET.mkdir(parents=True, exist_ok=True)
    total = 0
    for f in FILES:
        rows = list(csv.reader(open(SOURCE / f, newline="", encoding="utf-8")))
        out, n = rewrite(rows, idx)
        total += n
        with open(TARGET / f, "w", newline="", encoding="utf-8") as fh:
            csv.writer(fh).writerows(out)
    shutil.copy2(SOURCE / "_workbook.json", TARGET / "_workbook.json")
    print(f"{total} price rows re-dated and indexed")
    return TARGET


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--write", action="store_true")
    a = p.parse_args(argv)
    if a.write:
        print(f"-> {write_v5()}")
        return
    print(index().loc[[2010, 2015, 2019, 2020, 2023, 2025]].round(3).to_string())


if __name__ == "__main__":
    sys.exit(main())
