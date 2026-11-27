"""Existing capacities (PRC_RESID) to scale up so that the base-year demands are met without Veda's dummy imports
(IMPNRGZ, IMPDEMZ, IMPMATZ): for each base-year (region, period, commodity) that a dummy tops up, the producers of
the commodity that are at their capacity limit and have an existing stock share the shortfall, in proportion to
what they produce; each stock is scaled by the largest factor its periods need (x 1.01). When no producer is at its
limit, the shortfall of an energy or material goes up the chain (two steps at most): to the inputs of the producers
that are short (every producer of the input at its limit, or a shadow price at least half that of the commodity), in
proportion to what the producers use of them. A demand is not traced up its chain: see <demand.csv>.

    .venv/bin/python scripts/dummy_relaxation.py --downstream <case> <demand.csv>

the last pass: for every dummy import left (all periods, but the energy services of buildings only in the base
years), the final demands it serves, followed down its consumers (output per input), are lowered by what it carries
(x 1.01), so that what the region's system cannot supply is not demanded; merged into <demand.csv> as above. A cut
through a chain is made only when it is at most 30 % of the demand: a larger one means that a small input missing
blocks a whole demand process (fixed input shares), a missing supply route rather than too much demand. The
building demands (floor area, dwellings) are not lowered: the existing stock is used at a fixed rate.

    .venv/bin/python scripts/dummy_relaxation.py --pairs <case> <pairs.txt>

writes the input of scripts/binding_db3.py: the dummy-supplied commodities, their producers, the inputs of those and
their producers (two steps), and the other producers of what their consumers make, as REGION,NAME.

    .venv/bin/python scripts/dummy_relaxation.py <case> <binding.csv> <out.csv> [<previous out.csv> [<demand.csv>]]

<case>         a solved case in data/ (results: the dummy imports, the flows, VAR_Cap, VAR_Ncap)
<binding.csv>  the binding rows of the producers of those commodities in that run (scripts/binding_db3.py on nic6,
               pairs REGION,NAME: the dummy-supplied commodities and their producers)
<out.csv>      region, process, factor (the scaling of the whole PRC_RESID series of the process); the dummies
               this cannot explain (no producer at its limit, no existing stock) are printed
<previous>     a second pass, from a case built with that list: the factors multiply ("" for none)
<demand.csv>   the base-year demands (IMPDEMZ) that no existing capacity explains (the shortfall is further up the
               chain: an input of the plants is short, or there is no plant): region, year, commodity, value, the
               demand (COM_PROJ) lowered to what the model produces (by 1.01 x the dummy import); it is merged
               with the file of the same name if there is one (the rows of the same demand are replaced)
"""
import re
import sys
from pathlib import Path

import duckdb
import pandas as pd

DATA = Path(__file__).resolve().parents[1] / "data"
DUMMIES = "('IMPNRGZ','IMPDEMZ','IMPMATZ')"
LAST_BASE = 2016


