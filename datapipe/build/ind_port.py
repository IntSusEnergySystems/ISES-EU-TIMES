"""The IND port, step 1 (decision D11; docs/data/phase1.md sections 49, 78, 83, 138 items 13 and 20): the branches'
heat and the existing single-fuel units on Eurostat's 2019 fuels.

The industry's fuels by branch are the template's, not Eurostat's (ind.py scales the existing units' STOCK with the
branch's activity and keeps its fuel mix; the multi-fuel processes keep their coefficients): on the sixty-seventh
BAU's 2019, all regions together (PJ, model / Eurostat), the other industries' gas 772 / 1,339, oil 360 / 526,
biomass 191 / 334; the chemicals' gas 537 / 843; and the calibration years keep those ratios. The stocks alone
cannot close it: a stock burns only what the branch's processes ask for, and the total is the gap (Spain's industry
burns 0.63 x Eurostat's fuel; a mix re-based at a constant total takes the cells that were right by accident, Spain's
biomass 1.00 to 0.60). So both ends, per branch group and country:

- the group's demand process (IOIDEMAND00, ICHDEMAND00, INMDEMAND00, INFDEMAND00) takes the group's heat commodities
  (process heat, steam) with a coefficient per country: it is multiplied by k, so that the heat the fuel-burning units
  deliver is what they would deliver burning Eurostat's fuel: the branch's Eurostat use less what its other processes
  (the multi-fuel ones, the machine drives) burn, the negatives at 0; the electric units' heat is kept, so the
  branch's electricity does not move;
- the existing single-fuel units' STOCK (`I<branch>(PRC|STM)<fuel>00`, by branch and fuel) take Eurostat's mix: each
  carrier's units by its residual over what they burn, the same factor for a carrier's units of the group.

Not touched: paper (its residual is two thirds black liquor, which no unit burns: the loop of section 98), steel and
the non-ferrous branches without units (the furnaces' fuels), the countries Eurostat does not cover, a carrier
without units in a group and country (its residual is lost). Like the corridor's re-base, a manual step after
datapipe.build.ind (not in the chain: its factors would follow each cycle's solve).

    .venv/bin/python -m datapipe.build.ind_port --case JRC_BAU_v5 [--year 2019] [--write]
"""
import argparse
import csv
import re
import sys
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
V5 = ROOT / "model" / "v5" / "VT_EUReg_IND_V2p0"
# the branch groups of the statistics (datapipe.industry_gap's subsectors): the demand process, the file
GROUP = {"other": ("IOIDEMAND00", "IOI.csv"), "chemicals": ("ICHDEMAND00", "IAM_ICL_ICH.csv"),
         "minerals": ("INMDEMAND00", "ICM_ILM_IGF_IGH_INM.csv"), "nonferrous": ("INFDEMAND00", "IAL_ICU_INF.csv")}
UNIT = re.compile(r"^I[A-Z]{2}(PRC|STM)(BIO|COA|COK|COG|GAS|HFO|LFO|LPG|ELC)00$")
STOCK_MARGIN = 1.05            # the stocks a little above what the heat demanded needs: the efficiencies are the
                               # solved case's, by carrier
K_MIN, K_MAX = 0.5, 2.0        # the heat coefficient's bounds: Eurostat's chemicals gas is largely feedstock (Poland's
                               # chemicals x 7.8 without the cap), and a branch whose other processes burn more than
                               # Eurostat's use would lose its heat altogether (Switzerland's minerals x 0.00)
PREFIX = {"IOI": "other", "ICH": "chemicals", "IAM": "chemicals", "ICL": "chemicals", "ICM": "minerals", "ILM": "minerals",
          "IGH": "minerals", "INM": "minerals", "IAL": "nonferrous", "ICU": "nonferrous", "INF": "nonferrous", "IPP": "paper"}
CARRIER = {"BIO": "Bioenergy", "COA": "Coal", "COK": "Coal", "COG": "Coal", "GAS": "Natural gas", "HFO": "Oil products",
           "LFO": "Oil products", "LPG": "Oil products"}


