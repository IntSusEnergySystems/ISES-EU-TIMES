"""VT_EUReg_SUP's balance-driven tables (docs/data/phase1.md): the energy inputs of coal mining (SPRICOH100), of the
coke ovens (SSCDCOKE00, with coke's output share) and of the oil and gas pipelines (SPIPGAS100, SPIPOIL100), per
country, from Eurostat balances averaged over a span of years, in the template's own logic (its "Copied Pivots"
and "VEDA Tables" sheets):

- coal mining, INPUT of c: energy used in coal mines (product group of c) / primary production of solid fuels;
- coke ovens, INPUT of c: energy used in coke ovens / coke ovens' total output; Share-O: their solid output / total;
- pipelines, INPUT of c: energy used for pipeline transport / (primary production + imports of oil and of gas);

each with an all-region default (the column "2010" of the template): the mean of the countries' values.

The balances are a long table (sector, product, country, year, PJ) with the template's sector labels and Eurostat's
old product codes (2000 solid fuels, 3000 oil, 4000 gas, 5200 derived heat, 6000 electricity); `old_dump` reads the
template's own dump (2009-2014).

    .venv/bin/python -m datapipe.build.sup [--years 2015-2019] [--source nrg_bal_c|template]
"""
import argparse
import sys
from pathlib import Path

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


def _with_default(table: pd.DataFrame, regions: list | None = None) -> pd.DataFrame:
    """the all-region column (the template's "2010"): the mean of the regions' values, blanks left out (the
    template's own columns: its pipeline table has 18 of the countries with data)"""
    if regions is not None:
        table = table.reindex(columns=regions)
    return table.assign(ALL=table.mean(axis=1, skipna=True))[["ALL", *table.columns]]


def coal_mining(balances: pd.DataFrame, years: range, regions: list | None = None) -> pd.DataFrame:
    used = pivot(balances, "Consumption in Coal Mines", years)
    produced = pivot(balances, "Primary production", years).reindex(columns=used.columns)
    rows = {c: used.reindex([g]).iloc[0] / produced.loc["2000"] for c, g in GROUPS.items()}
    table = pd.DataFrame(rows).T.sort_index()
    return _with_default(table.where(table != 0), regions)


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


def pipelines(balances: pd.DataFrame, years: range, regions: list | None = None) -> pd.DataFrame:
    used = pivot(balances, "Consumption in Pipeline transport", years)
    supply = sum(pivot(balances, s, years).reindex(["3000", "4000"]).fillna(0).sum()
                 for s in ("Primary production", "Imports")).reindex(used.columns)
    rows = {c: used.reindex([g]).iloc[0].fillna(0) / supply for c, g in GROUPS.items() if c != "SUPCOA" and c != "SUPHTH"}
    return _with_default(pd.DataFrame(rows).T.sort_index(), regions)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--years", default="2015-2019")
    p.add_argument("--source", choices=["nrg_bal_c", "template"], default="nrg_bal_c",
                   help="Eurostat's current balances, or the template's own dump (2009-2014)")
    a = p.parse_args(argv)
    y0, y1 = (int(x) for x in a.years.split("-"))
    b, yrs = (nrg_bal_c() if a.source == "nrg_bal_c" else old_dump()), range(y0, y1 + 1)
    for name, f in (("coal mining", coal_mining), ("coke ovens", coke_ovens), ("pipelines", pipelines)):
        print(name); print(f(b, yrs).round(5).to_string()[:1500])


if __name__ == "__main__":
    sys.exit(main())
