"""The existing power and CHP fleet of the updated model (B3, docs/data/phase1.md section 11): Scen_Power_from_JRC-
IDEES-2015's past investments (NCAP_PASTI, GW, of the EEPP_* electricity-only and ECHP_* CHP processes) from JRC-IDEES
2023's PowerGen (net capacity and new net capacity, MW, by technology), EU-27; the other countries keep theirs.

As the template: the capacity of 2000 split equally over the vintages 1970, 1980, 1990, 2000 (wind and solar: all at
2000, section 100), and the new capacity of 2001-10 at 2010, of 2011-15 at 2015; the last vintage is 2019 (new capacity 2016-19), the base year, instead of 2018.
Technologies map as in the template's MatchingDictionary (biogas plants, which JRC-IDEES 2023 separates, with the
natural-gas plants of their turbine type; dedicated waste plants with biomass; internal combustion engines are
autoproducers, elsewhere in the model). The template's CAP_BND block beside the PASTI table has no tag of its own and
never reached the model: not written.

Other_charact, the existing fleet's calibration (AFA FX, EFF FX, CHPR FX by input fuel, ECHP*/EEPP*), is given for
2010: in the published model it overrode SubRES's year-less defaults at the base year and was extrapolated; in v5 a
2010 value is before the horizon and the defaults won from 2019 (CHPR 1.2 for every CHP plant). Its year is moved to
2019 (the values kept: JRC-IDEES 2023 does not reproduce them with plain definitions, so their 2019 recalibration is
a step of its own; docs/data/phase1.md section 21).

    .venv/bin/python -m datapipe.build.powerplants [--write]
"""
import argparse
import csv
import shutil
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "model" / "veda" / "SuppXLS" / "Scen_Power_from_JRC-IDEES-2015"
TARGET = ROOT / "model" / "v5" / "SuppXLS" / "Scen_Power_from_JRC-IDEES-2015"
POWERGEN = ROOT / "data" / "sources" / "jrc_idees" / "powergen.parquet"
FILES = {"ElecOnly": "ELE_VEDA.csv", "CHP": "CHP_VEDA.csv"}
CHARACT = "Other_charact.csv"
LOWAF = ROOT / "model" / "veda" / "SubRES_TMPL" / "SubRES_12_TECHS_PowerLowAF" / "ELC.csv"
PHS = ROOT / "model" / "veda" / "SuppXLS" / "Scen_UC_STORAGE" / "Sheet1.csv"
HYDRO = ROOT / "model" / "veda" / "SuppXLS" / "Scen_UC_ElcPot" / "Hydro.csv"
GEOTH = HYDRO.parent / "Geoth.csv"
HYDRO_STOCK = ROOT / "model" / "veda" / "BY_Trans" / "HYDRO_CAP_ACTBND.csv"
HYDRO_TYPES = {"EUHYDDAM00": "Lake", "EUHYDRUN00": "RoR"}      # the existing dams and run-of-river, JRC-IDEES's types
# Iceland (no JRC-IDEES): its dams on Eurostat's 2019 hydro generation at their annual availability in the model
# (seasonal NCAP_AF 0.98 and 0.66 over the timeslices; the nineteenth solve ran them at it in 2019, short of power)
ICELAND_DAM_AF = 0.7776
PJ_PER_GW_YEAR = 31.536
EUROSTAT = ROOT / "data" / "sources" / "eurostat" / "nrg_bal_c.parquet"
PHS_HOURS = 6                      # UC_PHS-STG_DischLimit: cap(P_ESTHYDPS101) - 1/6 cap(ESTHYDPS101) = 0
VINTAGES = {2010: range(2001, 2011), 2015: range(2011, 2016), 2019: range(2016, 2020)}
THERMAL = {   # (fuel, technology) -> process suffix (EEPP_ for electricity only, ECHP_ for CHP)
    ("Coal", "IGCC"): "coal_CCGT", ("Coal", "SCST"): "coal_thermal", ("Coal", "FBC"): "coal_thermal",
    ("Coal", "ST"): "coal_thermal",
    ("Lignite", "SCST"): "lignite_thermal", ("Lignite", "FBC"): "lignite_thermal", ("Lignite", "ST"): "lignite_thermal",
    ("Gas", "GTCC"): "naturalgas_CCGT", ("Gas", "GT"): "naturalgas_OCGT", ("Gas", "ST"): "naturalgas_thermal",
    ("Biogas", "GT"): "naturalgas_OCGT", ("Biogas", "ST"): "naturalgas_thermal",
    ("DerivedGas", None): "naturalgas_thermal", ("RefineryGas", None): "naturalgas_thermal",
    ("Diesel", "GTCC"): "LFO_thermal", ("Diesel", "GT"): "LFO_thermal", ("Diesel", "ST"): "LFO_thermal",
    ("FuelOil", "SCST"): "HFO_thermal", ("FuelOil", "IGCC"): "HFO_thermal", ("FuelOil", "ST"): "HFO_thermal",
    ("BiomassWaste", "IGCC"): "biomass_CCGT", ("BiomassWaste", "FBC"): "biomass_thermal",
    ("BiomassWaste", "ST"): "biomass_thermal", ("Waste", None): "biomass_thermal",
}
# wind and solar built before 2000 date from the 1990s: their capacity of 2000 is the 2000 vintage, not spread over
# 1970-2000 as the thermal plants' (with a 30-year life the 1970-1990 shares were dead in 2019 or retired in 2020:
# Germany's onshore wind 54.2 GW in JRC-IDEES, 51.1 in the model's 2019, 49.6 from 2020; docs/data/phase1.md
# section 100)
YOUNG = ("windON", "windOFF", "PV", "CSP")
RENEWABLE = {"Wind.Onshore": "windON", "Wind.Offshore": "windOFF", "SolarPV": "PV", "SolarThermal": "CSP",
             "Geothermal": "geothermal", "Ocean": "OCE"}


