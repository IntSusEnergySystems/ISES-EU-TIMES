"""Key numbers of each converted case (data/<case>/), as a Markdown table for the README. Thrown away: surplus of the
balances of the energy commodities other than renewable resources (EQ_Combal). Energy in TWh (the model's PJ / 3.6,
studio.units).

    .venv/bin/python scripts/summary.py
"""
import sys
from pathlib import Path

import duckdb

DATA = Path(__file__).resolve().parents[1] / "data"
sys.path.insert(0, str(DATA.parent / "dashboard"))
import data as D      # noqa: E402
import sankey as S    # noqa: E402
from studio import units  # noqa: E402

TWH = lambda pj: units.from_model(pj, "TWh")


def one(case: str) -> dict:
    r = f"read_parquet('{DATA / case / 'results.parquet'}')"
    f = f"read_parquet('{DATA / case / 'flows.parquet'}')"
    q = lambda sql: duckdb.sql(sql).fetchone()[0] or 0.0
    out = {"case": case,
           "objective": q(f"SELECT sum(value) FROM {r} WHERE attribute='ObjZ'"),
           "penalty": q(f"SELECT sum(value) FROM {r} WHERE attribute='Cost_NPV' AND process='IMPDUCZ'")}
    for y in (2020, 2030, 2050):
        out[f"co2_{y}"] = q(f"SELECT sum(value)/1000 FROM {r} WHERE attribute='VAR_Comnet' AND commodity='TOTCO2' AND period='{y}'")
    fl = D.q(f"SELECT period, process, commodity, io, sum(value) AS value FROM {f} WHERE period IN (2020, 2050) GROUP BY ALL")
    fl = S.annotate(fl, D.names(case))
    n = D.names(case).loc["commodity"]
    u = D.q(f"SELECT commodity, period, sum(value) AS v FROM {r} WHERE attribute='EQ_Combal' AND period IN ('2030', '2050') GROUP BY ALL")
    u["pj"] = u.v.clip(lower=0) * u.commodity.map(n.pj_per_unit)
    u = u[~u.commodity.map(n.carrier).isin(S.NON_ENERGY | S.RENEWABLE)]
    for y in ("2030", "2050"):
        out[f"unused_{y}"] = TWH(u[u.period == y].pj.sum())
    for y in (2020, 2050):
        g = fl[(fl.period == y) & (fl.p_sector == "Power and heat") & (fl.io == "out") & (fl.c_carrier == "Electricity")]
        out[f"elc_{y}"] = TWH(g.value.sum())
        out[f"fin_{y}"] = TWH(S.final_energy(fl[fl.period == y], True).value.sum())
    return out


def main():
    rows = [one(c) for c in D.result_cases()]
    print("| Case | Objective (MEUR) | of which UC penalty | CO2 2020 / 2030 / 2050 (Mt) | Electricity 2020 / 2050 (TWh) "
          "| Final energy 2020 / 2050 (TWh) | Thrown away 2030 / 2050 (TWh) |")
    print("|---|--:|--:|--:|--:|--:|--:|")
    for o in rows:
        print(f"| {o['case']} | {o['objective']:,.0f} | {o['penalty']:,.0f} | {o['co2_2020']:,.0f} / {o['co2_2030']:,.0f} / {o['co2_2050']:,.0f} "
              f"| {o['elc_2020']:,.0f} / {o['elc_2050']:,.0f} | {o['fin_2020']:,.0f} / {o['fin_2050']:,.0f} "
              f"| {o['unused_2030']:,.0f} / {o['unused_2050']:,.0f} |")


if __name__ == "__main__":
    main()
