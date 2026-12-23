"""What a solved case leans on, from its results (data/<case>/results.parquet, the studio's fetch and dd2parquet): the
reading of each v5 solve (docs/data/phase1.md sections 12-18) in one report.

1. the dummy imports (IMPNRGZ, IMPMATZ, IMPDEMZ: energy, materials, demands) by commodity, and their cost;
2. the UC slack (IMPDUCZ: `<UC>-`, `<UC>_`) by user constraint;
3. new capacity in the first period (the base year should be its stocks);
4. energy produced and not used (a commodity balance's slack: forced or free production dumped), and, by the flows,
   what is produced above what is consumed where the row shows no slack (the networks' losses, or fuel made and not
   burnt to meet a floor: section 138); in the first period and in the calibration years after it;
5. the objective.

    .venv/bin/python -m datapipe.diagnose <case> [--md <file.md>]
"""
import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DUMMIES = {"IMPNRGZ": "energy", "IMPMATZ": "materials", "IMPDEMZ": "demand"}


def load(case: str, data: Path = ROOT / "data") -> pd.DataFrame:
    r = pd.read_parquet(data / case / "results.parquet")
    for c in r.columns[:-1]:
        r[c] = r[c].astype(str)
    r["region"] = r["region"].str.upper()          # Malta's code is shown as the unit "Mt" by the names table
    return r


def _span(s: pd.Series) -> str:
    v = sorted(set(s))
    return ",".join(v) if len(v) <= 4 else f"{v[0]}..{v[-1]} ({len(v)})"


def dummies(r: pd.DataFrame) -> pd.DataFrame:
    x = r[(r["attribute"] == "VAR_FOut") & r["process"].isin(list(DUMMIES)) & (r["value"] > 1e-6)]
    g = x.groupby(["process", "commodity"]).agg(total=("value", "sum"), regions=("region", _span),
                                                periods=("period", _span))
    return g.sort_values("total", ascending=False).reset_index()


def uc_slack(r: pd.DataFrame) -> pd.DataFrame:
    x = r[(r["attribute"] == "VAR_FOut") & (r["process"] == "IMPDUCZ") & (r["value"] > 1e-6)].copy()
    x["uc"] = x["commodity"].str.rstrip("-_")
    x["side"] = x["commodity"].str[-1].map({"-": "-", "_": "+"})
    g = x.groupby(["uc", "side"]).agg(total=("value", "sum"), regions=("region", _span), periods=("period", _span))
    return g.sort_values("total", ascending=False).reset_index()


def first_period(r: pd.DataFrame) -> str:
    years = sorted(int(p) for p in r["period"].unique() if p.isdigit() and 1900 < int(p) < 2200)
    return str(years[0])


def base_year_investments(r: pd.DataFrame) -> pd.DataFrame:
    t = first_period(r)
    x = r[(r["attribute"] == "VAR_Ncap") & (r["period"] == t) & (r["value"] > 1e-6)
          & ~r["process"].str.startswith(("IMP", "EXP"))]
    group = x["process"].str.split("_").str[:2].str.join("_").str[:10]      # C_ES-SH, TRA_CAR, ELE_CONV...
    g = x.groupby(group).agg(processes=("process", "nunique"),
                                                                 capacity=("value", "sum"), regions=("region", _span))
    return g.sort_values("processes", ascending=False).reset_index().rename(columns={"process": "prefix"})


def dumped(r: pd.DataFrame, names: pd.DataFrame | None = None, threshold: float = 1.0, period: str | None = None
           ) -> pd.DataFrame:
    """commodity balances of `period` (the first by default) with a slack above `threshold` (production above use), energy
    only when the names table tells the units"""
    t = period or first_period(r)
    x = r[(r["attribute"] == "EQ_Combal") & (r["period"] == t) & (r["value"] > threshold)]
    if names is not None:
        energy = set(names[(names["kind"] == "commodity") & names["pj_per_unit"].notna()]["code"])
        x = x[x["commodity"].isin(energy)]
    g = x.groupby("commodity").agg(total=("value", "sum"), regions=("region", _span))
    return g.sort_values("total", ascending=False).reset_index()


