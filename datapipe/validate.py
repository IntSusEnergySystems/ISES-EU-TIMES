"""Model vs statistics: final energy by sector, country and year, from a scenario's results (data/<scenario>/
flows.parquet and names.parquet, from the studio's fetch) and Eurostat's energy balances (data/sources/eurostat/
nrg_bal_c.parquet, from datapipe/eurostat.py) — the backcast check of docs/data/plan.md (sections 1 and 5).

    .venv/bin/python -m datapipe.validate <scenario> [--carriers] [--year 2019] [--out <file.csv>] [--md <file.md>]

The model's final energy of a sector is what the dashboard's system Sankey shows entering it (dashboard/sankey.py:
final_energy, by carrier, distribution steps not counted twice). Eurostat's is the final consumption (FC_*_E, energy use) of all
products (siec TOTAL), or with --carriers of the product groups of CARRIERS (the phase-1 gate: by sector, fuel and
country). Transport is FC_TRA_E plus international aviation and maritime bunkers (INTAVI, INTMARB), which the model's
transport demands include, without pipeline transport (FC_TRA_PIPE_E: the compressors' gas and electricity, about 80
PJ of gas in the EU-27), which the model does not represent (its pipelines' own use is a supply-side coefficient on
part of the gas; docs/data/phase1.md section 108: open, an exogenous demand for phase 2). Industry includes the fuel of its own heat plants and CHP autoproducers in proportion to
their heat (autoproducer_heat_fuel), as Eurostat counts the fuel for heat used on site. The biofuel blended into
oil products counts as Bioenergy (blended_bio), as in Eurostat, and the buildings' heat pumps' ambient heat as Ambient
heat (ambient_heat), which the Sankey has no carrier for. With --carriers, Eurostat's
industry is in the old balances' blast-furnace convention, as the model's (its iron and steel includes the blast
furnaces, the template being built on it; item B1 of the plan): since the 2019 methodology the furnaces' inputs are
transformation and energy-sector use, and FC_IND_E alone made the steel countries' industry coal look 2-4 times the
statistic (France 42 TWh against 10; 44 in the old convention). industry_old_convention takes datapipe.build.ind's
balance (B_101800, steel gases with Coal as below); ambient heat, which the old codes lack, stays from FC_IND_E.
Only the countries in both, and only the years in both (the model's periods), are compared; a milestone held to
another year's statistics (decision D12: 2025 on Eurostat's 2024 until 2025 is published,
datapipe.build.settings.CALIBRATION) is compared with that year's (the column stat_year), unless --own-years.
"""
import argparse
import sys
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
# balance items taken out of a sector's Eurostat total: what the model does not represent there (section 108)
WITHOUT = {"Transport": ["FC_TRA_PIPE_E"]}
SECTORS = {"Industry": ["FC_IND_E"], "Transport": ["FC_TRA_E", "INTAVI", "INTMARB"], "Residential": ["FC_OTH_HH_E"],
           "Commercial": ["FC_OTH_CP_E"], "Agriculture": ["FC_OTH_AF_E"]}
# the Sankey's final carriers -> Eurostat products (siec); hydrogen and synthetic fuels have none; the steel works'
# gases (blast furnace, coke oven) are Coal in the model's names, manufactured gases in Eurostat's
CARRIERS = {"Electricity": ["E7000"], "Heat": ["H8000"], "Natural gas": ["G3000"],
            "Coal": ["C0000X0350-0370", "C0350-0370", "P1000", "S2000"], "Oil products": ["O4000XBIO"],
            # bioenergy as its components: nrg_bal_c's aggregate BIOE does not close the sectors' TOTAL (Germany's
            # households 93.1 TWh against 74.8 of components, which close it exactly; docs/data/phase1.md section 65)
            "Bioenergy": ["R5110-5150_W6000RI", "R5160", "R5210B", "R5210P", "R5220B", "R5220P", "R5230B", "R5230P",
                          "R5290", "R5300", "W6210"],
            "Solar": ["RA410"], "Ambient heat": ["RA600"], "Geothermal": ["RA200"]}
# the liquid biofuels: the model blends them into the oil products the sectors burn (blended_bio moves their share
# back to Bioenergy), so the devices that burn them are the oil ones (docs/data/phase1.md section 97)
LIQUID_BIO = ["R5210B", "R5210P", "R5220B", "R5220P", "R5230B", "R5230P", "R5290"]
TJ_PER_TWH = 3600.0
PJ_PER_TWH = 3.6


