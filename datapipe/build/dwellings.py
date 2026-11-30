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
stock (NRBLDG-*, NCAP_PASTI at the start year, AF FX 1) is the published 2010 floor area, now in 2019, while the
demand of 2019 was interpolated 4-5 % above it (155 PJ of dummy space heat). Their 2010 point becomes 2019 at the
same value.

Runs after datapipe.build.rsd (reads its Dwelling stock).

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
SERV = Path("SuppXLS") / "Scen_NewHouses_and_retrofits" / "ServBldg_Projection.csv"
DEMAND = {"Rdw_Flat": "R_Flat", "Rdw_DetH": "R_DetH", "Rdw_DetH-70": "R_DetH", "Rdw_SDetH": "R_SDetH"}
START, OLD = "2019", "2010"


def _read(rel: Path) -> list[list[str]]:
    return list(csv.reader(open(V5 / rel if (V5 / rel).exists() else VEDA / rel, newline="", encoding="utf-8")))


def stock(rows: list[list[str]]) -> pd.Series:
    """(country, demand) -> dwellings of the base year (thousand): the PASTI table's vintages summed by type"""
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
                key = (c, DEMAND[r[j]])
                out[key] = out.get(key, 0.0) + float(r[k])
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


def write_v5() -> pd.Series:
    base = stock(_read(STOCK))
    out, n = rewrite(list(csv.reader(open(VEDA / PROJ, newline="", encoding="utf-8"))), base)
    (V5 / PROJ).parent.mkdir(parents=True, exist_ok=True)
    with open(V5 / PROJ, "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh).writerows(out)
    shutil.copy2(VEDA / PROJ.parent / "_workbook.json", V5 / PROJ.parent / "_workbook.json")
    print(f"{PROJ.name}: {n} COM_PROJ rows from {OLD} to {START}")
    out, n = rewrite(list(csv.reader(open(VEDA / SERV, newline="", encoding="utf-8"))), None)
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
