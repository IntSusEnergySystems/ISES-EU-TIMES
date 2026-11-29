"""VT_EUReg_AGR (docs/data/phase1.md section 5): agriculture's demand and end-use structure, from JRC-IDEES, in the
logic of the template's "AGR" sheet:

- table 1 (`~FI_T: FLO_SHAR~LO` #0): the demand AGR_Agr_For_Fis (agriculture's final energy, PJ) and each end use's
  output share, its final energy / the end uses' total × 0.999 (a lower bound);
- table 2 (#1): the fuel split of the two multi-fuel end uses, low enthalpy heat and specific heat uses: a fuel's
  energy / the end use's total × 0.999 (0 where the end use has no share).

The template typed the end-use shares with two decimals (JRC-IDEES 2015); JRC-IDEES 2023 (`AGR_fec`, ktoe, 2000-2023:
datapipe.jrc_idees) gives them for the base year. The UK, Switzerland, Norway, Iceland and the Balkans (not in
JRC-IDEES) keep the template's values.

    .venv/bin/python -m datapipe.build.agr [--year 2019] [--write]
"""
import argparse
import csv
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
TEMPLATE = ROOT / "model" / "veda" / "VT_EUReg_AGR_V2p0"
KTOE_PJ = 0.041868
# JRC-IDEES 2023 codes (their end-use part) -> the template's end-use outputs, in its order
END_USES = {"FARM_DRIVES": "AGR_Far_Mac_Dri", "LIGHT": "AGR_Lig", "LOW_ENTH": "AGR_Low_Ent_Het",
            "MOTOR": "AGR_Mot_Dri", "FARM_PUMP": "AGR_Pum_Dev_Dis", "FARM_PUMP_ELEC": "AGR_Pum_Dev_Ele",
            "GENERIC": "AGR_Spe_Ele_Use", "HEAT_USE": "AGR_Spe_Het_Use", "FANS": "AGR_Ven"}
# the fuels of the two multi-fuel end uses (JRC-IDEES 2023 merges solar and geothermal: solar for low enthalpy heat,
# geothermal for specific heat uses, as the template's rows; ambient heat is no purchased fuel, left out)
FUELS = {"LOW_ENTH": {"STEAM_DISTR": "AGRHET", "DIESEL_LIQBIO": "AGRDST", "ELEC": "AGRELC", "NG_BIOGAS": "AGRGAS",
                      "SOLAR_GEO": "AGRSOL"},
         "HEAT_USE": {"BIOMASS_WASTE": "AGRBIO", "DIESEL_LIQBIO": "AGRDST", "RFO": "AGROIL", "NG_BIOGAS": "AGRGAS",
                      "SOLAR_GEO": "AGRGEO", "LPG": "AGRLPG", "SOLIDS": "AGRCOA"}}
GROUP_OUTPUT = {"LOW_ENTH": "AGR_Low_Ent_Het", "HEAT_USE": "AGR_Spe_Het_Use"}
MANUAL = {("LOW_ENTH", "MT"): "AGRDST", ("HEAT_USE", "DE"): "AGRDST"}


def from_jrc_idees(year: int, path: Path = ROOT / "data" / "sources" / "jrc_idees" / "tertiary.parquet"):
    """(demand PJ by country, end-use energy: output × country, fuel energy: {group: commodity × country}) of a year"""
    d = pd.read_parquet(path)
    d = d[(d["sheet"] == "AGR_fec") & (d["year"] == year) & d["code"].str.startswith("FEC.")]
    parts = d["code"].str.split(".")
    d = d.assign(use=parts.str[6], fuel=parts.str[-1])
    d = d[d["country"].str.len() == 2]                      # the countries (not the EU aggregate)
    uses = d.assign(out=d["use"].map(END_USES)).dropna(subset=["out"])
    uses = uses.pivot_table(index="out", columns="country", values="value", aggfunc="sum")
    fuels = {}
    for g, m in FUELS.items():
        x = d[(d["use"] == g) & d["fuel"].isin(m)]
        fuels[g] = x.assign(com=x["fuel"].map(m)).pivot_table(index="com", columns="country", values="value", aggfunc="sum")
    return uses.sum() * KTOE_PJ, uses, fuels


def end_use_shares(uses: pd.DataFrame) -> pd.DataFrame:
    """each end use / the end uses' total × 0.999"""
    return uses / uses.sum() * 0.999