def autoproducer_heat_fuel(f: pd.DataFrame) -> pd.DataFrame:
    """sector Industry, carrier, value (PJ): the fuel of industry's own heat plants and CHP autoproducers ("Power and
    heat" processes that burn industrial fuels, IND*), in proportion to the heat they make (process heat, the *HTH
    commodities, which the comparison leaves out as useful energy) over heat and electricity: Eurostat counts the
    fuel for heat used on site in industry's final consumption (only electricity and sold heat are transformation)"""
    fin = f[(f["io"] == "in") & (f["p_sector"] == "Power and heat")]
    plants = set(fin[fin["commodity"].str.upper().str.startswith("IND")]["process"])
    if not plants:
        return pd.DataFrame(columns=["sector", "carrier", "value"])
    out = f[(f["io"] == "out") & f["process"].isin(plants) & f["pj"].notna()]
    heat = out[out["c_carrier"].isin(["Process heat & services", "Heat"])].groupby("process")["pj"].sum()
    elc = out[out["c_carrier"] == "Electricity"].groupby("process")["pj"].sum()
    share = (heat / heat.add(elc, fill_value=0.0)).fillna(0.0)
    fuel = fin[fin["process"].isin(plants) & fin["pj"].notna()
               & ~fin["c_carrier"].isin(["Process heat & services", "Heat", "Electricity"])].copy()
    fuel["value"] = fuel["pj"] * fuel["process"].map(share).fillna(0.0)
    g = fuel.groupby("c_carrier")["value"].sum()
    return pd.DataFrame({"sector": "Industry", "carrier": g.index, "value": g.values})


def blended_bio(f: pd.DataFrame) -> pd.DataFrame:
    """sector, carrier, value (PJ): the biofuel in the blended fuels each sector burns (the Sankey's "Oil products"),
    moved to Bioenergy: the blenders' bio input over their output of each blend (their fossil input is in kt, without
    an energy content), times the sector's use of the blend; the same value negative on Oil products"""
    b = f[f["p_sector"] == "Fuel blending"]
    out = b[(b["io"] == "out") & (b["c_carrier"] == "Oil products")].groupby(["process", "commodity"])["pj"].sum()
    bio = b[(b["io"] == "in") & (b["c_carrier"] == "Bioenergy")].groupby("process")["pj"].sum()
    rows = []
    for c, g in out.groupby(level="commodity"):
        made = g.sum()
        share = sum(bio.get(p, 0.0) * v / out.xs(p, level="process").sum() for (p, _), v in g.items()) / made if made else 0
        use = f[(f["io"] == "in") & (f["commodity"] == c) & f["p_sector"].isin(SECTORS)].groupby("p_sector")["pj"].sum()
        for sector, v in use.items():
            rows += [(sector, "Bioenergy", v * share), (sector, "Oil products", -v * share)]
    return pd.DataFrame(rows, columns=["sector", "carrier", "value"])


def ambient_heat(f: pd.DataFrame) -> pd.DataFrame:
    """sector, carrier Ambient heat, value (PJ): what the buildings' electric heaters deliver beyond their electricity
    (heat pumps, explicit or in an efficiency above 1), as Eurostat counts the heat pumps' ambient heat (RA600) in final
    consumption; the electricity is shared between heating (space, water) and cooling outputs by output"""
    g = f[f["p_sector"].isin(["Residential", "Commercial"])]
    rows = []
    for (sector, p), x in g.groupby(["p_sector", "process"]):
        inp = x[x["io"] == "in"]
        if inp.empty or set(inp["c_carrier"]) != {"Electricity"}:
            continue
        outs = x[(x["io"] == "out") & (x["c_carrier"] == "Accounting")]
        heat = outs[outs["commodity"].str.upper().str.contains("SPHEAT|WATHEAT")]["pj"].sum()
        total = outs["pj"].sum()
        if heat > 0 and total > 0:
            amb = heat - inp["pj"].sum() * heat / total
            if amb > 0:
                rows.append((sector, "Ambient heat", amb))
    return pd.DataFrame(rows, columns=["sector", "carrier", "value"])


def model_final_energy(scenario: str, data: Path = ROOT / "data", carriers: bool = False) -> pd.DataFrame:
    """region, year, sector, (carrier,) model_twh: the system Sankey's flows into the end-use sectors
    (dashboard/sankey.py), so that distribution steps (grid electricity -> residential electricity) are not counted
    twice."""
    sys.path.insert(0, str(ROOT))
    from dashboard import sankey

    d = data / scenario
    names = pd.read_parquet(d / "names.parquet").set_index(["kind", "code"])
    flows = duckdb.sql(f"""SELECT region, period, process, commodity, io, sum(value) AS value
                           FROM read_parquet('{d / "flows.parquet"}') GROUP BY ALL""").df()
    rows = []
    for (region, period), g in flows.groupby(["region", "period"]):
        f = sankey.annotate(g.drop(columns="region"), names)
        fe = pd.concat([sankey.final_energy(f, all_regions=False), autoproducer_heat_fuel(f), blended_bio(f),
                        ambient_heat(f)], ignore_index=True)
        keys = ["sector", "carrier"] if carriers else ["sector"]
        for k, v in fe.groupby(keys)["value"].sum().items():
            rows.append((str(region).upper(), int(period), *((k,) if isinstance(k, str) else k), v / PJ_PER_TWH))
    return pd.DataFrame(rows, columns=["region", "year", *(["sector", "carrier"] if carriers else ["sector"]), "model_twh"])


