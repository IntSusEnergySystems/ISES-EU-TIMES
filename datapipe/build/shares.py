"""District heat's share of space heating in services and dwellings, re-based on 2019 (docs/data/phase1.md section
25).

Scen_UC_RSD-COM (UC1.csv) pins the base-year mix of heating with share UCs on UC_COMPRD: district heat's useful
space heat in each service-building type (RCUC-Lo/Up_C_ES-SH-<type>_HET) and dwelling type (RCUC-Lo_R_ES-SH-<type>_HET)
is at least, and in 2015 at most, the base-year share S, and at most 1.3 S in 2050 (the template's own base-year
data: Germany's offices 0.18). The v5 base year takes JRC-IDEES 2019's heating mix through com.py and rsd.py (Germany's
services: 0.133), so the floor was violated in 18 regions in every period. Here S is JRC-IDEES 2019's share of
district heat in the sector's useful space heat (thermal energy service), for the EU-27, with the template's
structure: floor 0.98 S, cap 1.02 S in the base year and 1.3 S in 2050; the tables' year 2015 becomes 2019. The
other rows (electricity floors, the water-heating ones that are switched off) keep their values; the other
countries keep theirs.

    .venv/bin/python -m datapipe.build.shares [--write]
"""
import argparse
import csv
import re
import shutil
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
VEDA, V5 = ROOT / "model" / "veda", ROOT / "model" / "v5"
UC1 = Path("SuppXLS") / "Scen_UC_RSD-COM" / "UC1.csv"
NAME = re.compile(r"^RCUC-(Lo|Up)_(C|R)_ES-SH-[A-Z0-9-]+_HET$", re.I)
FACTOR = {("Lo", "2015"): 0.98, ("Up", "2015"): 1.02, ("Up", "2050"): 1.3}


def district_heat_shares(year: int = 2019) -> pd.DataFrame:
    """country x sector (C services, R dwellings): district heat's share of useful space heat (JRC-IDEES 2023)"""
    from datapipe.build.com import index_2023 as com
    from datapipe.build.rsd import index_2023 as rsd
    out = {}
    for sector, ix in (("C", com(year)), ("R", rsd(year))):
        for key, v in ix.items():
            if len(key) != 4:
                continue
            kind, c, use, system = key
            if kind == "TES" and use == "SH" and system is None and v:
                out[(c, sector)] = ix.get(("TES", c, "SH", "DistrHeat"), 0.0) / v
    s = pd.Series(out)
    s.index = s.index.set_names(["country", "sector"])
    return s.unstack()


def rewrite(rows: list[list[str]], shares: pd.DataFrame) -> tuple[list[list[str]], int]:
    out, n, head, tag = [list(r) for r in rows], 0, None, None
    for r in out:
        for k, cell in enumerate(r):
            m = re.match(r"~UC_T: UC_COMPRD~(\d{4})~(LO|UP)", cell.strip(), flags=re.I)
            if m:
                tag = (m.group(2).title(), m.group(1))
                if m.group(1) == "2015":
                    r[k] = cell.replace("~2015~", "~2019~")
        if "UC_N" in r:
            head = r
            continue
        if head is None or len(r) <= head.index("UC_N"):
            continue
        name = r[head.index("UC_N")].strip()
        m = NAME.match(name)
        if not m or tag not in FACTOR or m.group(1).title() != tag[0]:
            continue
        for k, c in enumerate(head):
            if c in shares.index and len(r) > k and r[k].strip() and m.group(2).upper() in shares.columns:
                r[k] = repr(float(-FACTOR[tag] * shares.at[c, m.group(2).upper()]))
                n += 1
    return out, n


def write_v5(year: int = 2019) -> pd.DataFrame:
    s = district_heat_shares(year)
    out, n = rewrite(list(csv.reader(open(VEDA / UC1, newline="", encoding="utf-8"))), s)
    (V5 / UC1).parent.mkdir(parents=True, exist_ok=True)
    with open(V5 / UC1, "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh).writerows(out)
    shutil.copy2(VEDA / UC1.parent / "_workbook.json", V5 / UC1.parent / "_workbook.json")
    print(f"{UC1.name}: {n} district-heat shares from {year}")
    return s


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--year", type=int, default=2019)
    p.add_argument("--write", action="store_true")
    a = p.parse_args(argv)
    s = write_v5(a.year) if a.write else district_heat_shares(a.year)
    print(s.round(3).to_string())


if __name__ == "__main__":
    sys.exit(main())