def _process(code: str, kind: str) -> str | None:
    """the template process of a JRC-IDEES 2023 capacity code (technology level, not size classes)"""
    p = code.split(".")
    if "Size" in code or len(p) < 5:
        return None
    rest = p[4:]                                              # after <kind>.MW.<country>.PG
    prefix = "EEPP_" if kind == "ElecOnly" else "ECHP_"
    if rest[0] == "ConvThermal" and len(rest) >= 3 and rest[1] == kind:
        fuel, tech = rest[2], (rest[3] if len(rest) > 3 else None)
        if (fuel, tech) in THERMAL:
            return prefix + THERMAL[(fuel, tech)]
        if tech is None and (fuel, None) in THERMAL:
            return prefix + THERMAL[(fuel, None)]
        return None
    if kind == "ElecOnly":
        key = ".".join(rest)
        if key in RENEWABLE:
            return prefix + RENEWABLE[key]
    return None


def capacities(path: Path = POWERGEN) -> pd.DataFrame:
    """(country, kind, process, year) -> net capacity and new net capacity, GW"""
    d = pd.read_parquet(path, columns=["country", "sheet", "code", "year", "value"])
    d = d[(d["country"].str.len() == 2) & (d["year"] <= 2023)
          & d["sheet"].isin([f"{m}_{k}" for m in ("CapNet", "CapNewNet") for k in FILES])]
    d = d.drop_duplicates(["sheet", "code", "year"])
    d["kind"] = d["sheet"].str.split("_").str[1]
    d["measure"] = d["sheet"].str.split("_").str[0]
    # derived and refinery gas, and dedicated waste, have no technology level: their own code is the leaf
    d["process"] = [_process(c, k) for c, k in zip(d["code"], d["kind"])]
    leaf_only = d["code"].str.contains(r"\.(DerivedGas|RefineryGas|Waste)$", regex=True)
    tech_level = ~d["code"].str.contains(r"\.(DerivedGas|RefineryGas|Waste)\.", regex=True)
    d = d[d["process"].notna() & (tech_level | leaf_only)]
    out = d.groupby(["country", "kind", "process", "measure", "year"])["value"].sum() / 1000
    return out.unstack("measure").fillna(0.0)


def pasti(caps: pd.DataFrame) -> pd.DataFrame:
    """(country, kind, process) x vintage -> NCAP_PASTI, GW"""
    rows = {}
    for (c, kind, proc), g in caps.groupby(level=["country", "kind", "process"]):
        g = g.droplevel(["country", "kind", "process"])
        r = {}
        stock = g["CapNet"].get(2000, 0.0)
        young = any(str(proc).endswith(s) for s in YOUNG)
        for v in (1970, 1980, 1990, 2000):
            r[v] = (stock if v == 2000 else 0.0) if young else stock / 4
        for v, years in VINTAGES.items():
            r[v] = float(g["CapNewNet"].reindex(list(years)).fillna(0.0).sum())
        rows[(c, kind, proc)] = r
    return pd.DataFrame.from_dict(rows, orient="index")


