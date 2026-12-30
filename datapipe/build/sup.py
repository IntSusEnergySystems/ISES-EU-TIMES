"""VT_EUReg_SUP's balance-driven tables (docs/data/phase1.md): the energy inputs of coal mining (SPRICOH100), of the
coke ovens (SSCDCOKE00, with coke's output share) and of the oil and gas pipelines (SPIPGAS100, SPIPOIL100), per
country, from Eurostat balances averaged over a span of years, in the template's own logic (its "Copied Pivots"
and "VEDA Tables" sheets):

- coal mining, INPUT of c: energy used in coal mines (product group of c) / primary production of solid fuels;
- oil and gas extraction, INPUT of c: energy used in oil and gas extraction / primary production of oil and gas;
- coke ovens, INPUT of c: energy used in coke ovens / coke ovens' total output; Share-O: their solid output / total;
- pipelines, INPUT of c: energy used for pipeline transport / (primary production + imports of oil and of gas);
- the flexible refinery (SSCDRFLX00), UP and LO output shares by commodity: MIN(sum of its products' max / min
  shares in the country's refinery output, 1);

each with an all-region default (the column "2010" of the template): the mean of the countries' values.

The balances are a long table (sector, product, country, year, PJ) with the template's sector labels and Eurostat's
old product codes (2000 solid fuels, 3000 oil, 4000 gas, 5200 derived heat, 6000 electricity); `old_dump` reads the
template's own dump (2009-2014).

    .venv/bin/python -m datapipe.build.sup [--years 2015-2019] [--source nrg_bal_c|template] [--write]
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
TEMPLATE = ROOT / "model" / "veda" / "VT_EUReg_SUP_V2p0"
# the model's regions (31 and the Balkans; Kosovo XK in Eurostat): the template's tables leave out TR, UA, MD
COUNTRIES = {"AL", "AT", "BA", "BE", "BG", "CH", "CY", "CZ", "DE", "DK", "EE", "EL", "ES", "FI", "FR", "HR", "HU", "IE",
             "IS", "IT", "LT", "LU", "LV", "ME", "MK", "MT", "NL", "NO", "PL", "PT", "RO", "RS", "SE", "SI", "SK", "UK", "XK"}
# the model's commodities and the product groups they stand for
GROUPS = {"SUPCOA": "2000", "SUPRPP": "3000", "SUPGAS": "4000", "SUPHTH": "5200", "SUPELC": "6000"}


def old_dump(path: Path = TEMPLATE / "Eurostat_Dump.csv") -> pd.DataFrame:
    d = pd.read_csv(path, usecols=range(8), dtype=str)
    d = d.rename(columns={"Sector": "sector", "Country": "country", "Year": "year"})
    return pd.DataFrame({"sector": d["sector"], "product": d["product"], "country": d["country"],
                         "year": d["year"].astype(int), "PJ": d["PJ"].astype(float)})


# Eurostat's balances since 2019 (nrg_bal_c: nrg_bal × siec, TJ) in the template's sectors and product groups
SECTORS = {"PPRD": "Primary production", "IMP": "Imports", "NRG_CM_E": "Consumption in Coal Mines",
           "NRG_OIL_NG_E": "Consumption in Oil and gas extraction", "NRG_CO_E": "Consumption in Coke Ovens",
           "TO_CO": "Transformation output from Coke Ovens", "FC_TRA_PIPE_E": "Consumption in Pipeline transport"}
PRODUCTS = {"TOTAL": "0",
            "C0000X0350-0370": "2000", "P1000": "2000", "S2000": "2000",     # solid fossil fuels, peat, oil shale
            "O4000XBIO": "3000",                                             # oil and petroleum products
            "G3000": "4000", "C0350-0370": "4000",                           # natural and manufactured gases
            "H8000": "5200", "E7000": "6000"}                                # derived heat, electricity


def nrg_bal_c(path: Path = ROOT / "data" / "sources" / "eurostat" / "nrg_bal_c.parquet") -> pd.DataFrame:
    """nrg_bal_c (datapipe.eurostat) as the template's balances: sector, product group, country, year, PJ"""
    d = pd.read_parquet(path, columns=["nrg_bal", "siec", "geo", "time", "value"])
    d = d[d["nrg_bal"].isin(SECTORS) & d["siec"].isin(PRODUCTS)]
    d = d.assign(sector=d["nrg_bal"].map(SECTORS), product=d["siec"].map(PRODUCTS),
                 country=d["geo"], year=d["time"].astype(int), PJ=d["value"] / 1000)
    return d.groupby(["sector", "product", "country", "year"], as_index=False)["PJ"].sum()


