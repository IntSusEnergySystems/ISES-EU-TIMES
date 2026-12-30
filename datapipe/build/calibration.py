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
  TRADST, which TRAFINOIL counts), the liquid biofuels blended into these oils included since section 138 (the
  aggregate counts the blends whole, biofuel and fossil oil alike);
- households (FC_OTH_HH_E), services (FC_OTH_CP_E);
- products: solid fuels C0000X0350-0370 + P1000 + S2000, oil O4000XBIO, gas G3000 + C0350-0370, heat H8000, bio
  (the template's "Bio total") R5110-5150_W6000RI + R5300.

Regions without Eurostat 2019 data (the western Balkans, not in the 31-region runs) keep their 2015-based values. The
template's residential solid-fuel UP block was labelled INDFINSOLID (it repeated industry's bound with households'
values; the DD kept industry's): labelled RSDCOA here.

Anchoring on Eurostat 2019 is not what write_v5 does: with a band at the base year, it would contradict the
base year wherever the templates do not match Eurostat yet (the gate's table: 122 of 555 cells within 5 % on the
fifth v5 solve), and the old 2015 anchor did so on a different definition (Germany's services oil: 266 PJ in nrg_110a
2015, 140 in nrg_bal_c 2019; the interpolated 2019 floor of 252 PJ took 113 PJ of dummy oil). The corridor restrains
the path relative to the base year; matching the base year to statistics is the templates' job. So write_v5
anchors it on the model's own base year B (the aggregates' 2019 production in the last solve, data/JRC_BAU_v5,
without the dummy imports): the 2015 column becomes 2019 with a band 0.9-1.1 B (room for the base year to move as
the templates are fixed), the 2030 and 2050 columns the template's factors times B, the UP side + 0.1 PJ; the floors
of RSD/COM gas and heat scaled down where their path exceeds 0.9 x Eurostat in 2023 or 2025 (on 2024's; decision
D12: datapipe.build.settings.CALIBRATION), the years of the annual caps (section 33: a floor above a cap on the same COM_BNDPRD made the model infeasible). The LO side is anchored on
min(B, Eurostat 2019) and the UP side on max(B, Eurostat 2019) (section 35): re-based on B alone, the corridor kept
each solve's base-year shortfall (Romania's services bio capped at 0.21 PJ, Eurostat 4.3, the boilers idle and the
heat imported as a dummy). To be
rerun when the base year changes much (it reads a solved case: not in datapipe.build.all). final_energy (Eurostat in
the old definitions) stays for the comparison.

    .venv/bin/python -m datapipe.build.calibration [--year 2019] [--write | --annual | --biofuel]

--annual rewrites what does not need a solved case: the heat and gas caps and the biofuel band of the calibration
years, and the floors of the corridor already written reconciled with them (section 126).
"""
import argparse
import csv
import json
import shutil
import sys
from pathlib import Path

import duckdb
import pandas as pd

from datapipe.build.settings import CALIBRATION

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "model" / "veda" / "SuppXLS" / "Scen_ZATEMP_Calibration"
TARGET = ROOT / "model" / "v5" / "SuppXLS" / "Scen_ZATEMP_Calibration"
SHEET = "Calibration_2015-2050.csv"
EUROSTAT = ROOT / "data" / "sources" / "eurostat" / "nrg_bal_c.parquet"
SECTOR = {"Industry": "IND", "Transport": "TRA", "Residential": "RSD", "Services": "COM"}
BALANCE = {"TRA": ["FC_TRA_E", "INTAVI"], "RSD": ["FC_OTH_HH_E"], "COM": ["FC_OTH_CP_E"]}
SIEC = {"SOLID": ["C0000X0350-0370", "P1000", "S2000"], "OIL": ["O4000XBIO"], "GAS": ["G3000", "C0350-0370"],
        "HEAT": ["H8000"], "BIO": ["R5110-5150_W6000RI", "R5300"]}
# the buildings' oil devices burn the blended liquid biofuels, their biomass boilers the charcoal and renewable waste
# too: the corridor counts them as the services' reconciliation does (datapipe.build.com.products, section 97)
BUILDINGS = {"OIL": ["R5210B", "R5210P", "R5220B", "R5220P", "R5230B", "R5230P", "R5290"], "BIO": ["R5160", "W6210"],
             "SOL": ["RA410"]}                       # (solar thermal heat, the buildings' group since the sixty-fifth cycle)
SOURCE_COLS = {"SOLID": 107, "OIL": 108, "GAS": 109, "HEAT": 110, "BIO": 112}   # DD..DI of the sheet: 2015, PJ
REGION_COL, SECTOR_COL = 104, 105                                                 # DA, DB


def group(commodity: str) -> str:
    c = commodity.upper()
    for suffix, g in (("SOLID", "SOLID"), ("COA", "SOLID"), ("OIL", "OIL"), ("GAS", "GAS"), ("HET", "HEAT"),
                      ("BIO", "BIO"), ("SOL", "SOL")):
        if c.endswith(suffix):
            return g
    raise ValueError(commodity)


def _industry_group(product: str) -> str | None:
    if product.startswith("2"):
        return "SOLID"
    if product.startswith("3"):
        return "OIL"
    if product == "4100":
        return "GASNAT"                  # natural gas alone (section 138); with the derived gases it is GAS
    if product.startswith("42"):
        return "GASDER"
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
            if g in ("GASNAT", "GASDER"):
                out[(geo, "IND", "GAS")] = out.get((geo, "IND", "GAS"), 0.0) + v / 1000
    codes = {s: g for g, ss in SIEC.items() for s in ss}
    buildings = {**codes, **{s: g for g, ss in BUILDINGS.items() for s in ss}}
    d = pd.read_parquet(path, columns=["nrg_bal", "siec", "geo", "time", "value"])
    d = d[(d["time"].astype(int) == year) & d["siec"].isin(list(buildings) + ["O4680"])
          & d["nrg_bal"].isin([b for bs in BALANCE.values() for b in bs] + ["INTMARB"])]
    v = d.groupby(["nrg_bal", "siec", "geo"])["value"].sum(min_count=1).fillna(0.0)
    for (bal, siec, geo), x in v.items():
        for sector, bals in BALANCE.items():
            cs = buildings if sector in ("RSD", "COM", "TRA") else codes     # transport too since section 138
            if bal in bals and siec in cs:
                key = (geo, sector, cs[siec])
                out[key] = out.get(key, 0.0) + x / 1000
    for geo in d["geo"].unique():               # the bunkers' oil other than fuel oil: the model's TRADST; their liquid
        oil, rfo = v.get(("INTMARB", "O4000XBIO", geo), 0.0), v.get(("INTMARB", "O4680", geo), 0.0)   # biofuels too
        bio = sum(v.get(("INTMARB", s, geo), 0.0) for s in BUILDINGS["OIL"])
        out[(geo, "TRA", "OIL")] = out.get((geo, "TRA", "OIL"), 0.0) + (max(oil - rfo, 0.0) + bio) / 1000
    # industry's solid fuels as INDFINSOLID counts them: everything the processes burn, the blast furnaces' coke and
    # coal included (FC_IND_E + TI_BF_E, 2019 methodology); the old convention left out the coke equal to the
    # furnaces' gas, and with the furnaces on JRC-IDEES's steel the corridor capped them (section 101)
    solids = pd.read_parquet(path, columns=["nrg_bal", "siec", "geo", "time", "value"])
    solids = solids[(solids["time"].astype(int) == year) & solids["siec"].isin(SIEC["SOLID"])
                    & solids["nrg_bal"].isin(["FC_IND_E", "TI_BF_E"])]
    for geo, v in solids.groupby("geo")["value"].sum().items():
        out[(geo, "IND", "SOLID")] = v / 1000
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


def model_base_year(case: str = "JRC_BAU_v5", year: int = 2019, data: Path = ROOT / "data") -> pd.Series:
    """(region, commodity) -> the base year's production of the corridor's aggregates in a solved case (VAR_Comprd,
    PJ), without what the dummy import supplies; an aggregate's (COM_AGG) is the sum of its members'"""
    r = pd.read_parquet(data / case / "results.parquet")
    for c in ("attribute", "commodity", "process", "period", "region"):
        r[c] = r[c].astype(str)
    r["region"], r["commodity"] = r["region"].str.upper(), r["commodity"].str.upper()
    com = {c.upper() for c in AGGREGATES}
    members = aggregate_members(data / case / "inputs_params.parquet")
    r = r[(r["period"] == str(year)) & r["commodity"].isin(com | {m for ms in members.values() for m in ms})]
    made = r[r["attribute"] == "VAR_Comprd"].groupby(["region", "commodity"])["value"].sum()
    dummy = r[(r["attribute"] == "VAR_FOut") & (r["process"] == "IMPNRGZ")].groupby(["region", "commodity"])["value"].sum()

    def roll_up(s: pd.Series) -> pd.Series:
        """an aggregate of the corridor (COM_AGG) takes the sum of its members' production in every region, never its
        own record; the members stay under their own names too (INDGAS is one, and has a band of its own). TIMES-OS
        reports an aggregate's own production as zero, or barrier noise (1e-9: INDFINOIL in 2019), where no bound or
        UC touched it, and as its members' surplus where one did (191 PJ of heavy fuel oil made and not burnt in the
        sixty-second BAU): neither is the aggregate's production"""
        v = {(g, c): float(x) for (g, c), x in s.items()}
        for a, ms in members.items():
            if a not in com:
                continue
            tot: dict = {}
            for (g, c), x in v.items():
                if c in ms:
                    tot[g] = tot.get(g, 0.0) + x
            for g, x in tot.items():
                v[(g, a)] = x
        return pd.Series(v, dtype=float)

    out = roll_up(made).sub(roll_up(dummy), fill_value=0.0).clip(lower=0.0)
    out = out[[c in com for _, c in out.index]]
    out.index = pd.MultiIndex.from_tuples([(a, b) for a, b in out.index], names=["region", "commodity"])
    return out


