"""The dwelling demand of the updated model starts from the base year's dwelling stock (docs/data/phase1.md section
23).

Scen_NewHouses_and_retrofits (Stock.csv) projects the number of dwellings by type (COM_PROJ of R_DetH, R_Flat,
R_SDetH) from 2010, the published base year's stock, to 2050. With the start year 2019 the demand of 2019 was
interpolated between those points (Belgium's semi-detached houses: 1,762 thousand) while the base-year stock is
RSD's dwellings by construction period (VT_EUReg_RSD, Dwelling stock, ~FI_T: PASTI, grown to 2019 by
datapipe.build.rsd: 1,687 thousand); new dwellings cannot be built in the base year, so the difference was a dummy
import (2.6 million dwellings in 8 regions, 12 M of the objective). Here the 2010 point becomes 2019 at the stock
(every vintage is alive: LIFE 200, AF FX 1); 2050 and 2060 are kept, so the growth path runs from the 2019 stock.

The service buildings likewise (ServBldg_Projection: COM_PROJ of NR_HoRest, NR_Offic... in 2010 and 2060): their
stock (NRBLDG-*, NCAP_PASTI at the start year, AF FX 1) was the published 2010 floor area, now in 2019, while the
demand of 2019 was interpolated 4-5 % above it (155 PJ of dummy space heat). Their 2010 point becomes 2019, at the
overlay's stock (VT_EUReg_COM's Building_stock, which datapipe.build.com recalculates): at the published value it was
above the recalculated stock in some countries (Belgium's offices 86.9 against 83.8), the difference was built new
in 2019 and its heat imported as a dummy, the base year's heaters being stocks (docs/data/phase1.md section 62).

The old stock's demolition path (the UCs UCR_OldStock-DetH, -DetH-70, -Flat, -SDetH in Stock.csv: the capacity of
each existing dwelling type fixed every second year from 2012, starting from the 2010 stock) is rescaled per region
so that it passes through the 2019 stock at the same rate: with the 2010 path, the grown 2019 stock had to be
demolished early where it is larger (Austria's flats: 1,816 against 1,439 thousand in 2020) and could not follow
where it is smaller (UC slack in Cyprus and Greece from 2020).

Runs after datapipe.build.rsd and datapipe.build.com (reads their Dwelling stock and Building_stock).

    .venv/bin/python -m datapipe.build.dwellings [--write]
"""
import argparse
import csv
import shutil
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
VEDA, V5 = ROOT / "model" / "veda", ROOT / "model" / "v5"
STOCK = Path("VT_EUReg_RSD_V2p0") / "Dwelling_stock.csv"
PROJ = Path("SuppXLS") / "Scen_NewHouses_and_retrofits" / "Stock.csv"
BUILDINGS = Path("VT_EUReg_COM_V2p0") / "Building_stock.csv"
SERV = Path("SuppXLS") / "Scen_NewHouses_and_retrofits" / "ServBldg_Projection.csv"
DEMAND = {"Rdw_Flat": "R_Flat", "Rdw_DetH": "R_DetH", "Rdw_DetH-70": "R_DetH", "Rdw_SDetH": "R_SDetH"}
START, OLD = "2019", "2010"


def _read(rel: Path) -> list[list[str]]:
    return list(csv.reader(open(V5 / rel if (V5 / rel).exists() else VEDA / rel, newline="", encoding="utf-8")))


def stock(rows: list[list[str]], by: str = "demand") -> pd.Series:
    """(country, demand) -> dwellings of the base year (thousand): the PASTI table's vintages summed by type (by
    "process": by dwelling process, Rdw_DetH and Rdw_DetH-70 apart)"""
    i = next(k for k, r in enumerate(rows) if any(c.strip() == "~FI_T: PASTI" for c in r))
    head = rows[i + 1]
    j = head.index("TechName")
    countries = {c: k for k, c in enumerate(head) if len(c) == 2 and c.isupper()}
    out = {}
    for r in rows[i + 2:]:
        if len(r) <= j or r[j] not in DEMAND:
            if len(r) > j and r[j] == "" and not any(c.strip() for c in r[j:j + 3]):
                break
            continue
        for c, k in countries.items():
            if len(r) > k and r[k].strip():
                key = (c, DEMAND[r[j]] if by == "demand" else r[j])
                out[key] = out.get(key, 0.0) + float(r[k])
    s = pd.Series(out)
    s.index = s.index.set_names(["country", "demand"])
    return s