def pivot(balances: pd.DataFrame, sector: str, years: range) -> pd.DataFrame:
    """product × country: the mean of the sector's records over the years (an Excel pivot's "Average of PJ")"""
    d = balances[(balances["sector"] == sector) & balances["year"].isin(years) & balances["country"].isin(COUNTRIES)]
    return d.pivot_table(index="product", columns="country", values="PJ", aggfunc="mean")


def _with_default(table: pd.DataFrame, regions: list | None = None, weighted: pd.Series | None = None) -> pd.DataFrame:
    """the all-region column (the template's "2010"): the mean of the regions' values, blanks left out (the
    template's own columns: its pipeline table has 18 of the countries with data); or, for the updated model, the
    ratio of the totals (`weighted`: numerator / denominator summed over the countries), which a country with
    almost no production does not dominate (Italy's coal mines: 0.67 MJ of electricity per MJ of coal in 2015-2019)"""
    if regions is not None:
        table = table.reindex(columns=regions)
    default = weighted if weighted is not None else table.mean(axis=1, skipna=True)
    return table.assign(ALL=default)[["ALL", *table.columns]]


def _ratio_of_totals(used: pd.DataFrame, produced: pd.Series) -> pd.Series:
    """per product group: the countries' use summed / their production summed (countries with both)"""
    both = produced[produced > 0].index.intersection(used.columns)
    return pd.Series({c: used.reindex([g]).iloc[0][both].sum() / produced[both].sum() for c, g in GROUPS.items()})


def coal_mining(balances: pd.DataFrame, years: range, regions: list | None = None, weighted: bool = False) -> pd.DataFrame:
    used = pivot(balances, "Consumption in Coal Mines", years)
    produced = pivot(balances, "Primary production", years).reindex(columns=used.columns)
    rows = {c: used.reindex([g]).iloc[0] / produced.loc["2000"] for c, g in GROUPS.items()}
    table = pd.DataFrame(rows).T.sort_index()
    # no production (France's coal mines still use energy): blank, as the template's IFERROR
    table = table.replace([np.inf, -np.inf], np.nan)
    default = _ratio_of_totals(used, produced.loc["2000"]).reindex(table.index) if weighted else None
    return _with_default(table.where(table != 0), regions, default)


def oil_gas_extraction(balances: pd.DataFrame, years: range, regions: list | None = None,
                       weighted: bool = False) -> pd.DataFrame:
    """SPRIGAS100 / SPRIOIL100: energy used in oil and gas extraction / primary production of oil and gas"""
    used = pivot(balances, "Consumption in Oil and gas extraction", years)
    pp = pivot(balances, "Primary production", years).reindex(["3000", "4000"]).fillna(0).sum()
    produced = pp.reindex(used.columns)
    rows = {c: used.reindex([g]).iloc[0] / produced for c, g in GROUPS.items()}
    table = pd.DataFrame(rows).T.sort_index().replace([np.inf, -np.inf], np.nan)
    default = _ratio_of_totals(used, produced).reindex(table.index) if weighted else None
    return _with_default(table.where(table != 0), regions, default)


def coke_ovens(balances: pd.DataFrame, years: range) -> pd.DataFrame:
    used = pivot(balances, "Consumption in Coke Ovens", years)
    out = pivot(balances, "Transformation output from Coke Ovens", years).reindex(columns=used.columns)
    total = out.loc["0"]
    # the countries with coke ovens (an output), as the template's table
    total = total[total > 0]
    used, out = used.reindex(columns=total.index), out.reindex(columns=total.index)
    rows = {c: used.reindex([g]).iloc[0].fillna(0) / total for c, g in GROUPS.items()}
    rows["Share-O"] = out.reindex(["2000"]).iloc[0].fillna(0) / total
    return pd.DataFrame(rows).T.fillna(0)


def pipelines(balances: pd.DataFrame, years: range, regions: list | None = None, weighted: bool = False) -> pd.DataFrame:
    used = pivot(balances, "Consumption in Pipeline transport", years)
    supply = sum(pivot(balances, s, years).reindex(["3000", "4000"]).fillna(0).sum()
                 for s in ("Primary production", "Imports")).reindex(used.columns)
    rows = {c: used.reindex([g]).iloc[0].fillna(0) / supply for c, g in GROUPS.items() if c != "SUPCOA" and c != "SUPHTH"}
    table = pd.DataFrame(rows).T.sort_index().replace([np.inf, -np.inf], np.nan)
    default = _ratio_of_totals(used, supply).reindex(table.index) if weighted else None
    return _with_default(table, regions, default)