def main(case: str, binding: str, out: str, previous: str = "", demand: str = ""):
    d = DATA / case
    R, P = f"read_parquet('{d / 'results.parquet'}')", f"read_parquet('{d / 'inputs_params.parquet'}')"
    con = duckdb.connect()
    con.sql(f"""CREATE TABLE b AS SELECT "table" tb, d0 R, d1, d2, d3, "level"::DOUBLE lv, marginal::DOUBLE m,
                "upper"::DOUBLE up FROM read_csv('{binding}', all_varchar=true)""")
    # capacity limits of a process in a period (activity or flow against capacity), any vintage
    con.sql("""CREATE TABLE lim AS SELECT DISTINCT R, d2 T, d3 P FROM b WHERE tb IN ('EQL_CAPACT','EQL_CAFLAC','EQL_CAPFLO')""")
    # the shadow price of each commodity balance (the largest over its timeslices)
    price = {(r, t, c): m for r, t, c, m in con.sql("""SELECT R, d1, d2, max(abs(m)) FROM b WHERE tb IN ('EQE_COMBAL', 'EQG_COMBAL')
                                                         GROUP BY ALL""").fetchall()}
    con.sql(f"""CREATE TABLE dm AS SELECT upper(region) R, period T, upper(commodity) C, any_value(region) region,
                any_value(commodity) commodity, any_value(process) dummy, sum(value) v FROM {R}
                WHERE attribute = 'VAR_FOut' AND process IN {DUMMIES} AND value > 1e-6 AND period::INT <= {LAST_BASE} GROUP BY ALL""")
    con.sql(f"""CREATE TABLE fo AS SELECT upper(region) R, period T, upper(commodity) C, upper(process) P, process prc,
                sum(value) pout FROM {R} WHERE attribute = 'VAR_FOut' AND process NOT IN {DUMMIES} GROUP BY ALL""")
    con.sql(f"""CREATE TABLE res AS SELECT DISTINCT upper(d1) R, upper(d3) P FROM {P} WHERE param = 'PRC_RESID' AND value > 0""")
    # the existing share of the capacity of a period: VAR_Cap less the capacity built since the first period
    con.sql(f"""CREATE TABLE cap AS WITH c AS (SELECT upper(region) R, period T, upper(process) P, sum(value) cap FROM {R}
                    WHERE attribute = 'VAR_Cap' GROUP BY ALL),
                n AS (SELECT upper(region) R, vintage V, upper(process) P, sum(value) ncap FROM {R} WHERE attribute = 'VAR_Ncap' GROUP BY ALL)
                SELECT c.R, c.T, c.P, c.cap, coalesce(sum(n.ncap), 0) AS newcap FROM c LEFT JOIN n ON n.R = c.R AND n.P = c.P AND n.V <= c.T
                GROUP BY ALL""")
    con.sql(f"""CREATE TABLE fi AS SELECT upper(region) R, period T, upper(process) P, upper(commodity) C, sum(value) fin
                FROM {R} WHERE attribute = 'VAR_FIn' GROUP BY ALL""")
    fo = con.sql(f"SELECT * FROM fo WHERE pout > 1e-9 AND T::INT <= {LAST_BASE} AND R IN (SELECT R FROM dm)").df()
    capped = con.sql("""SELECT DISTINCT fo.R, fo.T, fo.P, fo.prc, greatest(0, least(1, (cap.cap - cap.newcap) / cap.cap)) AS old,
                        res.P IS NOT NULL AS has_res
                        FROM (SELECT DISTINCT R, T, P, prc FROM fo) fo JOIN lim USING (R, T, P) LEFT JOIN cap USING (R, T, P)
                        LEFT JOIN res USING (R, P)""").df().drop_duplicates(["R", "T", "P"])
    capped["old"] = capped.old.fillna(1.0)
    cset = {(r, t, p): (prc, o, h) for r, t, p, prc, o, h in capped.itertuples(index=False)}
    prod = {k: g[["P", "pout"]].values.tolist() for k, g in fo.groupby(["R", "T", "C"])}
    fi = con.sql(f"SELECT * FROM fi WHERE fin > 1e-9 AND T::INT <= {LAST_BASE} AND R IN (SELECT R FROM dm)").df()
    inp = {k: g[["C", "fin"]].values.tolist() for k, g in fi.groupby(["R", "T", "P"])}
    use = {k: g[["P", "fin"]].values.tolist() for k, g in fi.groupby(["R", "T", "C"])}
    kind = {(r, c): k for r, k, c in duckdb.sql(f"""SELECT DISTINCT upper(d1), d2, upper(d3) FROM read_parquet('{d / 'inputs_sets.parquet'}')
                                                    WHERE set = 'COM_TMAP'""").fetchall()}
    outp = {k: [(c, q) for c, q in g[["C", "pout"]].values.tolist() if kind.get((k[0], c)) in ("NRG", "MAT", "DEM")]
            for k, g in fo.groupby(["R", "T", "P"])}
    rec = []

    def short(r, t, c, ref):
        """an input is short when its producers are all at their limit, or when it is priced like the dummy import"""
        ps = prod.get((r, t, c), [])
        return bool(ps) and (all((r, t, p) in cset for p, _ in ps) or price.get((r, t, c), 0.0) >= 0.5 * ref > 0)

    def assign(r, t, c, v, depth):
        ps = prod.get((r, t, c), [])
        cr = [(p, q) for p, q in ps if (r, t, p) in cset and cset[(r, t, p)][2] and cset[(r, t, p)][1] > 0.01]
        if cr:
            tot = sum(q for _, q in cr)
            rec.extend((r, t, cset[(r, t, p)][0], 1 + 1.01 * (v * q / tot) / (q * cset[(r, t, p)][1]) + 0.001) for p, q in cr)
            return True
        if depth == 0:
            return False
        if not ps:
            # nothing in the region makes it: the routes that use it give way to their capped siblings (the other
            # producers of what they make), for as much of their output as the missing input carries
            ok = False
            for p, fin in use.get((r, t, c), []):
                for c2, q2 in outp.get((r, t, p), []):
                    sib = [x for x in prod.get((r, t, c2), []) if x[0] != p]
                    if sib and any((r, t, x[0]) in cset for x in sib):
                        prod[(r, t, c2)] = sib
                        ok = assign(r, t, c2, v * fin / sum(f for _, f in use[(r, t, c)]) * q2 / fin, depth - 1) or ok
                        prod[(r, t, c2)] = sib + [(p, q2)]
            return ok
        tot, ok = sum(q for _, q in ps), False
        for p, q in ps:
            for c2, fin in inp.get((r, t, p), []):
                if c2 != c and short(r, t, c2, price.get((r, t, c), 0.0)):
                    ok = assign(r, t, c2, v * q / tot * fin / q, depth - 1) or ok
        return ok

    dm = con.sql("SELECT * FROM dm").df()
    # a demand that its plants cannot meet is lowered (demand.csv) rather than traced up their chain of inputs
    dm["ok"] = [assign(r, t, c, v, 0 if dmy == "IMPDEMZ" else 2) for r, t, c, v, dmy in zip(dm.R, dm["T"], dm.C, dm.v, dm.dummy)]
    x = pd.DataFrame(rec, columns=["R", "T", "process", "factor"])
    f = x.groupby(["R", "process"]).factor.max().reset_index().rename(columns={"R": "region"})
    done = dm[dm.ok]
    left = dm[~dm.ok].drop(columns="ok").sort_values("v", ascending=False)
    if previous:
        prev = pd.read_csv(previous)
        m = prev.merge(f, on=["region", "process"], how="outer", suffixes=("_p", ""))
        m["factor"] = m.factor_p.fillna(1.0) * m.factor.fillna(1.0)
        f = m[["region", "process", "factor"]]
        print(f"merged with {previous}")
    f.sort_values(["region", "process"]).to_csv(out, index=False)
    print(f"{len(done)} of {len(dm)} base-year dummy imports ({done.v.sum():.2f} of {dm.v.sum():.2f} units): "
          f"{len(f)} existing capacities scaled (factor {f.factor.min():.3f} to {f.factor.max():.2f}) -> {out}")
    if demand:
        tot = con.sql("SELECT R, T, C, sum(pout) prod FROM fo GROUP BY ALL").df()
        dd = left[left.dummy == "IMPDEMZ"].merge(tot, on=["R", "T", "C"], how="left").fillna({"prod": 0.0})
        dd["value"] = (dd["prod"] - 0.01 * dd.v - 0.001).clip(lower=0.0)
        new = dd.rename(columns={"T": "year"})[["region", "year", "commodity", "value"]]
        if Path(demand).exists():
            old = pd.read_csv(demand, dtype={"year": str})
            keys = set(zip(new.region, new.year, new.commodity))
            new = pd.concat([old[[k not in keys for k in zip(old.region, old.year, old.commodity)]], new])
        new.sort_values(["region", "commodity", "year"]).to_csv(demand, index=False)
        print(f"{len(dd)} base-year demands lowered to what the model produces -> {demand}")
        left = left[left.dummy != "IMPDEMZ"]
    print("not explained by an existing capacity at its limit:")
    print(left.drop(columns=["R", "C"]).to_string(index=False))