AGGREGATES = ("INDFINSOLID", "INDFINGAS", "INDGAS", "TRAFINOIL", "RSDFINOIL", "COMFINOIL", "RSDGAS", "COMGAS", "RSDHET",
              "COMHET", "RSDBIO", "COMBIO", "RSDCOA", "COMCOA", "INDFINOIL", "RSDSOL", "COMSOL", "TRAGAS")
MEMBERS = {"INDFINOIL": ("INDHFO", "INDLFO", "INDLPG", "INDNAP", "INDRFG")}       # the DD's COM_AGG, without a case at hand


def aggregate_members(inputs) -> dict:
    """aggregate -> its member commodities (COM_AGG of a case's inputs_*.parquet, any region)"""
    inputs = Path(inputs)
    if not inputs.exists():
        return MEMBERS
    d = duckdb.sql(f"SELECT DISTINCT upper(d3) AS member, upper(d4) AS agg FROM read_parquet('{inputs}') "
                   f"WHERE param = 'COM_AGG'").df()
    return {a: tuple(sorted(g["member"])) for a, g in d.groupby("agg")} if len(d) else MEMBERS


# aggregates with no LO side in the base year (section 121): the industry solids' LO, min(B, FC_IND_E + TI_BF_E), took
# Eurostat's ferro-alloy reductants in Norway (24.2 PJ), which the model has no solid-fuel user for: its finishing
# mills made 0.63 Mt of steel for a demand of 0.51, on dummy crude steel, to burn it; dropped in every region, the
# fast case's gate and industry cells did not move (experiment JRC_BAU_v5_fast_indlo): industry's calibration is in its
# coefficients (section 78). The later columns keep the template's path.
# (section 138) the biomass of the buildings may be in surplus (its balance is LO): the corridor's floor on its production
# in the calibration years was met by producing and throwing it away, not by burning it: 185 PJ of RSDBIO in 2023 and
# 382 PJ in 2025 in the fifty-ninth fast case (France 27 and 65 PJ above what its boilers burnt, Poland 39 and 53,
# Romania 23 and 41). There the production floor is 0 and the band is on the consumption (MS_UC, milestone_bounds); the
# base year's floor stays (NO_LO is the solids' alone)
NO_LO: set = {"INDFINSOLID"}
UP_ON_STATS: set = set()   # aggregates whose UP side is anchored on Eurostat alone: none since the households'
                           # heaters are on their useful heat (heaters.py; section 70), which RSDBIO's cap did by hand