OLD_CARRIER = {"4100": "Natural gas", "5200": "Heat", "6000": "Electricity", "5532": "Solar", "5550": "Geothermal",
               **{p: "Bioenergy" for p in ("5541", "5542", "55431", "5544", "5546", "5547", "5548", "5549")}}


def old_carrier(product: str) -> str | None:
    """the gate's carrier of an old balance product code (solid fuels and the steel works' gases: Coal)"""
    if product.startswith("2") or product.startswith("42"):
        return "Coal"
    if product.startswith("3"):
        return "Oil products"
    return OLD_CARRIER.get(product)


def held_years(own: bool = False) -> dict:
    """milestone -> the statistics' year it is compared with, where they differ (D12: {2025: 2024}); {} with own"""
    from datapipe.build.settings import CALIBRATION
    return {} if own else {m: s for m, s in CALIBRATION.items() if m != s}


def industry_old_convention(years, held: dict | None = None) -> pd.DataFrame:
    """region, year, sector Industry, carrier, Eurostat TWh in the old blast-furnace convention (ind.balance); a year
    of `held` takes its statistics' year's"""
    from datapipe.build.ind import balance
    rows = []
    for y in years:
        b = balance(int((held or {}).get(int(y), y))).xs("B_101800", level="indic")
        for (product, geo), v in b.items():
            c = old_carrier(str(product))
            if c:
                rows.append((geo, int(y), "Industry", c, v / TJ_PER_TWH))
    out = pd.DataFrame(rows, columns=["region", "year", "sector", "carrier", "eurostat_twh"])
    return out.groupby(["region", "year", "sector", "carrier"], as_index=False)["eurostat_twh"].sum()


def compare(scenario: str, data: Path = ROOT / "data", carriers: bool = False, held: dict | None = None) -> pd.DataFrame:
    """One row per region, year and sector (and 'All' for the five together), or per region, year, sector and carrier
    (--carriers): model and Eurostat TWh, ratio, and the statistics' year (`held`: milestone -> year, by default
    held_years(): 2025 on 2024)."""
    held = held_years() if held is None else held
    d = data / scenario
    eurostat = data / "sources" / "eurostat" / "nrg_bal_c.parquet"
    for f in (d / "flows.parquet", d / "names.parquet", eurostat):
        if not f.exists():
            sys.exit(f"missing {f} (fetch the scenario's results with the studio; datapipe.eurostat for Eurostat)")
    model = model_final_energy(scenario, data, carriers)
    codes = pd.DataFrame([(s, b, 1.0) for s, bs in SECTORS.items() for b in bs]
                         + [(s, b, -1.0) for s, bs in WITHOUT.items() for b in bs], columns=["sector", "nrg_bal", "sign"])
    products = pd.DataFrame([(c, p) for c, ps in CARRIERS.items() for p in ps] if carriers else [("", "TOTAL")],
                            columns=["carrier", "siec"])
    stat = duckdb.sql(f"""SELECT e.geo AS region, CAST(e.time AS INTEGER) AS year, k.sector, p.carrier,
                                 sum(e.value * k.sign) / {TJ_PER_TWH} AS eurostat_twh
                          FROM read_parquet('{eurostat}') e JOIN codes k USING (nrg_bal) JOIN products p USING (siec)
                          WHERE e.unit = 'TJ' AND e.value IS NOT NULL GROUP BY ALL""").df()
    if held:
        stat = pd.concat([stat[~stat["year"].isin(list(held))],
                          *[stat[stat["year"] == s].assign(year=m) for m, s in held.items()]], ignore_index=True)
    if carriers:
        keys = ["region", "year", "sector", "carrier"]
        old = industry_old_convention(sorted(set(model["year"]) & set(stat["year"])), held)
        replaced = (stat["sector"] == "Industry") & stat["carrier"].isin(set(old["carrier"]))
        stat = pd.concat([stat[~replaced], old], ignore_index=True)
        cmp = model.merge(stat, on=keys, how="outer").dropna(subset=["region"])
        cmp = cmp[cmp["region"].isin(set(model["region"]) & set(stat["region"]))
                  & cmp["year"].isin(set(model["year"]) & set(stat["year"]))].fillna({"model_twh": 0.0, "eurostat_twh": 0.0})
        cmp["ratio"] = cmp["model_twh"] / cmp["eurostat_twh"].where(cmp["eurostat_twh"] != 0)
        cmp["stat_year"] = cmp["year"].map(lambda y: held.get(int(y), int(y)))
        return cmp.sort_values(keys).reset_index(drop=True)
    cmp = model.merge(stat.drop(columns="carrier"), on=["region", "year", "sector"])
    total = cmp.groupby(["region", "year"], as_index=False)[["model_twh", "eurostat_twh"]].sum().assign(sector="All")
    out = pd.concat([cmp, total], ignore_index=True).sort_values(["region", "year", "sector"])
    out["ratio"] = out["model_twh"] / out["eurostat_twh"].where(out["eurostat_twh"] != 0)
    out["stat_year"] = out["year"].map(lambda y: held.get(int(y), int(y)))
    return out.reset_index(drop=True)