def downstream(case: str, demand: str):
    d = DATA / case
    R = f"read_parquet('{d / 'results.parquet'}')"
    kind = {(r, c): k for r, k, c in duckdb.sql(f"""SELECT DISTINCT upper(d1), d2, upper(d3) FROM read_parquet('{d / 'inputs_sets.parquet'}')
                                                    WHERE set = 'COM_TMAP'""").fetchall()}
    dm = duckdb.sql(f"""SELECT upper(region) R, period T, upper(commodity) C, sum(value) v FROM {R} WHERE attribute = 'VAR_FOut'
                        AND process IN {DUMMIES} AND value > 1e-6 GROUP BY ALL""").df()
    building = dm.C.str.match(r"^(R|NR|C)_ES-")
    dm = dm[~building | (dm["T"].astype(int) <= LAST_BASE)]
    regs = ", ".join(f"'{r}'" for r in sorted(set(dm.R)))
    fl = duckdb.sql(f"""SELECT attribute a, upper(region) R, period T, upper(process) P, upper(commodity) C, any_value(region) region,
                        any_value(commodity) commodity, sum(value) v FROM {R} WHERE attribute IN ('VAR_FIn', 'VAR_FOut')
                        AND upper(region) IN ({regs}) GROUP BY ALL HAVING sum(value) > 1e-9""").df()
    fi, fo = fl[fl.a == "VAR_FIn"], fl[fl.a == "VAR_FOut"]
    use = {k: g[["P", "v"]].values.tolist() for k, g in fi.groupby(["R", "T", "C"])}
    outp = {k: [(c, q) for c, q in g[["C", "v"]].values.tolist() if kind.get((k[0], c)) in ("NRG", "MAT", "DEM")]
            for k, g in fo[~fo.P.isin(["IMPNRGZ", "IMPDEMZ", "IMPMATZ"])].groupby(["R", "T", "P"])}
    supply = fo.groupby(["R", "T", "C"]).v.sum()
    name = {(r, c): (rg, cm) for r, c, rg, cm in fo[["R", "C", "region", "commodity"]].drop_duplicates(["R", "C"]).values}
    cut, lost, direct = {}, [], set()

    def down(r, t, c, v, depth):
        if kind.get((r, c)) == "DEM" and re.match(r"^N?R_", c):
            return False                      # floor area, dwellings: used at a fixed rate (NCAP_AF FX), whatever the demand
        if kind.get((r, c)) == "DEM":
            cut[(r, t, c)] = cut.get((r, t, c), 0.0) + v
            if depth == 5:
                direct.add((r, t, c))
            return True
        us = use.get((r, t, c), [])
        if depth == 0 or not us or len(us) > 4:
            return False                      # (more than 4 users: a general carrier, e.g. electricity, serves everything)
        tot, ok = sum(f for _, f in us), False
        for p, f in us:
            for c2, q in outp.get((r, t, p), []):
                ok = down(r, t, c2, v * f / tot * q / f, depth - 1) or ok
        return ok

    for r, t, c, v in dm[["R", "T", "C", "v"]].values:
        if not down(r, t, c, v, 5):
            lost.append((r, t, c, v))
    big = {k for k, x in cut.items() if k not in direct and 1.01 * x > 0.3 * supply.get(k, 0.0)}
    rows = [(*name[(r, c)], t, max(0.0, supply.get((r, t, c), 0.0) - 1.01 * x - 0.001)) for (r, t, c), x in cut.items()
            if (r, t, c) not in big]
    new = pd.DataFrame(rows, columns=["region", "commodity", "year", "value"])[["region", "year", "commodity", "value"]]
    if Path(demand).exists():
        old = pd.read_csv(demand, dtype={"year": str})
        keys = {(a.upper(), b, c.upper()) for a, b, c in zip(new.region, new.year, new.commodity)}
        new = pd.concat([old[[(a.upper(), b, c.upper()) not in keys for a, b, c in zip(old.region, old.year, old.commodity)]], new])
    new.sort_values(["region", "commodity", "year"]).to_csv(demand, index=False)
    print(f"{len(dm) - len(lost)} of {len(dm)} dummy imports traced to {len(cut)} final demands, {len(rows)} lowered -> {demand}")
    print("not traced to a final demand:", [(r, t, c, round(v, 3)) for r, t, c, v in lost])
    print("not lowered (more than 30 % of the demand):", sorted(big))