def unit_flows(case: str, year: int, data: Path = ROOT / "data") -> pd.DataFrame:
    """region, process, fuel, group, carrier, input, output (PJ, the solved case's year): the existing units' fuel
    input (the commodity of their name; 'INDELC' for the electric ones) and the heat they deliver"""
    d = data / case
    top = duckdb.sql(f"SELECT upper(d2) AS process, upper(d3) AS commodity, d4 AS io FROM read_parquet('{d / 'inputs_sets.parquet'}') "
                     f"WHERE set = 'TOP'").df()
    procs = sorted({p for p in top["process"] if UNIT.match(p)})
    f = duckdb.sql(f"""SELECT upper(region) AS region, upper(process) AS process, attribute, upper(commodity) AS commodity,
                              sum(value) AS value FROM read_parquet('{d / 'results.parquet'}')
                       WHERE period = {year} AND attribute IN ('VAR_FIn', 'VAR_FOut') AND upper(process) IN {tuple(procs)}
                       GROUP BY ALL""").df()
    out_com = top[(top.io == "OUT") & top.process.isin(procs) & ~top.commodity.str.startswith(("SE_", "NET", "INDCO2"))].groupby("process").commodity.apply(lambda s: sorted(s)[0])
    rows = []
    for (reg, p), g in f.groupby(["region", "process"]):
        fuel = "IND" + p[6:-2]
        inp = g[(g.attribute == "VAR_FIn") & (g.commodity == fuel)]["value"].sum()
        if inp == 0 and fuel == "INDELC":
            inp = g[(g.attribute == "VAR_FIn") & (g.commodity == "INDELC")]["value"].sum()
        o = g[(g.attribute == "VAR_FOut") & (g.commodity == out_com.get(p, ""))]["value"].sum()
        rows.append((reg, p, fuel, PREFIX[p[:3]], CARRIER.get(p[6:-2], "Electricity"), float(inp), float(o)))
    return pd.DataFrame(rows, columns=["region", "process", "fuel", "group", "carrier", "input", "output"])


def plan(case: str, year: int = 2019, data: Path = ROOT / "data") -> pd.DataFrame:
    """(region, group) -> k on the demand's heat coefficients, with the carriers' factors on the units' stocks:
    eurostat, units, other, model (the solved case's), residual (Eurostat's use less the other processes' use, at 0
    below), factor (the residual over the units' input; NaN without units), heat (the fuel-burning units' output),
    electric (the electric units'), k"""
    from datapipe import industry_gap as G
    u = unit_flows(case, year, data)
    m = G.model_use(case, year, data, processes=True)
    m["unit"] = m["process"].map(lambda p: bool(UNIT.match(p)))
    other = m[~m["unit"]].groupby(["region", "subsector", "carrier"])["model"].sum()
    e = G.eurostat_use(year).set_index(["region", "subsector", "carrier"])["eurostat"]
    fuels = u[u.carrier != "Electricity"].groupby(["region", "group", "carrier"])[["input", "output"]].sum()
    t = pd.concat([e.rename("eurostat"), fuels["input"].rename("units"), other.rename("other")], axis=1)
    t.index = t.index.set_names(["region", "group", "carrier"])
    t = t[t.index.get_level_values("group").isin(GROUP)].fillna(0.0)
    t["model"] = t["units"] + t["other"]
    t["residual"] = (t["eurostat"] - t["other"]).clip(lower=0.0)
    t["eff"] = (fuels["output"] / fuels["input"].where(fuels["input"] > 0)).groupby("carrier").transform(lambda s: s.fillna(s.mean()))
    eff = t["eff"]
    heat = fuels["output"].groupby(["region", "group"]).sum().rename("heat")
    elec = u[u.carrier == "Electricity"].groupby(["region", "group"])["output"].sum().rename("electric")
    base = pd.concat([heat, elec], axis=1).fillna(0.0)
    raw = (t["residual"] * eff).fillna(0.0).groupby(["region", "group"]).sum().rename("raw")
    k = base.join(raw, how="left").fillna(0.0)
    k["k raw"] = ((k["raw"] + k["electric"]) / (k["heat"] + k["electric"]).where(k["heat"] + k["electric"] > 0)).fillna(1.0)
    k["k"] = k["k raw"].clip(K_MIN, K_MAX)
    t = t.reset_index().merge(k.reset_index()[["region", "group", "heat", "electric", "k", "k raw"]], on=["region", "group"], how="left")
    # the residuals scaled so that the units deliver the heat demanded: k x (the fuel-burning units' heat + the
    # electric units') - the electric heat = the fuel heat needed; where Eurostat's total is out of the bounds every
    # carrier keeps the branch's ratio and the mix is right; a branch Eurostat leaves nothing of keeps its mix
    need = (t["k"] * (t["heat"] + t["electric"]) - t["electric"]).groupby([t["region"], t["group"]]).transform("first")
    raw = (t["residual"] * t["eff"]).groupby([t["region"], t["group"]]).transform("sum")
    heat = t["heat"]
    with pd.option_context("mode.copy_on_write", True):
        scale = (need / raw.where(raw > 0)).fillna(1.0)
        keep = (need / heat.where(heat > 0)).where(raw <= 0).fillna(1.0)
        t["target"] = t["residual"] * scale + t["units"] * keep * (raw <= 0)
        t["factor"] = STOCK_MARGIN * (t["target"] / t["units"].where(t["units"] > 0)).where(t["units"] > 0)
    return t


