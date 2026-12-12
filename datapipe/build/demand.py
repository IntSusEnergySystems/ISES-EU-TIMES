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
    """(country, AGR_AGR_FOR_FIS) -> agriculture's 2019 final energy, PJ: the sum of its end uses as datapipe.build.agr
    makes them (JRC-IDEES 2023 reconciled with Eurostat; the UK and Norway on a proxy's structure)"""
    from datapipe.build import agr
    # (the UK and Norway: their proxy structure on their Eurostat totals, agr.PROXY, section 109)
    out = {(c, AGRICULTURE): float(v) for c, v in agr.from_jrc_idees(year)[0].items()}
    s = pd.Series(out)
    s.index = s.index.set_names(["country", "demand"])
    return s


# the calibration years after the base year on their statistics (section 124): the 2016 Reference's path through
# 2019 has no COVID year nor energy crisis (the 2020 transport 1.12 x Eurostat, 2023's industry 1.05, its households
# 0.95; 162 and 123 of the gate's cells within 5 %). Each demand's 2020 and 2023 values are its 2019 base times the
# change of its sector's (or subsector's, or end use's) final energy in Eurostat's balances, and 2023 gets a row of
# its own (it was interpolated between 2020 and 2025); 2025 on keep the projection.
MILESTONES = (2020, 2023)
MILESTONE_BAL = {
    "AGR_Agr_For_Fis": ("FC_OTH_AF_E", "TOTAL"),
    "IIS": ("FC_IND_IS_E", "TOTAL"),
    **{d: ("FC_IND_NMM_E", "TOTAL") for d in ("ICM", "ILM", "IGF", "IGH", "INM")},
    **{d: ("FC_IND_CPC_E", "TOTAL") for d in ("ICH", "IAM", "ICL")},
    **{d: ("FC_IND_NFM_E", "TOTAL") for d in ("IAL", "ICU", "INF")},
    **{d: ("FC_IND_PPP_E", "TOTAL") for d in ("IPH", "IPL")},
    "IOI": ("FC_IND_E", "TOTAL"), "NEU": ("FC_NE", "TOTAL"),
    **{d: ("FC_TRA_ROAD_E", "TOTAL") for d in ("TCar", "TBus", "TMop", "TMot", "TLCV", "THDT")},
    **{d: ("FC_TRA_RAIL_E", "TOTAL") for d in ("TRai_Frt", "TRai_Pas_Conv", "TRai_Pas_Hspd", "TRai_Pas_Metro")},
    "TAvi_Pas_Dom": ("FC_TRA_DAVI_E", "TOTAL"),
    **{d: ("INTAVI", "TOTAL") for d in ("TAvi_Frt_Extra-EU", "TAvi_Frt_Intra-EU", "TAvi_Pas_Extra-EU", "TAvi_Pas_Intra-EU")},
    "TNav": (("FC_TRA_DNAVI_E", "INTMARB"), "TOTAL"),
    **{d: ("FC_OTH_HH_E", "E7000") for d in ("RCDR", "RCWA", "RDWA", "RLIG", "ROEL", "RREF")},
    **{d: ("FC_OTH_CP_E", "E7000") for d in ("NR_BuildLight", "NR_BuildTech", "NR_ICTM", "NR_Refrig", "NR_StLight",
                                             "NR_Vent")},
}
# the milestones' 2019 base: the latest regenerated case's COM_PROJ of 2019 (the base-year workbooks as last built:
# BASE_DD, the base-year build of 30 Nov, differs for INF in 11 countries and the services' electric uses in 3)
MILESTONE_BASE = ROOT / "tmp" / "v5" / "JRC_BAU" / "case" / "output.dd"
MILESTONE_CLIP = (0.3, 1.6)                     # outside: a break, not a change (aviation 2020: 0.4-0.45)


def milestone_index(years=MILESTONES, path: Path = ROOT / "data" / "sources" / "eurostat" / "nrg_bal_c.parquet") -> dict:
    """(country, demand, year) -> Eurostat's final energy of the demand's balance line in `year` over 2019"""
    d = pd.read_parquet(path, columns=["nrg_bal", "siec", "geo", "time", "value", "unit"])
    d = d[(d["unit"] == "TJ") & d["time"].astype(int).isin((START, *years))]
    v = d.groupby(["nrg_bal", "siec", "geo", d["time"].astype(int)])["value"].sum(min_count=1)
    out = {}
    for dem, (bals, siec) in MILESTONE_BAL.items():
        bals = bals if isinstance(bals, tuple) else (bals,)
        for geo in d["geo"].unique():
            get = lambda y: sum(float(v.get((b, siec, geo, y), 0.0) or 0.0) for b in bals)
            b0 = get(START)
            if b0 <= 0:
                continue
            for y in years:
                r = get(y) / b0
                if r > 0 and MILESTONE_CLIP[0] <= r <= MILESTONE_CLIP[1]:
                    out[(geo, dem, y)] = r
    return out


def milestones(rows: list[list[str]], base: pd.Series, index: dict, years=MILESTONES) -> tuple[list[list[str]], int]:
    """the Projection rows with each demand's 2020 on base_2019 x its index, and a 2023 row on base_2019 x its index
    (the projection interpolated between 2020 and 2025 where the index or the base is missing); values set"""
    h = next(i for i, r in enumerate(rows) if "Cset_CN" in r)
    head = rows[h]
    col = {v: j for j, v in enumerate(head)}
    yj, cj = col["Year"], col["Cset_CN"]
    countries = [v for v in head if len(v) == 2 and v.isupper()]
    out, n = [list(r) for r in rows], 0
    by = {(r[cj], r[yj]): r for r in out[h + 1:] if len(r) > cj and r[cj] and r[yj]}
    num = lambda r, c: float(r[col[c]]) if r is not None and r[col[c]] != "" else None
    new_rows = []
    for dem in sorted({k[0] for k in by}):
        r20, r25 = by.get((dem, "2020")), by.get((dem, "2025"))
        if r20 is None:
            continue
        old20 = {c: num(r20, c) for c in countries}
        for y in years:
            r = r20 if y == 2020 else (by.get((dem, str(y))) or list(r20))
            if y != 2020 and (dem, str(y)) not in by:
                r[yj] = str(y)
                new_rows.append(r)
            for c in countries:
                k = index.get((c, dem, y))
                b = base.get((c, dem.upper()))
                if k is not None and b is not None and old20[c] is not None:
                    r[col[c]] = repr(float(b * k))
                    n += 1
                elif y != 2020 and old20[c] is not None:
                    o25 = num(r25, c)
                    r[col[c]] = repr(float(old20[c] + ((o25 if o25 is not None else old20[c]) - old20[c]) * (y - 2020) / 5))
    return out + new_rows, n


def write_v5(dd: Path = BASE_DD) -> Path:
    rows = list(csv.reader(open(SOURCE / "Projection.csv", newline="", encoding="utf-8")))
    base = base_demands(dd)
    app = appliance_demands()
    base = pd.concat([base[~base.index.isin(app.index)], app])
    agri = agriculture_demands()
    base = pd.concat([base[~base.index.isin(agri.index)], agri])
    out, factors = rescale(rows, base)
    mbase = base_demands(MILESTONE_BASE) if MILESTONE_BASE.exists() else base
    mbase = pd.concat([mbase[~mbase.index.isin(app.index)], app])
    mbase = pd.concat([mbase[~mbase.index.isin(agri.index)], agri])
    out, n = milestones(out, mbase, milestone_index())
    print(f"Projection.csv: {n} demands of 2020 and 2023 on their statistics' change since 2019")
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