def rewrite_on_base_year(rows: list[list[str]], base: pd.Series, year: int, band: tuple = (0.9, 1.1),
                         regions: set | None = None, stats: pd.Series | None = None,
                         up_on_stats: set = UP_ON_STATS) -> tuple[list[list[str]], int]:
    """the sheet anchored on the model's own base year: the first year column becomes `year` with the band `band`
    (LO, UP) around the base-year value B, the later columns the template's factors (row 1) times B; plus 0.1 PJ on
    the UP side, so that an aggregate the base year does not produce stays possible. With `stats` (Eurostat by
    country, sector, group: final_energy) the LO side is anchored on min(B, Eurostat) and the UP side on max(B,
    Eurostat): a corridor re-based on a solve whose base year fell short of its stock's needs kept that shortfall.
    For the aggregates in `up_on_stats` the UP side is Eurostat alone: the households' heaters can each deliver 1.4-2 x
    their fuel's 2019 useful heat, the mix is the model's choice, and on max(B, Eurostat) the cheap biomass kept its
    excess from solve to solve (France's households 113 TWh against 76; section 66). Only the biomass: with every
    household fuel on Eurostat the cooking and water heating stocks, which cannot switch fuel, and the UK's demand,
    above the statistic, went short (section 67)"""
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
            if regions is not None and r[b] not in regions:
                continue
            v = float(base.get((r[b], r[b + 2].upper()), 0.0))
            lo = r[b + 4] == "LO"
            e = stats.get((r[b], r[b + 2][:3].upper(), group(r[b + 2]))) if stats is not None else None
            if e is not None and not pd.isna(e):
                v = min(v, float(e)) if lo else (float(e) if r[b + 2].upper() in up_on_stats else max(v, float(e)))
            for j in (b + 5, b + 6, b + 7):
                if r[j] in ("", None):
                    continue
                f = (band[0] if lo else band[1]) if j == b + 5 else float(out[0][j])
                r[j] = repr(f * v + (0.0 if lo else 0.1))
            if lo and r[b + 2].upper() in NO_LO and r[b + 5] not in ("", None):
                r[b + 5] = "0"
            n += 1
    return out, n


def drop_lo(rows: list[list[str]], names: set = NO_LO) -> tuple[list[list[str]], int]:
    """the corridor sheet with the base-year LO of the aggregates `names` at 0 (no floor), the rest as it is; rows
    changed (a rerun changes none)"""
    out = [list(r) for r in rows]
    n = 0
    for b in blocks(out):
        for r in out[4:]:
            if len(r) <= b + 7 or r[b + 3] != "COM_BNDPRD" or r[b + 4] != "LO" or r[b + 2].upper() not in names:
                continue
            if r[b + 5] not in ("", None, "0"):
                r[b + 5] = "0"
                n += 1
    return out, n


HEAT_SHEET, GAS_SHEET = "Heat_Calibration.csv", "Gas_Calibration.csv"
CAL_YEARS = {"2010": 2019, "2011": 2023, "2012": 2025, "2013": None, "2014": None}     # template column -> milestone
SECTOR_BAL = {"IND": "FC_IND_E", "RSD": "FC_OTH_HH_E", "COM": "FC_OTH_CP_E", "AGR": "FC_OTH_AF_E", "TRA": "FC_TRA_E"}


def _years(years) -> dict:
    """milestone -> the statistics' year it is held to: a mapping as it is (CALIBRATION), years as themselves"""
    return dict(years) if isinstance(years, dict) else {int(y): int(y) for y in years}


def heat_gas(years=CALIBRATION, path: Path = EUROSTAT) -> pd.Series:
    """PJ by (country, sector, HEAT|GAS, milestone): Eurostat's final consumption of derived heat (H8000) and of gas
    (natural gas and manufactured gases, the old balances' "Gas") by sector, in the year each milestone is held to
    (`years`: milestone -> year, D12's 2025 on 2024; or a list of years)"""
    stat = {s: m for m, s in _years(years).items()}
    d = pd.read_parquet(path, columns=["nrg_bal", "siec", "geo", "time", "value"])
    d = d[d["time"].astype(int).isin(stat) & d["nrg_bal"].isin(SECTOR_BAL.values())
          & d["siec"].isin(["H8000", "G3000", "C0350-0370"])]
    inv = {v: k for k, v in SECTOR_BAL.items()}
    d = d.assign(sector=d["nrg_bal"].map(inv), kind=d["siec"].map(lambda x: "HEAT" if x == "H8000" else "GAS"),
                 year=d["time"].astype(int).map(stat))
    return d.groupby(["geo", "sector", "kind", "year"])["value"].sum(min_count=1).dropna() / 1000


def rewrite_annual(rows: list[list[str]], values: pd.Series, kind: str, skip_base: set, no_cap: set = frozenset()
                   ) -> tuple[list[list[str]], int]:
    """the 2010-2014 calibration bounds (1.05 x Eurostat, Heat_ or Gas_Calibration) as 2019, 2023 and 2025 bounds
    from Eurostat (`values` by milestone: 2025 on 2024's; 2013 and 2014 emptied); the base year 2019 only for the
    sectors not in `skip_base`; the (kind, sector) of `no_cap` in no year"""
    out = [list(r) for r in rows]
    i = next(k for k, r in enumerate(out) if "Region" in r and "2010" in r)
    head = out[i]
    cols = {y: head.index(y) for y in CAL_YEARS}
    factor = 1.05
    for y, j in cols.items():
        head[j] = str(CAL_YEARS[y]) if CAL_YEARS[y] else ""
    n = 0
    for r in out[i + 1:]:
        if len(r) <= max(cols.values()) or not r[head.index("Region")].strip():
            continue
        g = r[head.index("Region")]
        com = r[head.index("CSET_CN")]
        sector = (r[head.index("PSET_PN")][:3] if kind == "HEAT" else com[:3]).upper()
        for y, j in cols.items():
            yy = CAL_YEARS[y]
            if yy is None or (yy == 2019 and sector in skip_base) or (kind, sector) in no_cap:
                r[j] = ""
                continue
            v = values.get((g, sector, kind, yy))
            r[j] = repr(float(factor * v)) if v is not None else ""
        n += 1
    return out, n


FLOOR_STAT = {"RSDGAS": ("RSD", "GAS"), "COMGAS": ("COM", "GAS"), "RSDHET": ("RSD", "HEAT"), "COMHET": ("COM", "HEAT")}


def _path(points: list[tuple[int, float]], t: int) -> float | None:
    """a corridor bound at year t: its value there, or interpolated between the year columns around it"""
    for (a, va), (b, vb) in zip(points, points[1:]):
        if a <= t <= b:
            return va + (vb - va) * (t - a) / (b - a)
    return next((v for y, v in points if y == t), None)


def reconcile_floors(rows: list[list[str]], values: pd.Series, years: dict, ratio: float = 0.9) -> tuple[list[list[str]], int]:
    """the corridor's floors (COM_BNDPRD LO of RSD/COM gas and heat) scaled down, per region, so that their path stays
    at or below `ratio` times Eurostat in the years of the annual calibration (`years`: kind -> sector -> years),
    whose caps are 1.05 times Eurostat on the same aggregates: a floor from the model's own base year above the
    statistics of 2020 or 2023 (the gas crisis) made the model infeasible (2023 and 2025 since D12)"""
    out, n = [list(r) for r in rows], 0
    for b in blocks(out):
        cols = [(j, int(out[3][j])) for j in (b + 5, b + 6, b + 7) if out[3][j].strip().isdigit()]
        for r in out[4:]:
            if len(r) <= b + 7 or r[b + 3] != "COM_BNDPRD" or r[b + 4] != "LO" or r[b + 2] not in FLOOR_STAT:
                continue
            sector, kind = FLOOR_STAT[r[b + 2]]
            points = [(y, float(r[j])) for j, y in cols if r[j].strip()]
            k = 1.0
            for t in years.get(kind, {}).get(sector, ()):
                lo, v = _path(points, t), values.get((r[b], sector, kind, t))
                if lo and lo > 0 and v is not None:
                    k = min(k, ratio * float(v) / lo)
            if k < 1.0:
                for j, _ in cols:
                    if r[j].strip():
                        r[j] = repr(float(r[j]) * max(k, 0.0))
                n += 1
    return out, n