def summary(rel: pd.DataFrame) -> str:
    """Markdown: the countries together, by sector (rows) and year (columns), 'model / Eurostat' TWh."""
    df = rel
    tot = df.groupby(["year", "sector"])[["model_twh", "eurostat_twh"]].sum().reset_index()
    years = sorted(tot["year"].unique())
    order = list(SECTORS) + ["All"]
    lines = ["| TWh, model / Eurostat | " + " | ".join(str(y) for y in years) + " |",
             "|---|" + "--:|" * len(years)]
    for s in order:
        cells = []
        for y in years:
            r = tot[(tot["year"] == y) & (tot["sector"] == s)]
            cells.append(f"{r['model_twh'].iloc[0]:,.0f} / {r['eurostat_twh'].iloc[0]:,.0f}" if len(r) else "–")
        lines.append(f"| {s} | " + " | ".join(cells) + " |")
    n = df["region"].nunique()
    lines.append(f"\n{n} countries in both; definitions not aligned yet (plan item B1).")
    return "\n".join(lines)


def carrier_summary(rel: pd.DataFrame, tol: float = 0.05) -> str:
    """Markdown: by sector and carrier, the countries together (model / Eurostat TWh) and how many (country, sector,
    carrier) cells above 1 TWh are within `tol`"""
    t = rel.groupby(["sector", "carrier"])[["model_twh", "eurostat_twh"]].sum()
    big = rel[rel[["model_twh", "eurostat_twh"]].max(axis=1) > 1.0]
    ok = big[(big["model_twh"] - big["eurostat_twh"]).abs() <= tol * big["eurostat_twh"]]
    lines = ["| sector | carrier | model TWh | Eurostat TWh | ratio |", "|---|---|--:|--:|--:|"]
    for (s, c), r in t.iterrows():
        ratio = r["model_twh"] / r["eurostat_twh"] if r["eurostat_twh"] else float("nan")
        lines.append(f"| {s} | {c} | {r['model_twh']:,.0f} | {r['eurostat_twh']:,.0f} | {ratio:.2f} |")
    lines.append(f"\n{len(ok)} of {len(big)} (country, sector, carrier) cells above 1 TWh within {tol:.0%}; "
                 f"{rel['region'].nunique()} countries.")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("scenario")
    ap.add_argument("--carriers", action="store_true", help="by sector and carrier (the phase-1 gate)")
    ap.add_argument("--year", type=int, help="this year only (with --carriers: the gap table)")
    ap.add_argument("--out", help="CSV of all rows (region, year, sector)")
    ap.add_argument("--md", help="Markdown summary (printed if not given)")
    ap.add_argument("--own-years", action="store_true", help="each milestone against its own year's statistics only "
                    "(default: as datapipe.build.settings.CALIBRATION, 2025 against 2024)")
    a = ap.parse_args(argv)
    rel = compare(a.scenario, carriers=a.carriers, held=held_years(a.own_years))
    if a.year:
        rel = rel[rel["year"] == a.year]
    if a.carriers:
        if a.out:
            Path(a.out).parent.mkdir(parents=True, exist_ok=True)
            rel.to_csv(a.out, index=False)
        print(carrier_summary(rel))
        return
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        rel.to_csv(a.out, index=False)
    text = summary(rel)
    if a.md:
        Path(a.md).parent.mkdir(parents=True, exist_ok=True)
        Path(a.md).write_text(f"# Final energy, {a.scenario} vs Eurostat\n\n{text}\n")
    else:
        print(text)


if __name__ == "__main__":
    main()
