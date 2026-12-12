"""VT_EUReg_AGR (docs/data/phase1.md section 5): agriculture's demand and end-use structure, from JRC-IDEES, in the
logic of the template's "AGR" sheet:

- table 1 (`~FI_T: FLO_SHAR~LO` #0): the demand AGR_Agr_For_Fis (agriculture's final energy, PJ) and each end use's
  output share, its final energy / the end uses' total × 0.999 (a lower bound);
- table 2 (#1): the fuel split of the two multi-fuel end uses, low enthalpy heat and specific heat uses: a fuel's
  energy / the end use's total × 0.999 (0 where the end use has no share).

The template typed the end-use shares with two decimals (JRC-IDEES 2015); JRC-IDEES 2023 (`AGR_fec`, ktoe, 2000-2023:
datapipe.jrc_idees) gives them for the base year. The UK and Norway (not in JRC-IDEES, in Eurostat) take a proxy
country's structure reconciled with their own Eurostat totals (section 109); Switzerland, Iceland and the Balkans keep
the template's values.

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
         "HEAT_USE": {"BIOMASS_WASTE": "AGRBIO", "BIOGAS": "AGRBIO", "DIESEL_LIQBIO": "AGRDST", "RFO": "AGROIL", "NG_BIOGAS": "AGRGAS",
                      "SOLAR_GEO": "AGRGEO", "LPG": "AGRLPG", "SOLIDS": "AGRCOA"}}
GROUP_OUTPUT = {"LOW_ENTH": "AGR_Low_Ent_Het", "HEAT_USE": "AGR_Spe_Het_Use"}
MANUAL = {("LOW_ENTH", "MT"): "AGRDST", ("HEAT_USE", "DE"): "AGRDST"}


# agriculture's fuels reconciled with Eurostat's FC_OTH_AF_E (docs/data/phase1.md section 107): JRC-IDEES fuel -> the
# carrier it is scaled to; NG_BIOGAS is first split into natural gas and biogas by Eurostat's ratio (Germany's 34.3 PJ
# of "gas incl. biogas": 10.8 of natural gas and 23.5 of biogas); the biogas is burnt as AGRBIO where the end use takes
# it (specific heat uses), the rest stays with the gas (low enthalpy heat has no biomass input)
AGR_CARRIER = {"ELEC": "elec", "NG_BIOGAS": "gas", "BIOGAS": "biogas", "DIESEL_LIQBIO": "oil", "RFO": "oil",
               "LPG": "oil", "BIOMASS_WASTE": "bio", "STEAM_DISTR": "heat", "SOLIDS": "coal"}
EUROSTAT_AGR = {"elec": ["E7000"], "gas": ["G3000"], "biogas": ["R5300"],
                "oil": ["O4000XBIO", "R5210B", "R5210P", "R5220B", "R5220P", "R5230B", "R5230P", "R5290"],
                "bio": ["R5110-5150_W6000RI", "R5160", "W6210"], "heat": ["H8000"],
                "coal": ["C0000X0350-0370", "C0350-0370", "P1000", "S2000"]}
BIOGAS_USE = "HEAT_USE"
# the countries in Eurostat's balances but not in JRC-IDEES: their agriculture's end-use and fuel structure from a
# proxy country's (all its fuels), reconciled with their own Eurostat totals (section 109)
PROXY = {"UK": "FR", "NO": "SE"}


def eurostat_agriculture(year: int, path: Path = ROOT / "data" / "sources" / "eurostat" / "nrg_bal_c.parquet") -> pd.DataFrame:
    """country x carrier: agriculture's final consumption (FC_OTH_AF_E), ktoe (JRC-IDEES's unit)"""
    x = pd.read_parquet(path, columns=["nrg_bal", "siec", "geo", "time", "value"])
    x = x[(x["nrg_bal"] == "FC_OTH_AF_E") & (x["time"].astype(int) == year)]
    out = {k: x[x["siec"].isin(v)].groupby("geo")["value"].sum() / 1000 / KTOE_PJ for k, v in EUROSTAT_AGR.items()}
    return pd.DataFrame(out).fillna(0.0)


def reconcile(d: pd.DataFrame, e: pd.DataFrame) -> pd.DataFrame:
    """JRC-IDEES's agriculture rows (country, use, fuel, value ktoe) with each carrier at Eurostat's: NG_BIOGAS split
    into gas and BIOGAS (the biogas taken from the specific heat uses first), then every carrier's rows scaled to
    Eurostat's total (to 0 where Eurostat has none); a carrier JRC-IDEES does not have, or a country Eurostat does not,
    left as it is"""
    out = []
    for c, x in d.groupby("country"):
        x = x.copy()
        if c not in e.index:
            out.append(x)
            continue
        ng = x["fuel"] == "NG_BIOGAS"
        both = e.at[c, "gas"] + e.at[c, "biogas"]
        biogas = min(x.loc[ng, "value"].sum() * (e.at[c, "biogas"] / both if both > 0 else 0.0), x.loc[ng, "value"].sum())
        moved = []
        for use in [BIOGAS_USE] + sorted(set(x.loc[ng, "use"]) - {BIOGAS_USE}):
            for i in x.index[ng & (x["use"] == use)]:
                take = min(biogas, x.at[i, "value"])
                if take > 0:
                    x.at[i, "value"] -= take
                    if use == BIOGAS_USE:
                        moved.append({**x.loc[i].to_dict(), "fuel": "BIOGAS", "value": take})
                    else:                             # no biomass input there: it stays gas, counted as gas's
                        x.at[i, "value"] += take
                    biogas -= take
        x = pd.concat([x, pd.DataFrame(moved)], ignore_index=True) if moved else x
        carrier = x["fuel"].map(AGR_CARRIER)
        for k in e.columns:
            if k == "biogas":                         # moved above, at most Eurostat's
                continue
            # (the gas rows keep any biogas low enthalpy heat burns: scaled to Eurostat's natural gas, as the gate
            # counts AGRGAS)
            have, target = x.loc[carrier == k, "value"].sum(), e.at[c, k]
            if have > 0:                              # (a carrier Eurostat has none of goes: Cyprus's 0.12 PJ of gas)
                x.loc[carrier == k, "value"] *= target / have
        out.append(x)
    return pd.concat(out, ignore_index=True)


def from_jrc_idees(year: int, path: Path = ROOT / "data" / "sources" / "jrc_idees" / "tertiary.parquet",
                   eurostat: bool = True, eurostat_year: int | None = None):
    """(demand PJ by country, end-use energy: output × country, fuel energy: {group: commodity × country}) of a year,
    the fuels reconciled with Eurostat's (`reconcile`; of `eurostat_year`, default the same year) unless `eurostat`
    is False"""
    d = pd.read_parquet(path)
    d = d[(d["sheet"] == "AGR_fec") & (d["year"] == year) & d["code"].str.startswith("FEC.")]
    parts = d["code"].str.split(".")
    d = d.assign(use=parts.str[6], fuel=parts.str[-1])
    d = d[d["country"].str.len() == 2]                      # the countries (not the EU aggregate)
    if eurostat:
        e = eurostat_agriculture(eurostat_year or year)
        # (the proxy's solar, geothermal and ambient heat are not borrowed: nothing says the country has them)
        proxies = [d[(d["country"] == src) & d["fuel"].isin(list(AGR_CARRIER))].assign(country=c)
                   for c, src in PROXY.items() if c in e.index]
        d = pd.concat([d] + proxies, ignore_index=True)
        d = reconcile(d[["country", "use", "fuel", "value", "code"]], e)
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


# the shares in the calibration years after 2019 (D12; docs/data/phase1.md section 137): the 2019 shares, extrapolated
# (option 15), kept 2019's fuel mix while history's moved (the fifty-eighth fast case: agriculture's carriers within 1
# % of Eurostat in total but 17 of 53 cells within 5 % in 2023, 14 of 55 in 2025): the end-use and fuel shares of 2023
# (JRC-IDEES 2023 reconciled with Eurostat 2023) and of 2025 (JRC-IDEES 2023 reconciled with Eurostat 2024), as
# FLO_SHAR LO at those years in an insert sheet of Scen_ZATEMP_Calibration
MS_BOOK = ROOT / "model" / "v5" / "SuppXLS" / "Scen_ZATEMP_Calibration"
MS_SHEET, MS_TITLE = "AGR_Shares_Milestones.csv", "AGR Shares Milestones"


def milestone_rows(years: dict | None = None) -> tuple[list[list[str]], int]:
    """the insert table: FLO_SHAR LO of the demand technology's end uses and the two multi-fuel end uses' fuels in the
    calibration years after 2019; values set"""
    from datapipe.build.settings import CALIBRATION
    years = years or {m: s for m, s in CALIBRATION.items() if m > 2019}
    rows, n, regions = [], 0, None
    for m, s in sorted(years.items()):
        demand, uses, fuels = from_jrc_idees(min(s, 2023), eurostat_year=s)
        shares = end_use_shares(uses)
        t1, t2 = _fill_tables(demand, shares, fuel_shares(fuels, shares))
        regions = regions or [c for c in t1.columns if len(c) == 2 and c.isupper() and c in demand.index]
        val = lambda r, c: repr(round(float(r[c]), 6)) if c in r.index and str(r[c]).strip() not in ("", "nan") else ""
        for _, r in t1.iterrows():
            if r["Attribute"] != "Demand" and r["Comm-IN"] in shares.index:
                rows.append(["", "", "LO", "FLO_SHAR", str(m), "AGR_Agr_For_Fis-Tech", r["Comm-IN"], *[val(r, c) for c in regions]])
                n += 1
        tech = None
        for _, r in t2.iterrows():
            if r["TechName"]:
                tech = r["TechName"] if r["Comm-OUT"] in GROUP_OUTPUT.values() else None
                continue
            if tech and r["Comm-IN"]:
                rows.append(["", "", "LO", "FLO_SHAR", str(m), tech, r["Comm-IN"], *[val(r, c) for c in regions]])
                n += 1
    head = [["", "~TFM_INS"], ["", "TimeSlice", "LimType", "Attribute", "Year", "Pset_PN", "Cset_CN", *regions]]
    return head + rows, n


def write_milestones() -> Path:
    import json
    rows, n = milestone_rows()
    with open(MS_BOOK / MS_SHEET, "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh, lineterminator="\n").writerows(rows)
    book = json.loads((MS_BOOK / "_workbook.json").read_text())
    if not any(s["csv"] == MS_SHEET for s in book["sheets"]):
        book["sheets"].append({"title": MS_TITLE, "csv": MS_SHEET})
        (MS_BOOK / "_workbook.json").write_text(json.dumps(book, indent=1) + "\n")
    print(f"{MS_SHEET}: {n} agriculture shares in the calibration years")
    return MS_BOOK / MS_SHEET


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--year", type=int, default=2019)
    p.add_argument("--write", action="store_true", help="write the tables into model/v5 (the updated model)")
    a = p.parse_args(argv)
    if a.write:
        print(f"-> {write_v5(a.year)}")
        write_milestones()
        return
    demand, uses, fuels = from_jrc_idees(a.year)
    s = end_use_shares(uses)
    print("demand PJ"); print(demand.round(2).to_string())
    print(s.round(3).iloc[:, :8].to_string())


if __name__ == "__main__":
    sys.exit(main())
