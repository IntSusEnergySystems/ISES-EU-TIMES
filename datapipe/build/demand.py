"""Demand projections of the updated model, interim step of C1 (docs/data/phase1.md section 9): the published
projection (Scen_20_Demand_REF2016: COM_PROJ of 2010, 2015, ..., 2050, from the EU Reference Scenario 2016) rescaled
so that each demand's trajectory passes through the new 2019 base-year demand: new(t) = old(t) x base_2019 /
old_2019, old_2019 interpolated between 2015 and 2020. The growth paths stay the 2016 Reference's until the
driver-based projection (decision D3) replaces them; the levels become the 2019 statistics' (JRC-IDEES 2023 and
Eurostat through the base-year builders), which differ by definition for some demands (vans' tonne-km: -62 %).
Years before the start year (2010, 2015) are dropped. A demand with no old value in 2019 but a new one is kept flat.

The 2019 demands come from the base-year workbooks through xl2times (`datapipe/veda/base_v5.sh`, all regions):
COM_PROJ of 2019 in its output.dd. Agriculture's demand has no COM_PROJ in the base year (its template gives
shares): its 2019 base is JRC-IDEES 2023's agriculture final energy (`agr.from_jrc_idees`, EU-27) or Eurostat's
(FC_OTH_AF_E, the UK and Norway), so its projection passes through it like the others' (it was kept as published
until section 105: Germany's 33 PJ, the 2010 Reference's, against 153 in JRC-IDEES and 150 in Eurostat).

    .venv/bin/python -m datapipe.build.demand [--dd tmp/v5/base_all/dd/output.dd] [--write]
"""
import argparse
import csv
import re
import shutil
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "model" / "veda" / "SuppXLS" / "Scen_20_Demand_REF2016"
TARGET = ROOT / "model" / "v5" / "SuppXLS" / "Scen_20_Demand_REF2016"
BASE_DD = ROOT / "tmp" / "v5" / "base_all" / "dd" / "output.dd"
START = 2019


def base_demands(dd: Path = BASE_DD, year: int = START) -> pd.Series:
    """COM_PROJ of `year` by (country, demand) from an xl2times output.dd"""
    text = dd.read_text()
    m = re.search(r"\nPARAMETER\s*\nCOM_PROJ ' '/\n(.*?)\n/;", text, flags=re.S)
    if not m:
        raise ValueError(f"no COM_PROJ in {dd}")
    rows = re.findall(r"'([^']+)'\.'([^']+)'\.'([^']+)'\s+(\S+)", m.group(1))
    s = pd.Series({(r, c.upper()): float(v) for r, y, c, v in rows if y == str(year)})   # xl2times upper-cases
    s.index = s.index.set_names(["country", "demand"])
    return s


def rescale(rows: list[list[str]], base: pd.Series) -> tuple[list[list[str]], pd.DataFrame]:
    """the Projection sheet's rows rescaled to the base-year demands; and the factors"""
    h = next(i for i, r in enumerate(rows) if "Cset_CN" in r)
    head = rows[h]
    col = {v: j for j, v in enumerate(head)}
    year_j, com_j = col["Year"], col["Cset_CN"]
    countries = [v for v in head if len(v) == 2 and v.isupper()]
    old = {}
    for r in rows[h + 1:]:
        if len(r) > com_j and r[com_j] and r[year_j]:
            for c in countries:
                if r[col[c]] != "":
                    old[(c, r[com_j], int(float(r[year_j])))] = float(r[col[c]])
    factors = []
    out = rows[:h + 1]
    for r in rows[h + 1:]:
        if len(r) <= com_j or not r[com_j] or not r[year_j]:
            out.append(r)
            continue
        y = int(float(r[year_j]))
        if y < START:
            continue
        r = list(r)
        for c in countries:
            if r[col[c]] == "" or (c, r[com_j].upper()) not in base.index:
                continue
            o15, o20 = old.get((c, r[com_j], 2015)), old.get((c, r[com_j], 2020))
            new = base[(c, r[com_j].upper())]
            o19 = o15 + (o20 - o15) * (START - 2015) / 5 if o15 is not None and o20 is not None else o20
            if o19:
                r[col[c]] = repr(float(float(r[col[c]]) * new / o19))
                if y == 2020:
                    factors.append({"country": c, "demand": r[com_j], "old_2019": o19, "new_2019": new,
                                    "factor": new / o19})
            else:
                r[col[c]] = repr(float(new))
        out.append(r)
    return out, pd.DataFrame(factors)