BIO_SHEET, BIO_YEARS, BIO_MARGIN = "Biofuel_Calibration.csv", CALIBRATION, 0.98
# what the model's blending can reach: in 2019 the diesel blend is FAME only (the HVO and Fischer-Tropsch plants are
# not in the base year's stock; the fourteenth solve topped at 8.6 % in Finland, Norway and Sweden, whose 2019 diesel
# had 12-25 % with HVO), the petrol blend stays at E10's 6.7 % (energy) in 2019 and reaches 13.6 % in 2023
BIO_CAP = {("DSL", 2019): 0.085, ("GSL", 2019): 0.065, ("GSL", 2023): 0.13, ("GSL", 2025): 0.13}
BLENDS = {"DSL": ("BLDDSL", "TRADST", ["R5220B", "R5220P"], ["O4671XR5220B"]),
          "GSL": ("BLDGSLSP95", "TRAGSLSP95", ["R5210B", "R5210P"], ["O4652XR5210B"])}
# the other blenders of a blend, (blender, blended fuel), whose biofuel and output the band counts too (section 138):
# E85 (TRAGSLE85, 85 % ethanol) is a member of TRAFINOIL, so the fifty-ninth fast case met the transport-oil floor with
# it, outside the petrol band: Germany's blender took 6,166 kt of ethanol in 2025 and the gate's transport bioenergy
# stood at 2.46 x Eurostat's. Eurostat counts E85's ethanol in the petrol share (R5210P in FC_TRA_E)
EXTRA_BLENDERS = {"GSL": [("BLDGSLE85", "TRAGSLE85")]}


def biofuel_shares(years=BIO_YEARS, path: Path = EUROSTAT) -> pd.DataFrame:
    """(blend, country) x milestone: Eurostat's biofuel share of transport's diesel (biodiesel over biodiesel and
    fossil gas oil, the maritime bunkers' gas oil included: the model's bunkers burn its transport diesel) and petrol,
    in the year each milestone is held to (`years`, as heat_gas)"""
    stat = {s: m for m, s in _years(years).items()}
    d = pd.read_parquet(path, columns=["nrg_bal", "siec", "geo", "time", "value"])
    d = d[d["time"].astype(int).isin(stat) & d["nrg_bal"].isin(["FC_TRA_E", "INTMARB"])]
    d = d.assign(time=d["time"].astype(int).map(stat))
    v = d.groupby(["nrg_bal", "siec", "geo", "time"])["value"].sum()
    out = {}
    for blend, (_, _, bio, fossil) in BLENDS.items():
        b = sum(v.xs(("FC_TRA_E", s), level=["nrg_bal", "siec"], drop_level=True) for s in bio if ("FC_TRA_E", s) in
                v.index.droplevel([2, 3]))
        f = sum(v.xs((n, s), level=["nrg_bal", "siec"]) for s in fossil for n in (("FC_TRA_E", "INTMARB") if blend == "DSL"
                else ("FC_TRA_E",)) if (n, s) in v.index.droplevel([2, 3]))
        share = (b / (b + f)).dropna()
        for (geo, y), s in share.items():
            out[(blend, geo, int(y))] = float(s)
    s = pd.Series(out)
    s.index = s.index.set_names(["blend", "country", "year"])
    return s.unstack("year")


def fill_gaps(shares: pd.DataFrame) -> pd.DataFrame:
    """the shares with a 0 or a missing value after a positive share replaced by the last positive one (along the
    milestones); a blend never reported positive keeps its 0"""
    s = shares.sort_index(axis=1)
    return s.mask(s <= 0).ffill(axis=1).where(lambda x: x.notna(), s)


def capped(shares: pd.DataFrame, caps: dict = BIO_CAP) -> pd.DataFrame:
    """the shares at most what the model's blending can reach (BIO_CAP, by blend and year)"""
    out = shares.copy()
    for (blend, y), cap in caps.items():
        if y in out.columns:
            rows = out.index.get_level_values("blend") == blend
            out.loc[rows, y] = out.loc[rows, y].clip(upper=cap)
    return out


# the blend two-sided (section 112): the template's floors (bio-ETBE at least 7.6 % of the petrol blend's mass in
# every country, the model counting the whole ETBE as biofuel) and the E5 wall's cheap ethanol made 9 % of the petrol
# blend bio everywhere: Italy's 29.7 PJ against Eurostat's 1.3, Germany's 66.3 against 30.1. The blend is also at most
# BIO_UPPER x Eurostat's share, in 2019 and (D12, section 126) in 2023 and 2025, whose transport bioenergy was 1.2-1.8 x
# Eurostat's under the template's floors and the EU targets (both from 2030 now: datapipe/build/blending.py,
# model/v5/uc_rebase.csv). A share of 0 after a positive one (Greece's and Croatia's diesel in 2023-2024) is a
# reporting gap and a missing one a country Eurostat no longer covers (the UK after 2019): no cap, and the floor on the
# last share reported (fill_gaps)
BIO_UPPER, BIO_UP_YEARS = 1.02, (2019,)                # (1.02 x in 2019, 2023 and 2025 until the sixty-sixth: from 2023 the
BIO_LO_YEARS = (2019,)                                  # biofuel's energy is banded, MS_FLO; the share bands are 2019's alone)
# the 2019 floor on Eurostat's share itself: at 0.97 the blend sat at the band's cheap end and the gate's transport
# bioenergy at 0.92-0.95 in Germany, Denmark, the Netherlands and the UK (the forty-ninth fast case)
BIO_MARGIN_BY_YEAR = {2019: 1.0}


