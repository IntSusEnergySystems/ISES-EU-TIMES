"""The model's industry against Eurostat's by subsector: where the base year's gap is (the scope of the IND port,
decision D11; docs/data/phase1.md sections 49, 78, 83 and 138).

For one solved case (data/<case>/flows.parquet and names.parquet) and one year (the base year by default), the fuels
the industry's processes take in (the Sankey's carriers, as datapipe.validate counts them) by country and subsector —
the branch in the process's name: IIS steel, IAL, ICU and INF non-ferrous metals, ICH, IAM and ICL chemicals, INM,
ICM, ILM and IGH non-metallic minerals, IPP paper, IOI the other industries; the "Industry (general)" processes (the
fuel techs INDGAS, INDHFO ...: they pass the fuels on) are left out — against Eurostat's final consumption of the
subsector in the old balances' convention (datapipe.build.ind.balance: B_101805 iron and steel, B_101810 non-ferrous
metals, B_101815 chemicals, B_101820 non-metallic minerals, B_101840 paper, the other branches together; the carriers as
the gate's old ones: datapipe.validate.old_carrier). The heat the subsectors buy (Eurostat's 5200) arrives in the model
through steam commodities and is not compared.

    .venv/bin/python -m datapipe.industry_gap <case> [--year 2019] [--out <file.csv>]
"""
import argparse
import sys
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PJ_PER_TJ = 1.0 / 1000
BRANCH = {"IIS": ("steel", "B_101805"), "IAL": ("nonferrous", "B_101810"), "ICU": ("nonferrous", "B_101810"),
          "INF": ("nonferrous", "B_101810"), "ICH": ("chemicals", "B_101815"), "IAM": ("chemicals", "B_101815"),
          "ICL": ("chemicals", "B_101815"), "INM": ("minerals", "B_101820"), "ICM": ("minerals", "B_101820"),
          "ILM": ("minerals", "B_101820"), "IGH": ("minerals", "B_101820"), "IPP": ("paper", "B_101840")}
OTHERS = ("B_101825", "B_101830", "B_101835", "B_101846", "B_101847", "B_101851", "B_101852", "B_101853")


def model_use(case: str, year: int = 2019, data: Path = ROOT / "data", processes: bool = False) -> pd.DataFrame:
    """region, subsector, carrier, model (PJ): the fuels the industry's branches take in; by process too with
    `processes` (datapipe.build.ind_stock separates the existing single-fuel units from the other processes)"""
    sys.path.insert(0, str(ROOT))
    from dashboard import sankey

    d = data / case
    names = pd.read_parquet(d / "names.parquet").set_index(["kind", "code"])
    flows = duckdb.sql(f"SELECT region, process, commodity, io, sum(value) AS value FROM read_parquet('{d / 'flows.parquet'}') "
                       f"WHERE period = {year} GROUP BY ALL").df()
    rows = []
    for region, g in flows.groupby("region"):
        f = sankey.annotate(g.drop(columns="region"), names)
        f = f[(f["io"] == "in") & (f["p_sector"] == "Industry") & f["c_carrier"].notna() & ~f["process"].str.startswith("IND")]
        f = f[~f["c_carrier"].isin(["Process heat & services", "Heat"])]
        for (proc, carrier), v in f.groupby(["process", "c_carrier"])["pj"].sum().items():
            rows.append((str(region).upper(), BRANCH.get(proc[:3].upper(), ("other",))[0], carrier, proc.upper(), float(v)))
    cols = ["region", "subsector", "carrier", "process"]
    m = pd.DataFrame(rows, columns=[*cols, "model"])
    return m.groupby(cols if processes else cols[:3], as_index=False)["model"].sum()


def eurostat_use(year: int = 2019) -> pd.DataFrame:
    """region, subsector, carrier, eurostat (PJ): Eurostat's final consumption of the branch, old convention"""
    from datapipe.build.ind import balance
    from datapipe.validate import old_carrier

    by_indic = {indic: sub for sub, indic in BRANCH.values()}
    b2 = balance(year)
    out = []
    for indic in [*by_indic, *OTHERS]:
        if indic not in b2.index.get_level_values("indic"):
            continue
        x = b2.xs(indic, level="indic")
        for (product, geo), v in x.items():
            carrier = old_carrier(str(product))
            if carrier in (None, "Heat"):
                continue
            out.append((geo, by_indic.get(indic, "other"), carrier, float(v) * PJ_PER_TJ))
    e = pd.DataFrame(out, columns=["region", "subsector", "carrier", "eurostat"])
    return e.groupby(["region", "subsector", "carrier"], as_index=False)["eurostat"].sum()


def gap(case: str, year: int = 2019, data: Path = ROOT / "data") -> pd.DataFrame:
    """region, subsector, carrier, model, eurostat, ratio"""
    m, e = model_use(case, year, data), eurostat_use(year)
    g = m.merge(e, on=["region", "subsector", "carrier"], how="outer").fillna(0.0)
    g = g[g.region.isin(set(m.region) & set(e.region))]
    g["ratio"] = g["model"] / g["eurostat"].where(g["eurostat"] != 0)
    return g.sort_values(["subsector", "carrier", "region"]).reset_index(drop=True)


def summary(g: pd.DataFrame, regions=None) -> str:
    t = (g if regions is None else g[g.region.isin(regions)]).groupby(["subsector", "carrier"])[["model", "eurostat"]].sum()
    t["ratio"] = (t["model"] / t["eurostat"].where(t["eurostat"] > 0)).round(2)
    t["gap"] = (t["model"] - t["eurostat"]).round(0)
    return t[t.eurostat > 5].round(0).to_string()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("case")
    ap.add_argument("--year", type=int, default=2019)
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    g = gap(a.case, a.year)
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        g.to_csv(a.out, index=False)
    print(f"{a.case}, {a.year}: the industry's fuels by subsector, all regions together (PJ, model / Eurostat)")
    print(summary(g))


if __name__ == "__main__":
    main()