def service_stock(rows: list[list[str]]) -> pd.Series:
    """(country, demand) -> the service buildings' stock of the base year (Building_stock's NCAP_PASTI of NRbldg-*,
    by its output NR_*)"""
    i = next(k for k, r in enumerate(rows) if any(c.strip() == "~FI_T: NCAP_PASTI" for c in r))
    head = rows[i + 1]
    j, o = head.index("TechName"), head.index("Comm-OUT")
    countries = {c: k for k, c in enumerate(head) if len(c) == 2 and c.isupper()}
    out = {}
    for r in rows[i + 2:]:
        if len(r) <= o or not r[j].startswith("NRbldg"):
            if len(r) > j and not any(c.strip() for c in r[j:j + 3]):
                break
            continue
        for c, k in countries.items():
            if len(r) > k and r[k].strip():
                out[(c, r[o])] = float(r[k])
    s = pd.Series(out)
    s.index = s.index.set_names(["country", "demand"])
    return s


def rewrite(rows: list[list[str]], base: pd.Series | None) -> tuple[list[list[str]], int]:
    """the COM_PROJ rows of 2010 made 2019, at the stock (`base`; None: the values kept)"""
    out, n, head = [list(r) for r in rows], 0, None
    for r in out:
        if "Attribute" in r and "CSET_CN" in r and "Year" in r:
            head = r
            continue
        if head is None or len(r) < len(head) or r[head.index("Attribute")] != "COM_PROJ":
            continue
        if r[head.index("Year")].strip() != OLD:
            continue
        com = r[head.index("CSET_CN")]
        for k, c in enumerate(head):
            if base is not None and len(c) == 2 and c.isupper() and (c, com) in base.index:
                r[k] = repr(float(base[(c, com)]))
        r[head.index("Year")] = START
        n += 1
    return out, n


def rescale_old_stock(rows: list[list[str]], by_process: pd.Series, year: int = int(START)) -> tuple[list[list[str]], int]:
    """the UCR_OldStock tables' paths times stock(year) / path(year), per region (path(year) interpolated between the
    two rows around it)"""
    out, n, i = [list(r) for r in rows], 0, 0
    while i < len(out):
        r = out[i]
        if "UC_N" in r and "PSET_PN" in r and "Year" in r:
            head = r
            j = i + 1
            proc = out[j][head.index("PSET_PN")] if j < len(out) else ""
            body = []
            while j < len(out) and len(out[j]) > head.index("Year") and out[j][head.index("Year")].strip().isdigit():
                body.append(out[j])
                j += 1
            years = [int(b[head.index("Year")]) for b in body]
            if proc in DEMAND and body and min(years) < year < max(years):
                lo = max(k for k, y in enumerate(years) if y <= year)
                hi = min(k for k, y in enumerate(years) if y >= year)
                for k, c in enumerate(head):
                    if (c, proc) not in by_process.index:
                        continue
                    try:
                        a, b = float(body[lo][k]), float(body[hi][k])
                    except (ValueError, IndexError):
                        continue
                    ya, yb = years[lo], years[hi]
                    at = a if ya == yb else a + (b - a) * (year - ya) / (yb - ya)
                    if at <= 0:
                        continue
                    f = by_process[(c, proc)] / at
                    for row in body:
                        if len(row) > k and row[k].strip():
                            row[k] = repr(float(float(row[k]) * f))
                    n += 1
            i = j
            continue
        i += 1
    return out, n


def write_v5() -> pd.Series:
    base = stock(_read(STOCK))
    out, n = rewrite(list(csv.reader(open(VEDA / PROJ, newline="", encoding="utf-8"))), base)
    out, m = rescale_old_stock(out, stock(_read(STOCK), by="process"))
    print(f"{PROJ.name}: {m} old-stock paths through the {START} stock")
    (V5 / PROJ).parent.mkdir(parents=True, exist_ok=True)
    with open(V5 / PROJ, "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh).writerows(out)
    shutil.copy2(VEDA / PROJ.parent / "_workbook.json", V5 / PROJ.parent / "_workbook.json")
    print(f"{PROJ.name}: {n} COM_PROJ rows from {OLD} to {START}")
    out, n = rewrite(list(csv.reader(open(VEDA / SERV, newline="", encoding="utf-8"))), service_stock(_read(BUILDINGS)))
    with open(V5 / SERV, "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh).writerows(out)
    print(f"{SERV.name}: {n} COM_PROJ rows from {OLD} to {START}")
    return base


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--write", action="store_true")
    a = p.parse_args(argv)
    base = write_v5() if a.write else stock(_read(STOCK))
    print(base.unstack().round(1).to_string())


if __name__ == "__main__":
    sys.exit(main())