def unburnt(r: pd.DataFrame, names: pd.DataFrame | None = None, threshold: float = 1.0, period: str | None = None
            ) -> pd.DataFrame:
    """commodities of `period` whose production (VAR_FOut) exceeds their consumption (VAR_FIn) by more than `threshold`
    while their balance row reads no slack: the networks' losses (electricity, heat, gas grids: a distribution
    efficiency TIMES-OS does not book as a consumption), or fuel made and not burnt (INDHFO in the sixty-second BAU, its
    floor met by discarding it); energy only when the names table tells the units"""
    t = period or first_period(r)
    x = r[r["attribute"].isin(["EQ_Combal", "VAR_FOut", "VAR_FIn"]) & (r["period"] == t)]
    if names is not None:
        energy = set(names[(names["kind"] == "commodity") & names["pj_per_unit"].notna()]["code"])
        x = x[x["commodity"].isin(energy)]
    v = x.groupby(["region", "commodity", "attribute"])["value"].sum().unstack("attribute").reindex(
        columns=["EQ_Combal", "VAR_FOut", "VAR_FIn"]).fillna(0.0)
    v = v[v["VAR_FOut"].gt(0) & v["VAR_FIn"].gt(0) & (v["EQ_Combal"] <= threshold)]
    v = v[(v["VAR_FOut"] - v["VAR_FIn"]) > threshold].reset_index()
    v["value"] = v["VAR_FOut"] - v["VAR_FIn"]
    g = v.groupby("commodity").agg(total=("value", "sum"), regions=("region", _span))
    return g.sort_values("total", ascending=False).reset_index()


def costs(r: pd.DataFrame) -> dict:
    npv = r[r["attribute"] == "Cost_NPV"]
    out = {p: float(npv[npv["process"] == p]["value"].sum()) for p in [*DUMMIES, "IMPDUCZ"]}
    obj = r[r["attribute"] == "ObjZ"]["value"]
    out["objective"] = float(obj.sum()) if len(obj) else float(npv["value"].sum())
    return out


def later_periods(r: pd.DataFrame) -> list[str]:
    """the calibration years after the base year that the case has (D12: 2023, 2025)"""
    from datapipe.build.settings import MILESTONES
    years = sorted(int(p) for p in r["period"].unique() if p.isdigit() and 1900 < int(p) < 2200)
    return [str(y) for y in years[1:] if y in MILESTONES[:3]]


def report(case: str, data: Path = ROOT / "data", top: int = 25) -> str:
    r = load(case, data)
    names_path = data / case / "names.parquet"
    names = pd.read_parquet(names_path) if names_path.exists() else None
    c = costs(r)
    md = lambda df: df.head(top).to_markdown(index=False, floatfmt=",.1f") if len(df) else "none"
    parts = [f"# {case}: what the solution leans on", "",
             f"Objective {c['objective']:,.0f}; discounted cost of the dummies: "
             + ", ".join(f"{p} {c[p]:,.0f}" for p in [*DUMMIES, "IMPDUCZ"]), "",
             "## Dummy imports", "", md(dummies(r)), "",
             "## UC slack (IMPDUCZ)", "", md(uc_slack(r)), "",
             f"## New capacity in the first period ({first_period(r)})", "", md(base_year_investments(r)), "",
             f"## Energy produced and not used in {first_period(r)}", "", md(dumped(r, names)), ""]
    # (section 138) the calibration years' floors: energy produced and thrown away there is a floor met by dumping
    for t in [first_period(r), *later_periods(r)]:
        parts += [f"## Produced above consumed in {t}, by the flows (the balance rows do not show it: the networks' "
                  "losses, or fuel made and not burnt)", "", md(unburnt(r, names, period=t).head(12)), ""]
    for t in later_periods(r):
        parts += [f"## Energy produced and not used in {t}", "", md(dumped(r, names, period=t).head(12)), ""]
    return "\n".join(parts)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("case")
    ap.add_argument("--md")
    a = ap.parse_args(argv)
    text = report(a.case)
    if a.md:
        Path(a.md).parent.mkdir(parents=True, exist_ok=True)
        Path(a.md).write_text(text)
    print(text)


if __name__ == "__main__":
    sys.exit(main())