def biofuel_sheet(shares: pd.DataFrame, regions: list[str], margin: float = BIO_MARGIN,
                  upper: pd.DataFrame | None = None, up: float = BIO_UPPER) -> list[list[str]]:
    """Scen_ZATEMP_Calibration's Biofuel_Calibration: for each blend and year of `shares`, UC_CAL_BIO<blend> (each
    region): the blender's green certificates (its biofuel, PJ) at least `margin` x the share times its output of the
    blend; RHS 0 in the calibration years only (option 1: no extrapolation), the EU targets taking over from 2030;
    and for each year of `upper` (Eurostat's shares, uncapped), UC_CAL_BIOUP<blend>: at most `up` x the share"""
    rows = [["", "", "~UC_SETS: R_E: AllRegions"], []]
    tables = [(y, "LO", "UC_CAL_BIO", shares, BIO_MARGIN_BY_YEAR.get(y, margin) if margin == BIO_MARGIN else margin)
              for y in shares.columns]
    if upper is not None:
        tables += [(y, "UP", "UC_CAL_BIOUP", upper, up) for y in upper.columns]
    for y, lim, name, table, k in tables:
        rows += [["", "", "", "", "", f"~UC_T: UC_FLO~{y}~{lim}"],
                 ["", "", "UC_N", "PSET_PN", "CSET_CN", *regions, "UC_RHSRT", "UC_RHSRT~0"]]
        for blend, (proc, out, _, _) in BLENDS.items():
            have = [g for g in regions if (blend, g) in table.index and pd.notna(table.at[(blend, g), y])]
            for i, (blender, fuel) in enumerate([(proc, out), *EXTRA_BLENDERS.get(blend, ())]):
                rows.append(["", "", f"{name}{blend}", blender, "GREENCERT-FIN",
                             *["1" if g in have else "" for g in regions], "0", "1" if i == 0 else ""])
                rows.append(["", "", f"{name}{blend}", blender, fuel,
                             *[repr(-k * float(table.at[(blend, g), y])) if g in have else "" for g in regions], "", ""])
        rows.append([])
    return rows


