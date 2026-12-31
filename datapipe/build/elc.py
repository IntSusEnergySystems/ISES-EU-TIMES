"""VT_EUReg_ELC's district heating (docs/data/phase1.md section 4): the heat-only plants EEHP_DistHeating, from
Eurostat's balances of district heating plants, in the logic of the template's "distHeat for VEDA" and "Dist Heat"
sheets:

- EFF per country: MIN(0.92, the mean over the years of heat output / fuel input);
- ACT_BND LO per year: the heat output;
- PASTI (the base year): MAX(ACT_BND LO) / AFA (0.3) / 31.536;
- Share-I~UP per input commodity and year: its input / the year's total input.

The balances are a long table (flow: "in" or "out", product, country, year, PJ) with the template's product names
("All products", "Gas", "Solid fuels"...); `old_dump` reads the template's own (2010-2014), `nrg_bal_c` the current.

    .venv/bin/python -m datapipe.build.elc [--years 2015-2019] [--source nrg_bal_c|template] [--write]
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
TEMPLATE = ROOT / "model" / "veda" / "VT_EUReg_ELC_V2p0"
CAP, AFA = 0.92, 0.3
# the template's products (its "distHeat for VEDA" mapping) and the model's input commodities
COMMODITY = {"Gas": "ELCGAS", "Solid fuels": "ELCCOH", "Total petroleum products": "ELCHFO",
             "Waste (non-renewable)": "ELCMUN", "Biomass and renewable wastes": "ELCWOO", "Geothermal Energy": "ELCGEO",
             "Solar thermal": "ELCSOL"}     # (the renewables' sub-products are in their aggregate)
# nrg_bal_c: heat-only plants (main activity and autoproducers), their inputs by siec and heat output
FLOWS = {"TI_EHG_MAPH_E": "in", "TI_EHG_APH_E": "in", "TO_EHG_MAPH": "out", "TO_EHG_APH": "out"}
PRODUCTS = {"TOTAL": "All products", "G3000": "Gas", "C0350-0370": "Gas", "C0000X0350-0370": "Solid fuels",
            "P1000": "Solid fuels", "S2000": "Solid fuels", "O4000XBIO": "Total petroleum products",
            "W6100_6220": "Waste (non-renewable)", "R5110-5150_W6000RI": "Biomass and renewable wastes",
            "W6210": "Biomass and renewable wastes", "R5300": "Biomass and renewable wastes",
            "R5200": "Biomass and renewable wastes", "RA200": "Geothermal Energy", "RA410": "Solar thermal"}


def old_dump(path: Path = TEMPLATE / "DistHeat-Eurostat_dump.csv") -> pd.DataFrame:
    d = pd.read_csv(path, usecols=range(6), dtype=str)
    d = d[d["indic_nrg"].isin(["B_101009", "B_101109"])]
    return pd.DataFrame({"flow": d["indic_nrg"].map({"B_101009": "in", "B_101109": "out"}),
                         "product": d["Commodity"], "country": d["geo"], "year": d["time"].astype(int),
                         "PJ": d["PJ"].astype(float)})


def nrg_bal_c(path: Path = ROOT / "data" / "sources" / "eurostat" / "nrg_bal_c.parquet") -> pd.DataFrame:
    d = pd.read_parquet(path, columns=["nrg_bal", "siec", "geo", "time", "value"])
    d = d[d["nrg_bal"].isin(FLOWS) & d["siec"].isin(PRODUCTS)]
    d = d.assign(flow=d["nrg_bal"].map(FLOWS), product=d["siec"].map(PRODUCTS), country=d["geo"],
                 year=d["time"].astype(int), PJ=d["value"] / 1000)
    return d.groupby(["flow", "product", "country", "year"], as_index=False)["PJ"].sum()


def _series(b: pd.DataFrame, flow: str, product: str, years) -> pd.DataFrame:
    """year × country of one flow and product (the pivot's "Sum of PJ")"""
    d = b[(b["flow"] == flow) & (b["product"] == product) & b["year"].isin(years)]
    return d.pivot_table(index="year", columns="country", values="PJ", aggfunc="sum").reindex(list(years))


def efficiency(b: pd.DataFrame, years) -> pd.Series:
    """MIN(0.92, mean over the years of output / input); a country with no input in any year: 0.92 (IFERROR)"""
    eff = (_series(b, "out", "All products", years) / _series(b, "in", "All products", years)).replace([np.inf, -np.inf], np.nan)
    return eff.mean().clip(upper=CAP).fillna(CAP)


def heat_output(b: pd.DataFrame, years) -> pd.DataFrame:
    return _series(b, "out", "All products", years)


def shares(b: pd.DataFrame, years) -> dict[str, pd.DataFrame]:
    """commodity -> year × country: its input / the year's total input"""
    total = _series(b, "in", "All products", years)
    d = b[(b["flow"] == "in") & b["product"].isin(COMMODITY) & b["year"].isin(years)]
    d = d.assign(commodity=d["product"].map(COMMODITY))
    out = {}
    for c in sorted(set(COMMODITY.values())):
        x = d[d["commodity"] == c].pivot_table(index="year", columns="country", values="PJ", aggfunc="sum")
        out[c] = (x.reindex(index=list(years), columns=total.columns).fillna(0) / total).replace([np.inf, -np.inf], np.nan)
    return out


def write_v5(balances: pd.DataFrame, years: range, calibration: range = range(2019, 2024), base_year: int = 2019,
             later: dict | None = None) -> Path:
    """the table into model/v5/VT_EUReg_ELC_V2p0: EFF from `years`, the heat output (ACT_BND LO) and fuel shares of
    the calibration years in place of 2010-2014, PASTI of the base year from their peak; the 2030 rows kept.
    `later` (model year -> its statistics' year; default {2025: 2024}, decision D12): the rows of the last calibration
    year repeated for that model year with the statistics of its year (section 138 item 19: without them the heat-only
    plants had a floor through 2023 and none in 2025: their output fell from 723 PJ in 2023 to 285 in 2025 against
    Eurostat's 717 in 2024)"""
    from datapipe.build import vedatable
    sheet, tag = "Dist_Heat.csv", "~FI_T: Share-I~UP"
    t = vedatable.read(TEMPLATE / sheet, tag)
    stat = dict(later) if later is not None else {2025: 2024}
    out_later = {y: heat_output(balances, (s,)) for y, s in stat.items()}
    sh_later = {y: shares(balances, (s,)) for y, s in stat.items()}
    eff, out, sh = efficiency(balances, years), heat_output(balances, calibration), shares(balances, calibration)
    regions = [c for c in eff.index if c in out.columns or c in t.columns]
    t = t.rename(columns={"2010": str(base_year)})
    for c in regions:
        if c not in t.columns:
            t[c] = ""
    old_years = {str(y): y2 for y, y2 in zip(range(2010, 2015), calibration)}
    # the stock delivers the peak of every calibrated year: PASTI = MAX(ACT_BND LO) / AFA, the later years' statistics
    # included (the sixty-eighth cycle was infeasible: Eurostat's 2024 output above the 2019-2023 peak in nine
    # countries, Spain's 2.2 PJ against a stock of 0)
    peak = pd.concat([out, *out_later.values()]).max()
    rows = []
    for i, r in t.iterrows():
        row = r.copy()
        kind = None
        if r["Attribute"] == "EFF":
            row[str(base_year)] = eff.reindex(regions).mean()
            for c in regions:
                row[c] = eff.get(c, np.nan)
        elif r["Attribute"] == "ACT_BND" and r["Year"] in old_years:
            y = old_years[r["Year"]]
            row["Year"] = str(y)
            for c in regions:
                row[c] = out.at[y, c] if c in out.columns else np.nan
            kind = "ACT_BND"
        elif r["Attribute"] == "PASTI":
            row["Year"] = str(base_year)
            for c in regions:
                row[c] = peak[c] / AFA / 31.536 if c in peak.index and pd.notna(peak[c]) else np.nan
        elif r["Comm-IN"] in sh and r["Year"] in old_years:
            y = old_years[r["Year"]]
            row["Year"] = str(y)
            for c in regions:
                row[c] = sh[r["Comm-IN"]].at[y, c] if c in sh[r["Comm-IN"]].columns else np.nan
            kind = r["Comm-IN"]
        rows.append(row)
        if kind is not None and str(max(calibration)) == str(row["Year"]):
            # the rows of the last calibration year, once more for the later model years on their own statistics
            for y in sorted(stat):
                new = row.copy()
                new["Year"] = str(y)
                table = out_later[y] if kind == "ACT_BND" else sh_later[y][kind]
                for c in regions:
                    new[c] = table.at[stat[y], c] if c in table.columns else np.nan
                rows.append(new)
    return vedatable.write(TEMPLATE.name, [(sheet, tag, 0)], [(tag, pd.DataFrame(rows))])


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--years", default="2015-2019")
    p.add_argument("--source", choices=["nrg_bal_c", "template"], default="nrg_bal_c")
    p.add_argument("--write", action="store_true", help="write the table into model/v5 (the updated model)")
    a = p.parse_args(argv)
    y0, y1 = (int(x) for x in a.years.split("-"))
    b, yrs = (nrg_bal_c() if a.source == "nrg_bal_c" else old_dump()), range(y0, y1 + 1)
    if a.write:
        print(f"-> {write_v5(b, yrs)}")
        return
    print("EFF"); print(efficiency(b, yrs).round(3).to_string())
    print("output"); print(heat_output(b, yrs).round(2).to_string()[:800])


if __name__ == "__main__":
    sys.exit(main())