# refinery outputs (nrg_bal_c TO_RPI_RO by siec) as the products of the template's "Flexible Refinery" sheet
REFINERY = {"O4651": "Aviation gasoline", "O4695": "Bitumen", "O4620": "Ethane",
            "O4671XR5220B": "Gas/diesel oil (without bio components)", "O4652XR5210B": "Gasoline (without bio components)",
            "O4653": "Gasoline type jet fuel", "O4661XR5230B": "Kerosene type jet fuel (without bio components)",
            "O4630": "Liquified petroleum gas (LPG)", "O4692": "Lubricants", "O4640": "Naphtha", "O4669": "Other kerosene",
            "O4699": "Other Oil Products", "O4694": "Paraffin Waxes", "O4693": "Petroleum coke", "O4610": "Refinery gas",
            "O4680": "Total fuel oil", "O4691": "White Spirit and SBP"}


def template_refinery_shares(path: Path = TEMPLATE / "Flexible_Refinery.csv"):
    """the sheet's two blocks (max and min share of each product in a country's refinery output, Eurostat
    1990-2014) and the products' model commodities: (max, min) product × country, commodity by product"""
    import csv
    rows = list(csv.reader(open(path, newline="")))
    head = rows[3]
    cols = [j for j in range(4, len(head)) if head[j].strip()]
    split = next(j for j in cols[1:] if head[j] == head[cols[0]])          # the country list starts again
    data = [r for r in rows[5:22] if r and r[0].strip()]
    label = lambda r: r[0].strip()
    commodity = {label(r): r[3].strip() for r in data}

    def block(js):
        return pd.DataFrame({head[j]: {label(r): float(r[j]) if j < len(r) and r[j].strip() else np.nan for r in data}
                             for j in js})
    return block([j for j in cols if j < split]), block([j for j in cols if j >= split]), commodity


def refinery_shares(path: Path = ROOT / "data" / "sources" / "eurostat" / "nrg_bal_c.parquet", years=range(2015, 2024)):
    """each product's share in a country's refinery output (TO_RPI_RO), its max and min over the years"""
    d = pd.read_parquet(path, columns=["nrg_bal", "siec", "geo", "time", "value"])
    d = d[(d["nrg_bal"] == "TO_RPI_RO") & d["siec"].isin(REFINERY) & d["time"].astype(int).isin(years)]
    d = d.assign(product=d["siec"].map(REFINERY))
    total = d.groupby(["geo", "time"])["value"].transform("sum")
    d = d.assign(share=d["value"] / total)[total > 0]
    return (d.pivot_table(index="product", columns="geo", values="share", aggfunc="max"),
            d.pivot_table(index="product", columns="geo", values="share", aggfunc="min"))