def apply(rows: list[list[str]], p: pd.DataFrame) -> tuple[list[list[str]], int]:
    """the group's file: the demand process's INPUT rows of the heat commodities times k per country, the fuel-burning
    units' STOCK rows times the carriers' factors; the cells changed"""
    dem = next((d for d, _ in GROUP.values() if any(len(r) > 3 and r[2] == d for r in rows)), None)
    if dem is None:
        return rows, 0
    group = next(s for s, (d, _) in GROUP.items() if d == dem)
    head = next(r for r in rows if "TechName" in r and "Attribute" in r)
    end = next(j for j in range(6, len(head)) if head[j] == "")        # the table's region columns end before
    kk = p[p["group"] == group].set_index("region")["k"].to_dict()      # the sheet's second table (further right)
    ff = p[p["group"] == group].set_index(["region", "carrier"])["factor"].to_dict()
    heat = {dem[:3] + "PRC", dem[:3] + "HTH"}
    out, n = [list(r) for r in rows], 0
    for r in out:
        if len(r) <= end:
            continue
        per_country = None
        if r[2] == dem and r[3] == "INPUT" and r[4] in heat:
            per_country = kk                                            # the heat coefficients: k by country
        elif r[3] == "STOCK" and UNIT.match(r[2] or "") and r[2][6:9] != "ELC":
            per_country = {g: ff.get((g, CARRIER[r[2][6:9]])) for g in kk}   # the stock: the carrier's factor by country
        if per_country is None:
            continue
        for i in range(6, end):
            k = per_country.get(head[i])
            if r[i] not in ("", "0") and k is not None and pd.notna(k) and abs(k - 1.0) > 1e-9:
                r[i] = repr(float(r[i]) * k)
                n += 1
    return out, n


def write(case: str, year: int = 2019, data: Path = ROOT / "data") -> tuple[pd.DataFrame, list[Path]]:
    """the four groups' files of model/v5 re-based; the plan"""
    p = plan(case, year, data)
    written = []
    for _, (_, name) in GROUP.items():
        path = V5 / name
        rows = list(csv.reader(open(path, newline="", encoding="utf-8")))
        out, n = apply(rows, p)
        with open(path, "w", newline="", encoding="utf-8") as fh:
            csv.writer(fh).writerows(out)
        written.append(path)
        print(f"{name}: {n} cells")
    return p, written


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--case", default="JRC_BAU_v5")
    ap.add_argument("--year", type=int, default=2019)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    p = plan(a.case, a.year)
    t = p.groupby(["group", "carrier"])[["eurostat", "model", "units", "other", "residual", "target"]].sum()
    f = p[p["units"] > 0].assign(after=lambda z: z["units"] * z["factor"])
    t["after"] = f.groupby(["group", "carrier"])["after"].sum()
    t["factor (EU)"] = (t["after"] / t["units"].where(t["units"] > 0)).round(2)
    print(f"{a.case}, {a.year}: the branches' fuels and the units (PJ, all regions together):")
    print(t.round(0).to_string())
    k = p.groupby(["region", "group"])["k"].first().unstack("group").round(2)
    print("\nk on the demand processes' heat coefficients, by country (the cap 2.0, the floor 0.5):")
    print(k.to_string())
    moved = p[(p["units"] > 0) & ((p["factor"] - 1).abs() > 0.05)]
    print(f"\n{len(moved)} (country, group, carrier) stocks re-scaled by more than 5 %; to zero {int((p['factor'] == 0).sum())}; "
          f"k between {k.min().min():.2f} and {k.max().max():.2f}")
    if a.write:
        _, written = write(a.case, a.year)
        print("-> " + ", ".join(str(x) for x in written))
    return 0


if __name__ == "__main__":
    sys.exit(main())