def appliance_demands(path: Path = ROOT / "model" / "v5" / "VT_EUReg_RSD_V2p0" / "TechELC-RES.csv") -> pd.Series:
    """the households' lighting and appliances' 2019 demands (TechELC-RES's DEMAND table: the base year's own, as
    rsd.py and outside.py leave them): the projection starts from them, not from the base_all DD of an older build,
    whose values had Switzerland's 2020 demands 1.22 x its 2019 ones and Norway's and Iceland's 0.83 x (section 86)"""
    from datapipe.build import outside
    rows = list(csv.reader(open(path, newline="", encoding="utf-8")))
    head, demand, _, _, _ = outside.appliance_tables(rows)
    out = {}
    for d, r in demand.items():
        for j, c in enumerate(head):
            if len(c) == 2 and c.isupper() and j < len(r) and r[j].strip():
                out[(c, d.upper())] = float(r[j])
    s = pd.Series(out)
    s.index = s.index.set_names(["country", "demand"])
    return s


AGRICULTURE = "AGR_AGR_FOR_FIS"
OUTSIDE_AGR = ("UK", "NO")                    # in Eurostat's balances, not in JRC-IDEES


def agriculture_demands(year: int = START, path: Path = ROOT / "data" / "sources" / "eurostat" / "nrg_bal_c.parquet") -> pd.Series:
    """(country, AGR_AGR_FOR_FIS) -> agriculture's 2019 final energy, PJ: JRC-IDEES 2023's (the sum of its end uses, as
    datapipe.build.agr), Eurostat's FC_OTH_AF_E for the UK and Norway"""
    from datapipe.build import agr
    out = {(c, AGRICULTURE): float(v) for c, v in agr.from_jrc_idees(year)[0].items()}
    d = pd.read_parquet(path, columns=["nrg_bal", "siec", "geo", "time", "value"])
    d = d[(d["nrg_bal"] == "FC_OTH_AF_E") & (d["siec"] == "TOTAL") & (d["time"].astype(int) == year)]
    out.update({(c, AGRICULTURE): float(v) / 1000 for c, v in zip(d["geo"], d["value"]) if c in OUTSIDE_AGR})
    s = pd.Series(out)
    s.index = s.index.set_names(["country", "demand"])
    return s


def write_v5(dd: Path = BASE_DD) -> Path:
    rows = list(csv.reader(open(SOURCE / "Projection.csv", newline="", encoding="utf-8")))
    base = base_demands(dd)
    app = appliance_demands()
    base = pd.concat([base[~base.index.isin(app.index)], app])
    agri = agriculture_demands()
    base = pd.concat([base[~base.index.isin(agri.index)], agri])
    out, factors = rescale(rows, base)
    TARGET.mkdir(parents=True, exist_ok=True)
    with open(TARGET / "Projection.csv", "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(out)
    shutil.copy2(SOURCE / "_workbook.json", TARGET / "_workbook.json")
    factors.to_csv(TARGET.parent.parent.parent.parent / "docs" / "data" / "phase1_demand_factors.csv", index=False)
    return TARGET


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--dd", type=Path, default=BASE_DD)
    p.add_argument("--write", action="store_true")
    a = p.parse_args(argv)
    if a.write:
        print(f"-> {write_v5(a.dd)}")
        return
    rows = list(csv.reader(open(SOURCE / "Projection.csv", newline="", encoding="utf-8")))
    _, f = rescale(rows, base_demands(a.dd))
    print(f.groupby("demand")["factor"].describe(percentiles=[0.1, 0.5, 0.9]).round(2).to_string())


if __name__ == "__main__":
    sys.exit(main())
