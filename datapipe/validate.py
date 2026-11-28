"""Model vs statistics: final energy by sector, country and year, from a scenario's results (data/<scenario>/
flows.parquet and names.parquet, from the studio's fetch) and Eurostat's energy balances (data/sources/eurostat/
nrg_bal_c.parquet, from datapipe/eurostat.py) — the backcast check of docs/data/plan.md (sections 1 and 5).

    .venv/bin/python -m datapipe.validate <scenario> [--out <file.csv>] [--md <file.md>]

The model's final energy of a sector is what the dashboard's system Sankey shows entering it (dashboard/sankey.py:
final_energy, by carrier, distribution steps not counted twice). Eurostat's is the final consumption (FC_*_E, energy use) of all
products (siec TOTAL). The definitions are not aligned yet (item B1 of the plan): the model's transport includes the
international aviation and navigation bunkers, its industry the blast furnaces' and own-production flows its own way.
Only the countries in both, and only the years in both (the model's periods), are compared.
"""
import argparse
import sys
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SECTORS = {"Industry": "FC_IND_E", "Transport": "FC_TRA_E", "Residential": "FC_OTH_HH_E",
           "Commercial": "FC_OTH_CP_E", "Agriculture": "FC_OTH_AF_E"}
TJ_PER_TWH = 3600.0
PJ_PER_TWH = 3.6


def model_final_energy(scenario: str, data: Path = ROOT / "data") -> pd.DataFrame:
    """region, year, sector, model_twh: the system Sankey's flows into the end-use sectors (dashboard/sankey.py),
    so that distribution steps (grid electricity -> residential electricity) are not counted twice."""
    sys.path.insert(0, str(ROOT))
    from dashboard import sankey

    d = data / scenario
    names = pd.read_parquet(d / "names.parquet").set_index(["kind", "code"])
    flows = duckdb.sql(f"""SELECT region, period, process, commodity, io, sum(value) AS value
                           FROM read_parquet('{d / "flows.parquet"}') GROUP BY ALL""").df()
    rows = []
    for (region, period), g in flows.groupby(["region", "period"]):
        fe = sankey.final_energy(sankey.annotate(g.drop(columns="region"), names), all_regions=False)
        for sector, v in fe.groupby("sector")["value"].sum().items():
            rows.append((region, int(period), sector, v / PJ_PER_TWH))
    return pd.DataFrame(rows, columns=["region", "year", "sector", "model_twh"])


def compare(scenario: str, data: Path = ROOT / "data") -> pd.DataFrame:
    """One row per region, year and sector (and 'All' for the five together): model and Eurostat TWh, ratio."""
    d = data / scenario
    eurostat = data / "sources" / "eurostat" / "nrg_bal_c.parquet"
    for f in (d / "flows.parquet", d / "names.parquet", eurostat):
        if not f.exists():
            sys.exit(f"missing {f} (fetch the scenario's results with the studio; datapipe.eurostat for Eurostat)")
    model = model_final_energy(scenario, data)
    codes = pd.DataFrame(list(SECTORS.items()), columns=["sector", "nrg_bal"])
    stat = duckdb.sql(f"""SELECT e.geo AS region, CAST(e.time AS INTEGER) AS year, k.sector,
                                 e.value / {TJ_PER_TWH} AS eurostat_twh
                          FROM read_parquet('{eurostat}') e JOIN codes k USING (nrg_bal)
                          WHERE e.siec = 'TOTAL' AND e.unit = 'TJ' AND e.value IS NOT NULL""").df()
    cmp = model.merge(stat, on=["region", "year", "sector"])
    total = cmp.groupby(["region", "year"], as_index=False)[["model_twh", "eurostat_twh"]].sum().assign(sector="All")
    out = pd.concat([cmp, total], ignore_index=True).sort_values(["region", "year", "sector"])
    out["ratio"] = out["model_twh"] / out["eurostat_twh"].where(out["eurostat_twh"] != 0)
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


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("scenario")
    ap.add_argument("--out", help="CSV of all rows (region, year, sector)")
    ap.add_argument("--md", help="Markdown summary (printed if not given)")
    a = ap.parse_args(argv)
    rel = compare(a.scenario)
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