def pairs(case: str, out: str):
    d = DATA / case
    R, S = f"read_parquet('{d / 'results.parquet'}')", f"read_parquet('{d / 'inputs_sets.parquet'}')"
    rows = duckdb.sql(f"""
        WITH top AS (SELECT DISTINCT upper(d1) R, upper(d2) P, upper(d3) C, d4 io FROM {S} WHERE set = 'TOP' AND d2 NOT IN {DUMMIES}),
             c0 AS (SELECT DISTINCT upper(region) R, upper(commodity) C FROM {R}
                    WHERE attribute = 'VAR_FOut' AND process IN {DUMMIES} AND value > 1e-6),
             p0 AS (SELECT DISTINCT R, P FROM top JOIN c0 USING (R, C) WHERE io = 'OUT'),
             c1 AS (SELECT DISTINCT R, C FROM top JOIN p0 USING (R, P) WHERE io = 'IN'),
             p1 AS (SELECT DISTINCT R, P FROM top JOIN c1 USING (R, C) WHERE io = 'OUT'),
             c2 AS (SELECT DISTINCT R, C FROM top JOIN p1 USING (R, P) WHERE io = 'IN'),
             p2 AS (SELECT DISTINCT R, P FROM top JOIN c2 USING (R, C) WHERE io = 'OUT'),
             u0 AS (SELECT DISTINCT R, P FROM top JOIN c0 USING (R, C) WHERE io = 'IN'),
             o0 AS (SELECT DISTINCT R, C FROM top JOIN u0 USING (R, P) WHERE io = 'OUT'),
             s0 AS (SELECT DISTINCT R, P FROM top JOIN o0 USING (R, C) WHERE io = 'OUT')
        SELECT DISTINCT R || ',' || n FROM (SELECT R, C n FROM c0 UNION SELECT R, C FROM c1 UNION SELECT R, C FROM c2
                                            UNION SELECT R, P FROM p0 UNION SELECT R, P FROM p1 UNION SELECT R, P FROM p2
                                            UNION SELECT R, P FROM s0)""").fetchall()
    Path(out).write_text("\n".join(r[0] for r in rows) + "\n")
    print(f"{len(rows)} (region, name) pairs -> {out}")


if __name__ == "__main__":
    if sys.argv[1] == "--pairs":
        pairs(*sys.argv[2:4])
    elif sys.argv[1] == "--downstream":
        downstream(*sys.argv[2:4])
    else:
        main(*sys.argv[1:6])