def write_biofuel(regions: list[str] | None = None) -> Path:
    """Biofuel_Calibration alone (it needs no solved case): the regions those of the sheet already written"""
    if regions is None:
        rows = list(csv.reader(open(TARGET / BIO_SHEET, newline="", encoding="utf-8")))
        head = next(r for r in rows if "UC_N" in r)
        regions = head[head.index("CSET_CN") + 1:head.index("UC_RHSRT")]
    shares = biofuel_shares({m: s for m, s in CALIBRATION.items() if m in BIO_LO_YEARS})
    upper = shares[[y for y in BIO_UP_YEARS if y in shares.columns]]
    with open(TARGET / BIO_SHEET, "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh).writerows(biofuel_sheet(capped(fill_gaps(shares)), regions, upper=upper.where(upper > 0)))
    book = json.loads((TARGET / "_workbook.json").read_text())
    if not any(s["csv"] == BIO_SHEET for s in book["sheets"]):
        book["sheets"].append({"title": "Biofuel Calibration", "csv": BIO_SHEET})
        (TARGET / "_workbook.json").write_text(json.dumps(book, indent=1) + "\n")
    return TARGET / BIO_SHEET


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


SKIPS = {"HEAT": {"RSD", "COM", "AGR"}, "GAS": {"RSD", "COM", "TRA", "AGR", "IND"}}   # no base-year cap (sections 31-33)
# (section 138) no cap in any year: industry's gas is the milestone corridor's (INDGAS within 0.98-1.03 of the model's
# path). The annual cap, 1.05 x Eurostat's gas with the derived gases, sat under the path's floor in nine countries
# (Italy 428 PJ against 541, Finland 27 against 36: the base year's natural gas above the statistic) and under the
# corridor's own cap elsewhere; the run folder would have stopped on them
NO_CAP: set = {("GAS", "IND")}


def _floor_years(year: int = 2019) -> dict:
    """kind -> sector -> the milestones whose annual caps the corridor's floors must stay under"""
    return {kind: {s: [y for y in CAL_YEARS.values() if y and not (y == year and s in skip)] for s in SECTOR_BAL}
            for kind, skip in SKIPS.items()}


def write_annual(hg: pd.Series) -> None:
    """Heat_ and Gas_Calibration from the template on `hg` (heat_gas)"""
    for sheet, kind in ((HEAT_SHEET, "HEAT"), (GAS_SHEET, "GAS")):
        rows = list(csv.reader(open(SOURCE / sheet, newline="", encoding="utf-8")))
        out, n = rewrite_annual(rows, hg, kind, SKIPS[kind], NO_CAP)
        with open(TARGET / sheet, "w", newline="", encoding="utf-8") as fh:
            csv.writer(fh).writerows(out)
        print(f"{sheet}: {n} rows as {'/'.join(str(y) for y in CAL_YEARS.values() if y)} bounds from Eurostat")


def write_v5(year: int = 2019, case: str = "JRC_BAU_v5") -> Path:
    base = model_base_year(case, year)
    out, n = rewrite_on_base_year(_read(), base, year, regions=set(base.index.get_level_values("region")),
                                  stats=final_energy(year))
    hg = heat_gas()
    out, m = reconcile_floors(out, hg, _floor_years(year))
    TARGET.mkdir(parents=True, exist_ok=True)
    with open(TARGET / SHEET, "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh).writerows(out)
    if not (TARGET / "_workbook.json").exists():       # the overlay's list keeps the sheets the other builders added
        shutil.copy2(SOURCE / "_workbook.json", TARGET / "_workbook.json")
    print(f"{n} bounds rows re-based on the base year {year} of {case}; {m} floors lowered under the annual statistics")
    write_annual(hg)
    write_biofuel(sorted(set(base.index.get_level_values("region"))))
    print(f"{BIO_SHEET}: the biofuel blend of {sorted(BIO_YEARS)} from Eurostat")
    return TARGET


def annual(year: int = 2019) -> Path:
    """the calibration years' sheets without a solved case (D12, section 126): the heat and gas caps and the biofuel
    band rewritten, and the floors of the corridor already written (on the base year of an earlier solve) reconciled
    with the caps; floors already lowered for other years stay lowered (they only loosen)"""
    hg = heat_gas()
    rows = list(csv.reader(open(TARGET / SHEET, newline="", encoding="utf-8")))
    out, m = reconcile_floors(rows, hg, _floor_years(year))
    with open(TARGET / SHEET, "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh).writerows(out)
    print(f"{SHEET}: {m} floors lowered under the annual statistics")
    write_annual(hg)
    write_biofuel()
    print(f"{BIO_SHEET}: the biofuel blend of {sorted(BIO_YEARS)} from Eurostat")
    return TARGET


# the corridor in the calibration years after 2019 (D12; section 130): interpolated between 2019's narrow band and
# 2030's wide one, it held nothing, and the fifty-sixth fast case's industry burned 0.77 x Eurostat's gas in 2023 and
# 0.72 x 2024's in 2025, coal 1.08 x (2019: 0.98 and 0.88): the model switched fuels with 2022-2023's prices as
# history did not (Germany 143 TWh of gas against 198).
#
# Section 138: the bands are around the model's own path, its 2019 value times Eurostat's change since 2019 (within
# MS_BAND), no longer around the range between Eurostat's value and that path. The corridor measures what the model
# produces, the gate what the sectors consume: the gas floor sat at 0.95 x Eurostat in the corridor's units (INDFINGAS,
# natural gas and the steel works' gases) where the gate showed 0.79 x for Germany, whose 2019 is at 1.01, and 0.82 x
# for the countries together (2 of 24 cells within 5 % in 2023). On the path, a calibration year's ratio to Eurostat is
# its 2019 one: where the base year is right the cell passes; where it is not, the error stays visible as the base
# year's, to be fixed there (the IND port, decision D11), not blurred by a drift. The band is narrower than the gate's
# tolerance, so that a solution resting on a bound is within 5 % whenever 2019 is within 2 %.
MS_SHEET, MS_TITLE = "Corridor_Milestones.csv", "Corridor Milestones"
MS_AGG = {"INDGAS": ("IND", "GASNAT", ("LO", "UP")),             # natural gas alone against Eurostat's 4100: a member of
                                                               # the FX INDFINGAS, so it cannot be in surplus (a floor is burnt)
          "INDFINSOLID": ("IND", "SOLID", ("LO", "UP")),         # its floor 0 (NO_LO): capped only
          "TRAFINOIL": ("TRA", "OIL", ("LO", "UP")),             # the liquid transport fuels, the biofuels blended included
          "INDFINOIL": ("IND", "OIL", ("LO", "UP")),             # the carriers INDHFO, INDLFO ... alone could be dumped;
          "RSDFINOIL": ("RSD", "OIL", ("LO", "UP")),             # the aggregates are FX: burnt, not dumped
          "COMFINOIL": ("COM", "OIL", ("LO", "UP")),
          "RSDBIO": ("RSD", "BIO", ("LO", "UP")),                 # capped on the production; the floor on the use (MS_UC)
          "COMBIO": ("COM", "BIO", ("LO", "UP")),
          # (the sixty-fifth cycle) the buildings' gas, district heat, coal and solar thermal heat and transport's gas
          # on their paths: on the sixty-fourth fast case the households' gas was within 5 % in 9 of 19 cells, their heat
          # in 14 of 20, their coal in 0 of 4 (the households' coal dumped: RSDCOA 126-185 PJ produced and not used),
          # their solar thermal in 0 of 7 (0.60 x Eurostat: the stock's output falls while Eurostat's rose a fifth); the
          # services' gas 4 of 20, their heat 8 of 20. Their commodities may be in surplus, or take another's: all on
          # what is consumed (MS_CONS)
          "RSDGAS": ("RSD", "GAS", ("LO", "UP")), "COMGAS": ("COM", "GAS", ("LO", "UP")),
          "RSDHET": ("RSD", "HEAT", ("LO", "UP")), "COMHET": ("COM", "HEAT", ("LO", "UP")),
          "RSDCOA": ("RSD", "SOLID", ("LO", "UP")), "COMCOA": ("COM", "SOLID", ("LO", "UP")),   # capped only (NO_LO)
          "RSDSOL": ("RSD", "SOL", ("LO", "UP")), "COMSOL": ("COM", "SOL", ("LO", "UP")),
          "TRAGAS": ("TRA", "GAS", ("LO", "UP"))}                                          # capped only (NO_LO)
# the aggregates that may be in surplus: their floor within MS_BAND of the path on what the sector's processes take
# (UC_FLO 1 on the commodity into every process of the sector), in the bands sheet with the others
MS_UC = {"RSDBIO": ("RSD", "BIO", "R_ES-*"), "COMBIO": ("COM", "BIO", "C_ES-*")}
# (the sixty-second cycle) an aggregate whose members may be in surplus meets a floor on its production by making the
# cheapest member and discarding it: industry's oil stood at its floor with 191 PJ of heavy fuel oil produced in Germany
# and 25 burnt in 2023 (the UC on an aggregate counts the members' surplus as production), and the gate's industry oil
# stayed at 0.45 x Eurostat. Their bands are on what is consumed, UC_COMCON 1 on each member (a row per commodity, the
# right-hand side on the first), as the template's CapIntermitt writes it
MS_CONS = {"INDFINOIL": ("INDHFO", "INDLFO", "INDLPG", "INDNAP", "INDRFG"), "INDFINSOLID": ("INDCOA", "INDCOB", "INDCOK", "INDCOL"),
           "INDGAS": ("INDGAS",), "RSDGAS": ("RSDGAS",), "COMGAS": ("COMGAS",), "RSDHET": ("RSDHET",), "COMHET": ("COMHET",),
           "RSDCOA": ("RSDCOA",), "COMCOA": ("COMCOA",), "RSDSOL": ("RSDSOL",), "COMSOL": ("COMSOL",), "TRAGAS": ("TRAGAS",)}
# (the sixty-seventh cycle, section 138 item 17) transport's biofuel as an energy band on the model's path. The share
# bands (Biofuel_Calibration) held the biofuel at 0.98 x Eurostat's share of the model's own blend output: a share of
# what the model blends cannot hold the bioenergy where the blend output differs from Eurostat's denominator (the
# bunkers' gas oil in it: the Netherlands' transport oil at 1.02 x Eurostat in 2023, its bioenergy at 0.56 x), and on
# the sixty-sixth every blend sat at its floor, the bioenergy 0.84-0.94 x Eurostat in 17 countries (-24 TWh), 5 of 22
# cells within 5 % in 2023 and 2025 although 2019 is right in 17 of 23. Banded from 2023: the blenders' total biofuel,
# the certificates of the blending processes (GREENCERT-FIN, PJ; the gate counts the bio share of what each sector
# burns of the blends), within MS_BAND of its 2019 value times Eurostat's change; the statistic is the gate's own
# (datapipe.validate: transport's bioenergy, the bunkers included). No band where the statistic is below the gate's 1
# TWh in a banded year (Croatia's and Greece's 2023-2025 bioenergy is a reporting gap). The fast case
# JRC_BAU_v5_fast_trabio tried it as overrides on the sixty-sixth's fast case (22 regions)
MS_FLO = {"TRABIO": ("BLD*", "GREENCERT-FIN")}        # (the processes blending, a prefix; the commodity of the band)
BIO_MIN = 3.6                                          # PJ, the gate's threshold
BIO_BAND = (1.0, 1.03)                                 # the floor on the path itself: at 0.97 the sixty-seventh fast case put
                                                       # France and Germany at 0.94 x Eurostat (their 2019 ratio x the floor), as
                                                       # the 2019 share band sat at its cheap end (BIO_MARGIN_BY_YEAR)
UC_SHEET, UC_TITLE = "Corridor_Use.csv", "Corridor Use"      # (superseded by Corridor_Bands; unlisted from the workbook)
# (transport's oil, section 137: the road vehicles of 2020-2025 more efficient than the fleet history kept, road 0.83-0.94
# x Eurostat in 2023)
# (industry's oil: 0.62 x Eurostat in 2023 and 0.57 in 2025 on the fifty-ninth fast case, 0.2-0.6 x its own path in
# every country; the households' and the services' oil: with the 2022-2023 prices LPG and heating oil were cheaper than
# natural gas, and the devices built then took them (Germany's households burned 33 PJ of LPG in 2019 and 208 in 2023,
# in the new "gas" boilers; Italy's new oil boilers 71 PJ): the gate's household oil 1.10 x Eurostat in 2023 (Austria
# 1.52, Finland 2.27, Italy 1.56), the services' 1.11 x)
# (the solids' floor is 0, as in the base year (NO_LO): the corridor's own LO, interpolated between 2019 and 2030, rose
# above the new cap where the solids fell: Estonia's 0.32 PJ against 0.21 in 2023, Hungary's 5.0 against 1.9 in 2025;
# the fifty-seventh NetZero's run folder stopped on them, section 133)
MS_BAND = (0.97, 1.03)                # (0.98 until the sixty-fifth cycle: symmetric inside the gate's tolerance)


def milestone_bounds(base: pd.Series, stats: dict, start: int = 2019) -> dict:
    """(region, commodity, lim, milestone) -> PJ: each aggregate of MS_AGG within MS_BAND of the model's path in the
    milestones after `start`: `base` its 2019 value ((region, commodity) -> PJ) times Eurostat's change since 2019
    (`stats`: milestone -> final_energy of its statistics' year, 2019 included)"""
    out = {}
    for (g, com), b in base.items():
        if com not in MS_AGG:
            continue
        sector, group, lims = MS_AGG[com]
        s0 = stats[start].get((g, sector, group))
        for m, s in stats.items():
            e = s.get((g, sector, group))
            if m <= start or e is None or s0 is None or s0 <= 0 or e <= 0:
                continue
            path = float(b) * float(e) / float(s0)
            for lim in lims:
                if lim == "UP":
                    out[(g, com, "UP", m)] = MS_BAND[1] * path
                elif com in CAP_ONLY:               # capped in the calibration years: no floor
                    out[(g, com, "LO", m)] = 0.0
                elif com in MS_UC:                  # produced it may be in surplus: the floor on what is consumed
                    out[(g, com, "LO", m)] = 0.0
                    out[(g, com, "USE", m)] = MS_BAND[0] * path
                else:
                    out[(g, com, "LO", m)] = MS_BAND[0] * path
    return out


def flow_bounds(com: str, base: pd.Series, stats: dict, start: int = 2019, band: tuple = BIO_BAND,
                minimum: float = BIO_MIN) -> dict:
    """(region, commodity, lim, milestone) -> PJ: the aggregate of MS_FLO within `band` of the model's path in the
    milestones after `start` (`base`: region -> its value in the base year; `stats`: milestone -> the statistic by
    region), in the regions whose statistic is at least `minimum` in every one of them"""
    out = {}
    for g, b in base.items():
        s0 = stats[start].get(g)
        values = {m: s.get(g) for m, s in stats.items() if m > start}
        if s0 is None or s0 <= 0 or any(e is None or e < minimum for e in values.values()):
            continue
        for m, e in values.items():
            path = float(b) * float(e) / float(s0)
            out[(g, com, "LO", m)] = band[0] * path
            out[(g, com, "UP", m)] = band[1] * path
    return out


def transport_bio(year: int, path: Path = EUROSTAT) -> pd.Series:
    """country -> PJ: Eurostat's bioenergy in transport as the gate counts it (datapipe.validate: the balances of the
    sector, the international aviation and maritime bunkers included, under the carriers' SIEC codes)"""
    from datapipe.validate import CARRIERS, SECTORS, WITHOUT
    d = pd.read_parquet(path, columns=["nrg_bal", "siec", "geo", "time", "value"])
    bal = [b for b in SECTORS["Transport"] if b not in WITHOUT.get("Transport", ())]
    d = d[(d["time"].astype(int) == year) & d["nrg_bal"].isin(bal) & d["siec"].isin(CARRIERS["Bioenergy"])]
    return d.groupby("geo")["value"].sum() / 1000


def model_base_flows(case: str, year: int, processes: str, commodity: str, data: Path = ROOT / "data") -> pd.Series:
    """region -> PJ: what the processes whose name starts with `processes` (without its trailing '*') output of
    `commodity` in a solved case's `year` (VAR_FOut): the blenders' certificates, the base of MS_FLO's path"""
    r = pd.read_parquet(data / case / "results.parquet", columns=["attribute", "commodity", "process", "period", "region", "value"])
    for c in ("commodity", "process", "period", "region"):
        r[c] = r[c].astype(str)
    r["region"], r["commodity"], r["process"] = r["region"].str.upper(), r["commodity"].str.upper(), r["process"].str.upper()
    prefix = processes.upper().removesuffix("*")
    r = r[(r["attribute"] == "VAR_FOut") & (r["period"] == str(year)) & (r["commodity"] == commodity.upper()) & r["process"].str.startswith(prefix)]
    return r.groupby("region")["value"].sum()


# capped only in the calibration years: the solids (their floor took Norway's ferro-alloy reductants, section 121); and,
# since the sixty-fifth fast case, the households' and the services' coal and transport's gas: the households' coal floor
# took 103 units of slack in 7 regions (the coal stoves retire faster than Eurostat's coal use falls) and transport's
# 15 in Estonia and Sweden (CNG: Eurostat's rose, the model's fleet shrinks): floors that cost more than they calibrate
CAP_ONLY: set = {"INDFINSOLID", "RSDCOA", "COMCOA", "TRAGAS"}


def milestone_sheet(bounds: dict) -> list[list[str]]:
    """the insert table that stays hard: the corridor's own production floors set to 0 in the calibration years for
    every banded aggregate (the bands, user constraints, carry the floors), overriding its interpolation there"""
    regions = sorted({g for g, _, _, _ in bounds})
    rows = [["", "~TFM_INS"], ["", "TimeSlice", "LimType", "Attribute", "Year", "Cset_CN", *regions]]
    for com in sorted(MS_AGG):
        for m in sorted({m for _, c, l, m in bounds if c == com and l == "LO"}):
            rows.append(["", "ANNUAL", "LO", "COM_BNDPRD", str(m), com,
                         *["0.0" if (g, com, "LO", m) in bounds or com in CAP_ONLY else "" for g in regions]])
    return rows


# (the sixtieth regeneration was infeasible, and the sixty-first showed why: not the stocks, the corridor's own floors.
# Interpolated by TIMES between the 2019 and 2030 columns of Calibration_2015-2050, they still bound in 2023 and 2025:
# the services' oil in Germany at 108.86 PJ in 2023 and 101.35 in 2025, exactly the interpolated floor, against Eurostat's
# fall by half (the cap 69 and 66); the households' likewise. The run folder's check does not see it (no bound is declared
# at those years). Three fast cases confirmed it: without the electricity bands, without the gas caps, the oil's excess
# was identical to the digit. The bands are user constraints now, UC_COMPRD on the aggregate's production (UC_FLO on what
# the sector takes for MS_UC), in Corridor_Bands.csv, and the corridor's own floors are 0 in the calibration years for
# every banded aggregate (milestone_sheet): an unreachable band is priced slack in the diagnose (IMPDUCZ, 2222 MEUR a
# unit), visible and attributable, not a model that does not solve)
BAND_SHEET, BAND_TITLE = "Corridor_Bands.csv", "Corridor Bands"


def band_sheet(bounds: dict, regions: list[str]) -> list[list[str]]:
    """the bands as UC tables (the road electricity sheet's layout): per aggregate a LO and an UP table, a row per
    milestone, coefficient 1, the bounds in the region columns, the interpolation option on the first row"""
    rows = [["", "~UC_Sets: R_E: AllRegions"], []]
    for com in (*MS_AGG, *MS_FLO):
        lims = MS_AGG[com][2] if com in MS_AGG else ("LO", "UP")
        use = com in MS_UC
        procs, attr = (MS_UC[com][2], "UC_FLO") if use else ("IRE", "UC_COMPRD")      # what is consumed / what is produced
        terms = MS_CONS[com] if com in MS_CONS else (com,)                           # the commodities of the band's rows
        if com in MS_CONS:
            procs, attr = "IRE", "UC_COMCON"
        if com in MS_FLO:                               # the blenders' certificates: a flow of the blending processes
            procs, attr, terms = MS_FLO[com][0], "UC_FLO", (MS_FLO[com][1],)
        # the regions of the table: those of the sheet, but for a flow band only the regions banded: the coefficient 1
        # of a term applies to every region of the header, and a region without a bound would read "at most 0"
        regs = [g for g in regions if com not in MS_FLO or any(k[:2] == (g, com) for k in bounds)]
        for lim, side, suffix in (("LO", "USE" if use else "LO", ""), ("UP", "UP", "UP")):
            if lim not in lims or (lim == "LO" and com in CAP_ONLY):      # no floor for the capped only: nothing to band
                continue
            rows += [["", "", "", "", "", f"~UC_T: UC_RHSRT~{lim}"],
                     ["UC_N", "Pset_PN", "Cset_CN", "Year", attr, f"UC_RHSRT~{lim}~0", *regs]]
            for i, m in enumerate(sorted({m for _, c, l, m in bounds if c == com and l == side})):
                for k, term in enumerate(terms):
                    rows.append([f"UC_CAL_{com}{suffix}", procs, term, str(m), "1", "1" if i == 0 else "",
                                 *([""] * len(regs) if k else
                                   [repr(round(float(bounds[(g, com, side, m)]), 6)) if (g, com, side, m) in bounds else ""
                                    for g in regs])])
            rows.append([])
    return rows


def write_milestones(case: str = "JRC_BAU_v5", year: int = 2019) -> list[Path]:
    """Corridor_Milestones (the floors at 0) and Corridor_Bands (the bands as UCs) from a solved case's 2019 and
    Eurostat (the calibration years: CALIBRATION)"""
    base = model_base_year(case, year)
    stats = {m: final_energy(s) for m, s in CALIBRATION.items()}
    bounds = milestone_bounds(base, stats, year)
    for com, (procs, cert) in MS_FLO.items():            # the blenders' biofuel on its path (section 138 item 17)
        bounds.update(flow_bounds(com, model_base_flows(case, year, procs, cert),
                                  {m: transport_bio(s) for m, s in CALIBRATION.items()}, year, band=BIO_BAND))
    regions = sorted({g for g, _, _, _ in bounds})
    with open(TARGET / MS_SHEET, "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh, lineterminator="\n").writerows(milestone_sheet(bounds))
    with open(TARGET / BAND_SHEET, "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh, lineterminator="\n").writerows(band_sheet(bounds, regions))
    book = json.loads((TARGET / "_workbook.json").read_text())
    book["sheets"] = [sh for sh in book["sheets"] if sh["csv"] != UC_SHEET]              # Corridor_Use is gone
    for name, title in ((MS_SHEET, MS_TITLE), (BAND_SHEET, BAND_TITLE)):
        if not any(s["csv"] == name for s in book["sheets"]):
            book["sheets"].append({"title": title, "csv": name})
    (TARGET / "_workbook.json").write_text(json.dumps(book, indent=1) + "\n")
    (TARGET / UC_SHEET).unlink(missing_ok=True)
    return [TARGET / MS_SHEET, TARGET / BAND_SHEET]


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--year", type=int, default=2019)
    p.add_argument("--write", action="store_true")
    p.add_argument("--biofuel", action="store_true", help="write Biofuel_Calibration alone (no solved case needed)")
    p.add_argument("--annual", action="store_true", help="the calibration years' sheets alone (no solved case needed)")
    p.add_argument("--milestones", metavar="CASE", help="Corridor_Milestones from a solved case's base year (data/CASE)")
    p.add_argument("--drop-lo", action="store_true", help="the written corridor without the base-year LO of NO_LO")
    a = p.parse_args(argv)
    if a.drop_lo:
        out, n = drop_lo(list(csv.reader(open(TARGET / SHEET, newline="", encoding="utf-8"))))
        with open(TARGET / SHEET, "w", newline="", encoding="utf-8") as fh:
            csv.writer(fh).writerows(out)
        print(f"{SHEET}: {n} base-year LO of {sorted(NO_LO)} dropped")
        return
    if a.biofuel:
        print(f"-> {write_biofuel()}")
        return
    if a.annual:
        print(f"-> {annual(a.year)}")
        return
    if a.milestones:
        print("-> " + ", ".join(str(p) for p in write_milestones(a.milestones, a.year)))
        return
    if a.write:
        print(f"-> {write_v5(a.year)}")
        return
    t = pd.DataFrame({"template_2015": template_2015(_read()), "eurostat_2015": final_energy(2015),
                      f"eurostat_{a.year}": final_energy(a.year)}).dropna(subset=["template_2015"])
    print(t.groupby(level=["sector", "group"]).sum().round(0).to_string())


if __name__ == "__main__":
    sys.exit(main())