def rewrite(rows: list[list[str]], kind: str, values: pd.DataFrame) -> tuple[list[list[str]], int]:
    """the PASTI table of ELE_VEDA / CHP_VEDA with the EU-27 rows written and the 2018 vintage made 2019"""
    out = [list(r) for r in rows]
    h = next(i for i, r in enumerate(out) if "PSET_PN" in r and "Attribute" in r)
    head = out[h]
    first = head.index("Region")
    width = next(j for j in range(first, len(head)) if head[j] == "") if "" in head[first:] else len(head)
    cols = {head[j]: j for j in range(first, width)}
    head[cols["2018"]] = "2019"
    cols["2019"] = cols.pop("2018")
    n = 0
    for r in out[h + 1:]:
        if len(r) <= cols["PSET_PN"] or r[cols["Attribute"]] != "PASTI":
            continue
        key = (r[cols["Region"]], kind, r[cols["PSET_PN"]])
        if key not in values.index:
            continue
        for v in (1970, 1980, 1990, 2000, 2010, 2015, 2019):
            x = float(values.at[key, v])
            r[cols[str(v)]] = repr(x) if x > 0 else ""
        n += 1
    return out, n


def write_v5() -> Path:
    values = pasti(capacities())
    TARGET.mkdir(parents=True, exist_ok=True)
    for kind, f in FILES.items():
        rows = list(csv.reader(open(SOURCE / f, newline="", encoding="utf-8")))
        out, n = rewrite(rows, kind, values)
        with open(TARGET / f, "w", newline="", encoding="utf-8") as fh:
            csv.writer(fh).writerows(out)
        print(f"{f}: {n} rows")
    rows = list(csv.reader(open(SOURCE / CHARACT, newline="", encoding="utf-8")))
    out, n = calibration_year(rows)
    out, m = recalibrate(out, charact(2019))
    out, k = recalibrate(out, availability(2019), combine=max)
    with open(TARGET / CHARACT, "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh).writerows(out)
    print(f"{CHARACT}: {n} rows to 2019, {m} efficiencies and power-to-heat ratios and {k} availabilities from "
          "JRC-IDEES 2019")
    out, n = lowaf_life(list(csv.reader(open(LOWAF, newline="", encoding="utf-8"))))
    target = ROOT / "model" / "v5" / "SubRES_TMPL" / "SubRES_12_TECHS_PowerLowAF"
    target.mkdir(parents=True, exist_ok=True)
    with open(target / LOWAF.name, "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh).writerows(out)
    shutil.copy2(LOWAF.parent / "_workbook.json", target / "_workbook.json")
    print(f"{LOWAF.name}: {n} low-availability companions with a life of 1")
    out, n = pumped_storage(list(csv.reader(open(PHS, newline="", encoding="utf-8"))))
    target = ROOT / "model" / "v5" / "SuppXLS" / "Scen_UC_STORAGE"
    target.mkdir(parents=True, exist_ok=True)
    with open(target / PHS.name, "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh).writerows(out)
    shutil.copy2(PHS.parent / "_workbook.json", target / "_workbook.json")
    print(f"{PHS.name}: pumped storage's storage part in {n} regions")
    out, n = hydro_potential(list(csv.reader(open(HYDRO, newline="", encoding="utf-8"))),
                             list(csv.reader(open(PHS, newline="", encoding="utf-8"))))
    out, m = hydro_potential_existing(out, hydro_capacity())
    print(f"{HYDRO.name}: {m} dam and run-of-river potentials raised to the 2019 capacity")
    target = ROOT / "model" / "v5" / "SuppXLS" / "Scen_UC_ElcPot"
    target.mkdir(parents=True, exist_ok=True)
    with open(target / HYDRO.name, "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh).writerows(out)
    shutil.copy2(HYDRO.parent / "_workbook.json", target / "_workbook.json")
    print(f"{HYDRO.name}: {n} pumped-storage potentials raised to the existing capacity")
    out, n = wind_potential_existing(list(csv.reader(open(WIND, newline="", encoding="utf-8"))), values)
    out, m = wind_potential_history(out, values, eurostat_onshore())
    with open(target / WIND.name, "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh, lineterminator="\n").writerows(out)
    print(f"{WIND.name}: {n} onshore wind potentials raised to half the existing fleet, {m} high-wind ones from 2030 "
          "to what history built by 2024")
    out, n = geothermal_potential(list(csv.reader(open(GEOTH, newline="", encoding="utf-8"))), geothermal_production())
    with open(target / GEOTH.name, "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh).writerows(out)
    print(f"{GEOTH.name}: {n} geothermal resource caps raised to 2019-2023's production")
    out, n = hydro_stock(list(csv.reader(open(HYDRO_STOCK, newline="", encoding="utf-8"))), hydro_capacity())
    target = ROOT / "model" / "v5" / "BY_Trans"
    target.mkdir(parents=True, exist_ok=True)
    with open(target / HYDRO_STOCK.name, "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh).writerows(out)
    shutil.copy2(HYDRO_STOCK.parent / "_workbook.json", target / "_workbook.json")
    print(f"{HYDRO_STOCK.name}: {n} existing hydro stocks from JRC-IDEES 2019 (Iceland from Eurostat)")
    shutil.copy2(SOURCE / "_workbook.json", TARGET / "_workbook.json")
    return TARGET


def pumped_storage(rows: list[list[str]]) -> tuple[list[list[str]], int]:
    """Scen_UC_STORAGE's pumped storage of 2010 (NCAP_BND FX of the power part P_ESTHYDPS101, from JRC-IDEES) with the
    matching storage part ESTHYDPS101 (6 x, the coupling UC_PHS-STG_DischLimit): the published model built the storage
    part in 2010 to meet the coupling; in v5 both investments of 2010 become past capacity (run_folder) and the storage
    part, without a fixed investment of its own, had none (UC slack in 21 regions in 2019)"""
    out = [list(r) for r in rows]
    head = next(r for r in out if "Attribute" in r and "PSET_PN" in r)
    k = next(i for i, r in enumerate(out) if len(r) > 4 and r[head.index("Attribute")] == "NCAP_BND"
             and r[head.index("PSET_PN")] == "P_ESTHYDPS101")
    if any(len(r) > 4 and r[head.index("PSET_PN")] == "ESTHYDPS101" for r in out):
        return out, 0
    new = list(out[k])
    new[head.index("PSET_PN")] = "ESTHYDPS101"
    n = 0
    for j, c in enumerate(head):
        if len(c) == 2 and c.isupper() and j < len(new) and new[j].strip():
            new[j] = repr(float(new[j]) * PHS_HOURS)
            n += 1
    out.insert(k + 1, new)
    return out, n


def hydro_potential(rows: list[list[str]], phs: list[list[str]]) -> tuple[list[list[str]], int]:
    """Scen_UC_ElcPot's pumped-storage potential (AU_ELC_HYPCAP, UP on the power capacity, 2006-2050) at least the
    existing pumped storage (Scen_UC_STORAGE's 2010 capacity from JRC-IDEES, past capacity in v5): the two sources
    disagree (Norway's potential below its existing stations; UC slack in 5 regions in every period)"""
    head_p = next(r for r in phs if "Attribute" in r and "PSET_PN" in r)
    row_p = next(r for r in phs if len(r) > 4 and r[head_p.index("PSET_PN")] == "P_ESTHYDPS101" and r[1] == "NCAP_BND")
    existing = {c: float(row_p[j]) for j, c in enumerate(head_p) if len(c) == 2 and c.isupper() and j < len(row_p)
                and row_p[j].strip()}
    out, n, head, inside = [list(r) for r in rows], 0, None, False
    for r in out:
        if "UC_N" in r and "Year" in r:
            head = r
            continue
        if head is None or len(r) <= head.index("UC_N"):
            continue
        name = r[head.index("UC_N")].strip()
        if name:
            inside = name == "AU_ELC_HYPCAP"
        if not inside or not r[head.index("Year")].strip():
            continue
        for j, c in enumerate(head):
            if c in existing and j < len(r) and r[j].strip():
                try:
                    v = float(r[j])
                except ValueError:
                    continue
                if v < existing[c]:
                    r[j] = repr(existing[c])
                    n += 1
    return out, n


def hydro_capacity(year: int = 2019, path: Path = POWERGEN) -> dict:
    """(process, country) -> GW of existing hydro in `year`: JRC-IDEES 2023's net capacity of reservoirs (dams) and
    run-of-river, EU-27; Iceland's dams from Eurostat's hydro generation (nrg_bal_c GEP RA100) at ICELAND_DAM_AF"""
    p = pd.read_parquet(path, columns=["code", "year", "value"])
    v = dict(zip(*p[p["year"] == year][["code", "value"]].T.values))
    out = {}
    for proc, kind in HYDRO_TYPES.items():
        for code, mw in v.items():
            parts = code.split(".")
            if len(parts) == 6 and parts[0] == "CapNet" and parts[4] == "Hydro" and parts[5] == kind and parts[2] != "EU27":
                out[(proc, parts[2])] = float(mw) / 1000
    d = pd.read_parquet(EUROSTAT, columns=["nrg_bal", "siec", "geo", "time", "value"])
    e = d[(d["nrg_bal"] == "GEP") & (d["siec"] == "RA100") & (d["geo"] == "IS") & (d["time"].astype(int) == year)]["value"]
    if len(e):
        out[("EUHYDDAM00", "IS")] = float(e.sum()) / 1000 / (PJ_PER_GW_YEAR * ICELAND_DAM_AF)
    return out


def hydro_stock(rows: list[list[str]], caps: dict) -> tuple[list[list[str]], int]:
    """BY_Trans' HYDRO_CAP_ACTBND: the existing dams' and run-of-river's STOCK (every year, the template's 2010
    capacity held to 2100) at `caps`; the other regions keep theirs"""
    out, n = [list(r) for r in rows], 0
    head = next(r for r in out if "Pset_PN" in r and "Attribute" in r)
    h = [c.strip() for c in head]
    for r in out:
        if len(r) > h.index("Pset_PN") and r[h.index("Attribute")].strip() == "STOCK" and r[h.index("Pset_PN")] in HYDRO_TYPES:
            for j, c in enumerate(h):
                if (r[h.index("Pset_PN")], c) in caps and j < len(r):
                    r[j] = repr(float(caps[(r[h.index("Pset_PN")], c)]))
                    n += 1
    return out, n


def geothermal_production(years=range(2019, 2024), path: Path = EUROSTAT) -> pd.Series:
    """country -> the largest primary production of geothermal energy in `years` (Eurostat nrg_bal_c, PPRD RA200, PJ)"""
    d = pd.read_parquet(path, columns=["nrg_bal", "siec", "geo", "time", "value"])
    d = d[(d["nrg_bal"] == "PPRD") & (d["siec"] == "RA200") & d["time"].astype(int).isin(list(years))]
    return d.groupby("geo")["value"].max().dropna() / 1000


def geothermal_potential(rows: list[list[str]], production: pd.Series, margin: float = 1.1) -> tuple[list[list[str]], int]:
    """Scen_UC_ElcPot's geothermal resource (AU_ELC_GEOMIN, UP on MINRENGEO*'s activity: 1 PJ in most regions in 2006
    and 2020, GEOELEC's potentials in 2050) at least `margin` times 2019-2023's production in every year: France's
    district heat alone burns 13 PJ of it (Eurostat: 19 PJ produced), and the 1 PJ cap left 8 PJ of dummy geothermal
    in 2019-2020 in France, Austria, Hungary and Iceland"""
    out, n = [list(r) for r in rows], 0
    i = next(k for k, r in enumerate(out) if "AU_ELC_GEOMIN" in r)
    head = next(out[k] for k in range(i, -1, -1) if "UC_N" in out[k] and "Year" in out[k])
    for r in out[i:]:
        if len(r) <= head.index("Year") or not r[head.index("Year")].strip().isdigit() or \
                r[head.index("UC_N")].strip() not in ("", "AU_ELC_GEOMIN"):
            break
        for j, c in enumerate(head):
            if c in production.index and j < len(r) and r[j].strip():
                v = margin * float(production[c])
                if float(r[j]) < v:
                    r[j] = repr(v)
                    n += 1
    return out, n


POTENTIAL_OF = {"AU_ELC_HYLCAP_LC": "EUHYDDAM00", "AU_ELC_HYRCAP": "EUHYDRUN00"}   # large dams, run-of-river


def hydro_potential_existing(rows: list[list[str]], caps: dict) -> tuple[list[list[str]], int]:
    """Scen_UC_ElcPot's capacity potentials of large dams (AU_ELC_HYLCAP_LC, existing and new dams) and run-of-river
    (AU_ELC_HYRCAP) at least the existing capacity of 2019 (`caps`, hydro_capacity) in every year: with the stocks
    on JRC-IDEES 2019 (France's run-of-river 8.5 GW) the template's potentials were below them in 15 regions, UC
    slack over the horizon"""
    out, n, head, block = [list(r) for r in rows], 0, None, None
    for r in out:
        if "UC_N" in r and "Year" in r:
            head = r
            continue
        if head is None or len(r) <= head.index("UC_N"):
            continue
        name = r[head.index("UC_N")].strip()
        if name:
            block = POTENTIAL_OF.get(name)
        if block is None or not r[head.index("Year")].strip():
            continue
        for j, c in enumerate(head):
            if (block, c) in caps and j < len(r) and r[j].strip():
                try:
                    v = float(r[j])
                except ValueError:
                    continue
                if v < caps[(block, c)]:
                    r[j] = repr(float(caps[(block, c)]))
                    n += 1
    return out, n


WIND = HYDRO.parent / "Wind.csv"
WIND_LIFE = 30                      # EEPP_windON's NCAP_TLIFE
WIND_CLASSES = ("AU_ELC_WONCAP_M", "AU_ELC_WONCAP_H")   # each counts 0.5 x the existing onshore stock (EEPP_WINDON)


def onshore_alive(values: pd.DataFrame, year: int) -> dict:
    """country -> the existing onshore wind (EEPP_windON's NCAP_PASTI, GW) still alive in `year`"""
    out = {}
    for (c, _, proc), r in values.iterrows():
        if proc == "EEPP_windON":
            out[c] = out.get(c, 0.0) + sum(float(r[v]) for v in r.index if int(v) + WIND_LIFE > year)
    return out


def wind_potential_existing(rows: list[list[str]], values: pd.DataFrame,
                            margin: float = 1.01) -> tuple[list[list[str]], int]:
    """Scen_UC_ElcPot's onshore wind potentials of the medium and high classes (AU_ELC_WONCAP_M/H: new units of the
    class + 0.5 x the existing EEPP_WINDON <= potential) at least `margin` x half the existing stock alive in each
    year: their 2020 values, an older projection, were below half of the 2019 fleet (France 7.5 GW per class against
    16.5 GW of turbines), UC slack in 2020 (docs/data/phase1.md section 100)"""
    out, n, head, block = [list(r) for r in rows], 0, None, None
    for r in out:
        if "UC_N" in r and "Year" in r:
            head = r
            continue
        if head is None or len(r) <= head.index("Pset_PN"):
            continue
        name = r[head.index("UC_N")].strip()
        if name:
            block = name if name in WIND_CLASSES else None
        pset, year = r[head.index("Pset_PN")].strip(), r[head.index("Year")].strip()
        if block is None or not year.isdigit() or not pset.upper().startswith(("EUWINONM", "EUWINONH")):
            continue
        alive = onshore_alive(values, int(year))
        for j, c in enumerate(head):
            if c in alive and j < len(r) and r[j].strip():
                try:
                    v = float(r[j])
                except ValueError:
                    continue
                need = round(margin * 0.5 * alive[c], 6)
                if v < need:
                    r[j] = repr(need)
                    n += 1
    return out, n


HISTORY_CLASS, HISTORY_MARGIN = "AU_ELC_WONCAP_H", 1.15


def sheet_existing_onshore(rows: list[list[str]]) -> dict:
    """country -> the sheet's own existing onshore wind (its "2020 IDEES and ENTSOE" EEPP_windON row, GW): the
    countries outside JRC-IDEES (Norway, Switzerland, the UK, Iceland)"""
    head = None
    for r in rows:
        cells = [c.strip() for c in r]
        if "AT" in cells and "NO" in cells and "UC_N" not in cells:
            head = cells
        elif head is not None and "EEPP_windON" in cells:
            out = {}
            for j, c in enumerate(head):
                if len(c) == 2 and c.isupper() and j < len(cells) and cells[j]:
                    try:
                        out[c] = float(cells[j])
                    except ValueError:
                        pass
            return out
    return {}


def wind_potential_history(rows: list[list[str]], values: pd.DataFrame, onshore_2024: dict,
                           margin: float = HISTORY_MARGIN) -> tuple[list[list[str]], int]:
    """the high-wind onshore class's potential (AU_ELC_WONCAP_H: new units + 0.5 x the existing stock) from 2030 at
    least `margin` x (what history built beyond the existing fleet by 2024, Eurostat's onshore capacity minus the stock
    alive in 2025, + half the stock alive in the year): the calibration years hold wind to its generation (section 127)
    and their new turbines outlive 2025: Norway's 2030 potential (1.2 GW of the class) took 3.6 units of slack in the
    fifty-sixth BAU (Eurostat: 5.1 GW in 2024; docs/data/phase1.md section 131)"""
    outside = sheet_existing_onshore(rows)
    out, n, head, block = [list(r) for r in rows], 0, None, None
    for r in out:
        if "UC_N" in r and "Year" in r:
            head = r
            continue
        if head is None or len(r) <= head.index("Pset_PN"):
            continue
        name = r[head.index("UC_N")].strip()
        if name:
            block = name if name == HISTORY_CLASS else None
        pset, year = r[head.index("Pset_PN")].strip(), r[head.index("Year")].strip()
        if block is None or not year.isdigit() or int(year) < 2030 or not pset.upper().startswith("EUWINONH"):
            continue
        alive_y, alive_25 = onshore_alive(values, int(year)), onshore_alive(values, 2025)
        for j, c in enumerate(head):
            if c not in onshore_2024 or j >= len(r) or not r[j].strip():
                continue
            try:
                v = float(r[j])
            except ValueError:
                continue
            stock_y = alive_y.get(c, outside.get(c, 0.0))
            stock_25 = alive_25.get(c, outside.get(c, 0.0))
            need = round(margin * (max(onshore_2024[c] - stock_25, 0.0) + 0.5 * stock_y), 6)
            if v < need:
                r[j] = repr(need)
                n += 1
    return out, n


def eurostat_onshore(year: int = 2024) -> dict:
    """country -> Eurostat's onshore wind capacity (GW; all wind where Eurostat has no split)"""
    from datapipe.capacity import eurostat_capacity
    e = eurostat_capacity({year: year})
    on = e[e["type"] == "Wind onshore"].set_index("region")["eurostat_gw"].to_dict()
    for g, v in e[e["type"] == "Wind"].set_index("region")["eurostat_gw"].items():
        on.setdefault(g, v)
    return on


def lowaf_life(rows: list[list[str]], life: str = "1") -> tuple[list[list[str]], int]:
    """SubRES_12's low-availability companions of the existing plants (LowAF_EEPP_*: no investment cost, LIFE 200)
    with a life of one year: UC_VARU_CAP_EEPP_<fuel> fixes their capacity to the plants', and with 200 years they could
    not follow the plants' retirements (UC slack in BG, DE, HR, HU over the horizon, which the published model's free
    slack hid); with one year their capacity is chosen again every period"""
    out, n, head = [list(r) for r in rows], 0, None
    for r in out:
        if "TechName" in r and "LIFE" in r:
            head = r
            continue
        if head is None or len(r) <= head.index("LIFE"):
            continue
        if r[head.index("TechName")].strip().upper().startswith("LOWAF_EEPP_") and r[head.index("LIFE")].strip():
            r[head.index("LIFE")] = life
            n += 1
    return out, n


def calibration_year(rows: list[list[str]], old: str = "2010", new: str = "2019") -> tuple[list[list[str]], int]:
    """Other_charact with its tables' Year `old` made `new`, and the availabilities (AFA) upper bounds instead of fixed:
    fixed, 2010's capacity factors pinned every existing plant's output and with it the CHP plants' heat (about 540 PJ
    in Germany) in every period (docs/data/phase1.md section 31). Efficiencies and power-to-heat ratios stay fixed"""
    out, n, col = [list(r) for r in rows], 0, None
    for r in out:
        if "Attribute" in r and "Year" in r:
            col = r.index("Year")
            continue
        if not any(c.strip() for c in r):
            col = None
        elif col is not None and len(r) > col and r[col].strip() == old:
            r[col] = new
            if r[1].strip() == "AFA" and r[2].strip() == "FX":
                r[2] = "UP"
            n += 1
    return out, n


CHARACT_FUEL = {"ELCGAS": ("Gas", "EFNaturalGas"), "ELCCOH": ("Coal", "EFCoal"), "ELCCOL": ("Lignite", "EFLignite"),
                "ELCWOO": ("BiomassWaste", "EFWood"), "ELCHFO": ("FuelOil", "EFFuelOil"), "ELCDST": ("Diesel", "EFDiesel")}
EFF_RANGE = {"ELCGAS": (0.25, 0.62), "ELCCOH": (0.2, 0.47), "ELCCOL": (0.2, 0.45), "ELCWOO": (0.12, 0.45),
             "ELCHFO": (0.2, 0.5), "ELCDST": (0.2, 0.5)}
MIN_INPUT_KTOE = 23.9                     # 1 PJ: smaller fleets keep the template's values


def charact(year: int = 2019, path: Path = POWERGEN) -> dict:
    """(attribute, fuel, process set, country) -> JRC-IDEES 2023's value of `year` for Other_charact: EFF = net
    electricity / fuel input (the definition that matches the template's 2010 values best), CHPR = distributed heat /
    net electricity of the CHP plants; only fleets burning at least 1 PJ, efficiencies within a plausible range by
    fuel, power-to-heat ratios within 0.1-5 and CHP plants' total efficiency at most 0.92 (otherwise generation and
    fuel input are attributed inconsistently: Italy's oil plants at 117 %): the template's value stays"""
    p = pd.read_parquet(path, columns=["sheet", "code", "year", "value"])
    p = p[p["sheet"].isin(["Thermal_ElecOnly", "Thermal_CHP"]) & (p["year"] == year)]
    v = dict(zip(p["code"], p["value"]))
    countries = sorted({c.split(".")[2] for c in v if c.startswith("TrInput.")} - {"EU27"})
    out = {}
    for g in countries:
        for f, (tech, ef) in CHARACT_FUEL.items():
            for kind, sheet in (("EEPP*", "ElecOnly"), ("ECHP*", "CHP")):
                fuel = v.get(f"TrInput.ktoe.{g}.PG.ConvThermal.{sheet}.{ef}")
                net = v.get(f"GenNetElc.GWh.{g}.PG.ConvThermal.{sheet}.{tech}")
                if not fuel or fuel < MIN_INPUT_KTOE or not net or net <= 0:
                    continue
                eff = net * 3.6 / (fuel * 41.868)
                if not EFF_RANGE[f][0] <= eff <= EFF_RANGE[f][1]:
                    continue
                if kind == "ECHP*":
                    chpr = (v.get(f"GenStm_CHP.GWh.{g}.PG.ConvThermal.CHP.{tech}") or 0.0) / net
                    if not 0.1 <= chpr <= 5 or eff * (1 + chpr) > 0.92:
                        continue
                    out[("CHPR", f, kind, g)] = chpr
                out[("EFF", f, kind, g)] = eff
    return out


AFA_MARGIN, AFA_MIN, AFA_MAX, AFA_MIN_MW = 1.1, 0.02, 0.95, 20.0


def availability(year: int = 2019, path: Path = POWERGEN) -> dict:
    """("AFA", fuel, process set, country) -> the existing fleet's upper availability: `AFA_MARGIN` x its `year` capacity
    factor (JRC-IDEES 2023: net generation / net capacity / 8760 h, by fuel, electricity-only and CHP plants), within
    `AFA_MIN`-`AFA_MAX`, for fleets of at least `AFA_MIN_MW`. The template's values were 2010's capacity factors (fixed
    in the published model, upper bounds since section 31): in the fast 2019 solve 108 of the 234 fleets with one ran
    exactly at it, Cyprus's oil plants among them (2010: 0.515, 2019: 0.674; its power then short all year) and
    Romania's lignite and gas CHP (docs/data/phase1.md section 76). Only raised (`write_v5`: the larger of the two):
    lowered to 2019's, the CHP plants that also give industry its heat left 4.5 PJ of it to the dummy in the fast
    solve (Croatia, Sweden)"""
    p = pd.read_parquet(path, columns=["sheet", "code", "year", "value"])
    p = p[p["sheet"].isin(["Thermal_ElecOnly", "Thermal_CHP"]) & (p["year"] == year)]
    v = dict(zip(p["code"], p["value"]))
    countries = sorted({c.split(".")[2] for c in v if c.startswith("CapNet.")} - {"EU27"})
    out = {}
    for g in countries:
        for f, (tech, _) in CHARACT_FUEL.items():
            for kind, sheet in (("EEPP*", "ElecOnly"), ("ECHP*", "CHP")):
                cap = v.get(f"CapNet.MW.{g}.PG.ConvThermal.{sheet}.{tech}")
                net = v.get(f"GenNetElc.GWh.{g}.PG.ConvThermal.{sheet}.{tech}")
                if not cap or cap < AFA_MIN_MW or net is None or pd.isna(net):
                    continue
                cf = max(float(net), 0.0) / (float(cap) * 8.76)
                out[("AFA", f, kind, g)] = min(AFA_MAX, max(AFA_MIN, AFA_MARGIN * cf))
    return out


def recalibrate(rows: list[list[str]], values: dict, combine=None) -> tuple[list[list[str]], int]:
    """Other_charact's EFF and CHPR rows (TFM_INS by PSET_CI fuel and PSET_PN ECHP*/EEPP*) with `values` where given
    (`combine(old, new)` instead of `new` when given: the availabilities only rise, section 76)"""
    out, n, head = [list(r) for r in rows], 0, None
    for r in out:
        if "Attribute" in r and "PSET_PN" in r and "PSET_CI" in r:
            head = r
            continue
        if not any(c.strip() for c in r):
            head = None
        if head is None or len(r) <= head.index("PSET_PN"):
            continue
        attr, ci, pn = (r[head.index(k)].strip() for k in ("Attribute", "PSET_CI", "PSET_PN"))
        for j, c in enumerate(head):
            if (attr, ci, pn, c) in values and j < len(r):
                v = float(values[(attr, ci, pn, c)])
                if combine is not None:
                    if not r[j].strip():                 # no value in the sheet: its default (e.g. 0.9) stays
                        continue
                    try:
                        v = combine(float(r[j]), v)
                    except ValueError:
                        continue
                if r[j].strip() != repr(v):
                    n += 1
                r[j] = repr(v)
    return out, n


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--write", action="store_true")
    a = p.parse_args(argv)
    if a.write:
        print(f"-> {write_v5()}")
        return
    caps = capacities()
    t = caps.xs(2019, level="year")["CapNet"].groupby(level=["kind", "process"]).sum()
    print("EU-27 net capacity 2019, GW"); print(t.round(1).to_string())


if __name__ == "__main__":
    sys.exit(main())