def refinery_bounds(max_share: pd.DataFrame, min_share: pd.DataFrame, commodity: dict,
                    default_regions: list | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """the template's UP and LO output shares of SSCDRFLX00 by commodity: MIN(sum of its products' shares, 1); the
    UP default the mean over `default_regions` (the template's: its columns J:AL, the commented-out Moldova in, the
    last, Kosovo, out), by default the model regions"""
    def by_commodity(t):
        g = t.groupby(t.index.map(commodity)).sum()          # no product: 0 (the template's SUMIF), averaged in
        return g.clip(upper=1)
    up = by_commodity(max_share)
    regions = default_regions if default_regions is not None else [c for c in up.columns if c in COUNTRIES]
    return up.assign(ALL=up[regions].mean(axis=1, skipna=True))[["ALL", *up.columns]], by_commodity(min_share)


# the template's tables the builder rewrites: (sheet, tag, nth), the key column, the computed rows' keys
TABLES = {"coal": ("VEDA_Tables.csv", "~FI_T: INPUT", 0), "coke": ("VEDA_Tables.csv", "~FI_T: FX", 0),
          "pipes": ("VEDA_Tables.csv", "~FI_T: INPUT", 1), "refinery": ("Flexible_Refinery.csv", "~FI_T: Share-O", 0)}


def _fill(template: pd.DataFrame, key: str, built: pd.DataFrame, year: int, default: str | None,
          rows: pd.Series | None = None) -> pd.DataFrame:
    """the template's table with the built values in place: the computed rows (keys of `built`) get the regions'
    values (new region columns added), their default column (the template's "2010") becomes the base year's;
    the template's other rows (e.g. COHRSV 1) are kept"""
    t = template.copy()
    if default is not None:
        t = t.rename(columns={default: str(year)})
    regions = [c for c in built.columns if c != "ALL"]
    for c in regions:
        if c not in t.columns:
            t[c] = ""
    for i, k in t[key].items():
        if k in built.index and (rows is None or rows[i]):
            for c in regions:
                v = built.at[k, c]
                t.at[i, c] = "" if pd.isna(v) else v
            if default is not None and "ALL" in built.columns:
                t.at[i, str(year)] = built.at[k, "ALL"]
    return t


def write_v5(balances: pd.DataFrame, years: range, base_year: int = 2019) -> Path:
    """the three tables into model/v5/VT_EUReg_SUP_V2p0 (datapipe.build.vedatable): the template's switched off,
    the built ones in its Builder sheet"""
    from datapipe.build import vedatable
    coal = coal_mining(balances, years, weighted=True)
    oilgas = oil_gas_extraction(balances, years, weighted=True)
    coke = coke_ovens(balances, years)
    pipes = pipelines(balances, years, weighted=True)
    out = []
    # one table: coal and lignite mining (SPRICOH100, SPRICOL100), gas and oil extraction (SPRIGAS100, SPRIOIL100)
    t = vedatable.read(TEMPLATE / TABLES["coal"][0], TABLES["coal"][1], TABLES["coal"][2])
    mining = t["TechName"].isin(["SPRICOH100", "SPRICOL100"])
    t = _fill(t, "Comm-IN", coal, base_year, "2010", rows=mining)
    out.append((TABLES["coal"][1], _fill(t, "Comm-IN", oilgas, base_year, str(base_year),
                                        rows=t["TechName"].isin(["SPRIGAS100", "SPRIOIL100"]))))
    t = vedatable.read(TEMPLATE / TABLES["coke"][0], TABLES["coke"][1], TABLES["coke"][2])
    key = t["Comm-IN-A"].where(t["Comm-IN-A"] != "", t["Attribute"])
    filled = _fill(t.assign(_key=key), "_key", coke, base_year, None).drop(columns="_key")
    # (phase1.md section 138 item 15) the ovens' activity is capped, no longer fixed: the table fixes it at the 2015
    # values and at a 2030 projection, which with the base year 2019 held the 2015 level through the base period and
    # interpolated it to 2030: coke over-produced against the 2019-2025 demand and discarded as supply coal (SUPCOA
    # 131 PJ in Poland in 2023, 78 in Germany; steel's coal 540 PJ above Eurostat in 2019)
    act = (filled["Attribute"] == "ACT_BND") & (filled["Year"].astype(str) != "0")
    filled.loc[act, "LimType"] = "UP"
    out.append((TABLES["coke"][1], filled))
    t = vedatable.read(TEMPLATE / TABLES["pipes"][0], TABLES["pipes"][1], TABLES["pipes"][2])
    out.append((TABLES["pipes"][1], _fill(t, "Comm-IN", pipes, base_year, "2010")))
    # the refinery's output shares: the widest of the template's 1990-2014 range and the 2015-2023 one
    tmax, tmin, commodity = template_refinery_shares()
    nmax, nmin = refinery_shares()
    mx = tmax.combine(nmax.reindex(tmax.index), np.fmax)
    mn = tmin.combine(nmin.reindex(tmin.index), np.fmin)
    up, lo = refinery_bounds(mx, mn, commodity)
    t = vedatable.read(TEMPLATE / TABLES["refinery"][0], TABLES["refinery"][1], TABLES["refinery"][2])
    for i, c in t["Comm-OUT"].items():
        if c not in up.index:
            continue
        t.at[i, "UP"] = up.at[c, "ALL"]
        for col in t.columns[9:]:
            region, bound = (col[:-3], lo) if col.endswith("~LO") else (col, up)
            if region in COUNTRIES and region in bound.columns and pd.notna(bound.at[c, region]):
                t.at[i, col] = bound.at[c, region]
    out.append((TABLES["refinery"][1], t))
    return vedatable.write(TEMPLATE.name, list(TABLES.values()), out)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--years", default="2015-2019")
    p.add_argument("--source", choices=["nrg_bal_c", "template"], default="nrg_bal_c",
                   help="Eurostat's current balances, or the template's own dump (2009-2014)")
    p.add_argument("--write", action="store_true", help="write the tables into model/v5 (the updated model)")
    a = p.parse_args(argv)
    y0, y1 = (int(x) for x in a.years.split("-"))
    b, yrs = (nrg_bal_c() if a.source == "nrg_bal_c" else old_dump()), range(y0, y1 + 1)
    if a.write:
        print(f"-> {write_v5(b, yrs)}")
        return
    for name, f in (("coal mining", coal_mining), ("coke ovens", coke_ovens), ("pipelines", pipelines)):
        print(name); print(f(b, yrs).round(5).to_string()[:1500])


if __name__ == "__main__":
    sys.exit(main())
