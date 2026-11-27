"""Right-hand sides of the user constraints (UC) that a solution violates, relaxed to what that solution reached, so
that the case solves without using the UC slack IMPDUCZ (no penalty in the objective).

    .venv/bin/python scripts/uc_relaxation.py <case> <bounds.csv> <out.csv> [<previous out.csv> [<extra.csv>]]

<case>        a solved case in data/ (its results give the slack used: VAR_FOut of IMPDUCZ, commodities <UC>_ and <UC>-)
<bounds.csv>  the bounds of the UC variables of that run (VAR_UCRT, VAR_UCRTS of solution.db3: the right-hand sides
              TIMES-OS applied, after interpolation), for the violated UCs; written on nic6 by scripts/uc_bounds_db3.py
<out.csv>     for every (region, UC) with a violation: its whole series, period by period (and timeslice by timeslice),
              with the violated periods relaxed: lower bound - 1.01 * slack - 0.001 for <UC>_, upper bound + the same
              for <UC>-. An equality (FX) that is relaxed becomes a range between the old value and the relaxed one.

The slack is an annual flow; in a UC at a timeslice level it counts with the timeslice's share of the year (G_YRFR),
which is the relaxation used there. make_corrected_case.py --relax <out.csv> writes the series in place of the
original ones (with interpolation option -1: no inter-/extrapolation, the values are those of each period).
<previous out.csv>: a second pass, from a case built with that list: the series of the (region, UC) pairs violated
again replace theirs (they start from the bounds already relaxed), the others are kept ("" for none).
<extra.csv>: more relaxation (uc, side, region, period, v), added to the slack: for a UC whose shortfall the model
covers with a dummy import of the same cost instead (geothermal, scripts/corrections/README in section 4.4).
"""
import sys
from pathlib import Path

import duckdb
import pandas as pd

DATA = Path(__file__).resolve().parents[1] / "data"
INF = 1e299


def main(case: str, bounds_csv: str, out: str, previous: str = "", extra: str = ""):
    d = DATA / case
    viol = duckdb.sql(f"""SELECT left(commodity, length(commodity) - 1) uc, right(commodity, 1) side, region, period,
                                 sum(value) v
                          FROM read_parquet('{d / 'results.parquet'}')
                          WHERE attribute = 'VAR_FOut' AND process = 'IMPDUCZ' GROUP BY ALL HAVING sum(value) > 1e-6""").df()
    if extra:
        viol = pd.concat([viol, pd.read_csv(extra, dtype={"period": str})], ignore_index=True)
    frac = duckdb.sql(f"""SELECT upper(d1) R, upper(d2) S, last(value ORDER BY seq) f FROM read_parquet('{d / 'inputs_params.parquet'}')
                          WHERE param = 'G_YRFR' GROUP BY ALL""").df().set_index(["R", "S"]).f
    b = pd.read_csv(bounds_csv, dtype={"period": str, "timeslice": str})
    viol["UC"], viol["R"] = viol.uc.str.upper(), viol.region.str.upper()
    b["UC"], b["R"] = b.uc.str.upper(), b.region.str.upper()
    # the DD spelling of each name (solution.db3 has GAMS's upper case)
    ucname = viol.drop_duplicates("UC").set_index("UC").uc
    rname = viol.drop_duplicates("R").set_index("R").region
    pairs = set(zip(viol.UC, viol.R))
    b = b[[k in pairs for k in zip(b.UC, b.R)]].copy()
    v = viol.pivot_table(index=["UC", "R", "period"], columns="side", values="v", aggfunc="sum", fill_value=0.0)
    v = v.reindex(columns=["_", "-"], fill_value=0.0)
    b = b.merge(v.reset_index(), on=["UC", "R", "period"], how="left").fillna({"_": 0.0, "-": 0.0})
    ts = b.timeslice.fillna("ANNUAL").str.upper()
    share = [1.0 if s == "ANNUAL" else float(frac.get((r, s), 1.0)) for r, s in zip(b.R, ts)]
    up_relax = (b["_"] * share) * 1.01 + 0.001 * (b["_"] > 0)
    dn_relax = (b["-"] * share) * 1.01 + 0.001 * (b["-"] > 0)
    rows = []
    for r, ur, dr in zip(b.itertuples(index=False), up_relax, dn_relax):
        lo, hi = r.lower, r.upper
        key = (r.table, rname[r.R], ucname[r.UC], r.period, "" if pd.isna(r.timeslice) else r.timeslice)
        if lo <= -INF and hi >= INF:
            rows.append(key + ("N", 0.0))
            continue
        if lo == hi and ur == 0 and dr == 0:
            rows.append(key + ("FX", lo))
            continue
        if lo > -INF:
            rows.append(key + ("LO", lo - ur))
        if hi < INF:
            rows.append(key + ("UP", hi + dr))
    res = pd.DataFrame(rows, columns=["table", "region", "uc", "period", "timeslice", "bd", "value"])
    if previous:
        prev = pd.read_csv(previous, dtype={"period": str, "timeslice": str}, keep_default_na=False)
        again = set(zip(res.table, res.region.str.upper(), res.uc.str.upper()))
        keep = [k not in again for k in zip(prev.table, prev.region.str.upper(), prev.uc.str.upper())]
        res = pd.concat([prev[keep], res.fillna({"timeslice": ""})], ignore_index=True)
        print(f"merged with {previous}: {sum(keep)} right-hand sides kept from it")
    res.to_csv(out, index=False)
    n = (up_relax > 0).sum() + (dn_relax > 0).sum()
    print(f"{len(pairs)} (UC, region) pairs, {len(res)} right-hand sides written, {n} of them relaxed -> {out}")


if __name__ == "__main__":
    main(*sys.argv[1:6])
