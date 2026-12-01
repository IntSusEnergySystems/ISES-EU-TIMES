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
ANY = re.compile(r"^RCUC-(Lo|Up)_(C|R)_ES-[A-Z]{2}-[A-Z0-9-]+_(HET|ELC)$", re.I)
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


def model_shares(rows: list[list[str]], case: str = "JRC_BAU_v5", year: int = 2019,
                 data: Path = ROOT / "data") -> pd.DataFrame:
    """(UC name, region) -> the base year's share in a solved case: the output of the UC's commodity (CSET_CN) by the
    processes that take its input commodity (PSET_CI), over the commodity's whole production without the dummy
    imports; for every RCUC row of UC1 (district heat and electricity, services and dwellings)"""
    r = pd.read_parquet(data / case / "results.parquet", columns=["attribute", "commodity", "process", "period",
                                                                  "region", "value"])
    for c in ("attribute", "commodity", "process", "period", "region"):
        r[c] = r[c].astype(str)
    r = r[(r["period"] == str(year)) & r["attribute"].isin(["VAR_FOut", "VAR_FIn"])]
    r["region"] = r["region"].str.upper()
    r["commodity"] = r["commodity"].str.upper()
    fout = r[(r["attribute"] == "VAR_FOut") & (r["process"] != "IMPNRGZ")]
    fin = r[r["attribute"] == "VAR_FIn"]
    out, head = {}, None
    for row in rows:
        if "UC_N" in row:
            head = row
            continue
        if head is None or len(row) <= head.index("CSET_CN"):
            continue
        name, ci, cn = (row[head.index(k)].strip() for k in ("UC_N", "PSET_CI", "CSET_CN"))
        if not ANY.match(name) or not ci or not cn:
            continue
        users = fin[fin["commodity"] == ci.upper()][["region", "process"]].drop_duplicates()
        made = fout[fout["commodity"] == cn.upper()]
        total = made.groupby("region")["value"].sum()
        part = made.merge(users, on=["region", "process"]).groupby("region")["value"].sum()
        for g, t in total.items():
            if t > 0:
                out[(name.upper(), g)] = float(part.get(g, 0.0)) / t
    s = pd.Series(out)
    s.index = s.index.set_names(["uc", "region"])
    return s


def rewrite_on_base_year(rows: list[list[str]], shares: pd.Series) -> tuple[list[list[str]], int]:
    """every RCUC row of UC1 at the template's factor times the model's base-year share; tables moved to 2019"""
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
        m = ANY.match(name)
        if not m or tag not in FACTOR or m.group(1).title() != tag[0]:
            continue
        for k, c in enumerate(head):
            if (name.upper(), c) in shares.index and len(r) > k and r[k].strip():
                r[k] = repr(float(-FACTOR[tag] * shares[(name.upper(), c)]))
                n += 1
    return out, n


def write_v5(year: int = 2019) -> pd.DataFrame:
    rows = list(csv.reader(open(VEDA / UC1, newline="", encoding="utf-8")))
    s = model_shares(rows, year=year)
    out, n = rewrite_on_base_year(rows, s)
    (V5 / UC1).parent.mkdir(parents=True, exist_ok=True)
    with open(V5 / UC1, "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh).writerows(out)
    shutil.copy2(VEDA / UC1.parent / "_workbook.json", V5 / UC1.parent / "_workbook.json")
    print(f"{UC1.name}: {n} shares from the base year {year} of the last solve")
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