def fuel_shares(fuels: dict, shares: pd.DataFrame) -> dict:
    """a fuel / its end use's total × 0.999, 0 where the end use has no share"""
    out = {}
    for g, x in fuels.items():
        s = x / x.sum() * 0.999
        has = (shares.loc[GROUP_OUTPUT[g]].reindex(s.columns) > 0).fillna(False)
        s = s.copy()
        s.loc[:, ~has] = 0                                    # by country (column)
        # the template's hand-typed fixes where the data have no fuel: diesel (Malta's low enthalpy heat, Germany's
        # specific heat uses), kept only while the data still have none
        for (group, country), com in MANUAL.items():
            if group == g and country in s.columns and not x[country].sum() > 0:
                s[country] = 0.0
                s.at[com, country] = 1.0
        out[g] = s
    return out


def template_inputs():
    """the template's own inputs: its typed end-use shares (AGR sheet), demand and fuel energy (IDEES sheet, PJ)"""
    rows = list(csv.reader(open(TEMPLATE / "AGR.csv", newline="")))
    regions = [c for c in rows[1][4:] if c]
    order = list(END_USES.values())
    typed = {order[k]: [float(v) if v else 0.0 for v in rows[4 + k][4:4 + len(regions)]] for k in range(len(order))}
    shares = pd.DataFrame(typed, index=regions).T
    idees = list(csv.reader(open(TEMPLATE / "IDEES.csv", newline="")))
    ireg = [c for c in idees[0][4:] if c]
    val = lambda r: pd.Series([float(v) if v else 0.0 for v in idees[r][4:4 + len(ireg)]], index=ireg)
    demand = val(2)
    low = pd.DataFrame({c: val(r) for r, c in zip(range(6, 12), ["AGRHET", "AGRDST", "AGRELC", "AGRGAS", "AGRGEO", "AGRSOL"])}).T
    heat = pd.DataFrame({c: val(r) for r, c in zip(range(17, 24), ["AGRBIO", "AGRDST", "AGROIL", "AGRGAS", "AGRGEO", "AGRLPG", "AGRCOA"])}).T
    return demand, shares, {"LOW_ENTH": low, "HEAT_USE": heat}


def _fill_tables(demand: pd.Series, shares: pd.DataFrame, fs: dict):
    """the template's two tables with the values in place, for the countries of `demand` (the others kept)"""
    from datapipe.build import vedatable
    t1 = vedatable.read(TEMPLATE / "AGR.csv", "~FI_T: FLO_SHAR~LO", 0)
    t2 = vedatable.read(TEMPLATE / "AGR.csv", "~FI_T: FLO_SHAR~LO", 1)
    regions = [c for c in demand.index if c in t1.columns]
    for i, r in t1.iterrows():
        for c in regions:
            if r["Attribute"] == "Demand":
                t1.at[i, c] = demand[c]
            elif r["Comm-IN"] in shares.index:
                t1.at[i, c] = shares.at[r["Comm-IN"], c]
    group = None
    for i, r in t2.iterrows():
        if r["Comm-OUT"] in GROUP_OUTPUT.values():
            group = {v: k for k, v in GROUP_OUTPUT.items()}[r["Comm-OUT"]]
            continue
        if r["TechName"]:
            group = None
            continue
        if group and r["Comm-IN"] in fs[group].index:
            for c in regions:
                if c in fs[group].columns:
                    t2.at[i, c] = fs[group].at[r["Comm-IN"], c]
    return t1, t2


def write_v5(year: int = 2019) -> Path:
    from datapipe.build import vedatable
    demand, uses, fuels = from_jrc_idees(year)
    shares = end_use_shares(uses)
    t1, t2 = _fill_tables(demand, shares, fuel_shares(fuels, shares))
    tag = "~FI_T: FLO_SHAR~LO"
    return vedatable.write(TEMPLATE.name, [("AGR.csv", tag, 0), ("AGR.csv", tag, 1)], [(tag, t1), (tag, t2)])


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--year", type=int, default=2019)
    p.add_argument("--write", action="store_true", help="write the tables into model/v5 (the updated model)")
    a = p.parse_args(argv)
    if a.write:
        print(f"-> {write_v5(a.year)}")
        return
    demand, uses, fuels = from_jrc_idees(a.year)
    s = end_use_shares(uses)
    print("demand PJ"); print(demand.round(2).to_string())
    print(s.round(3).iloc[:, :8].to_string())


if __name__ == "__main__":
    sys.exit(main())
