"""Pre-run checks: what in a scenario's input data will make the run fall back on Veda's dummy imports or on the
user-constraint slack, throw energy away, or trouble the solver, found before anything is solved. Each check is
one lesson of README section 4 (the cases v2-v4 fixed them one by one):

  C01 error    dummy or slack without a cost: a user constraint (or a balance) can be violated for free      (4.1, C1)
  C02 error    a demand nothing in its region can produce: met by a dummy import                         (4.5, C8)
  C03 warning  base-year demand above what the existing stock can deliver, with no investment possible   (4.5, C6)
  C04 warning  a technology with a near-zero availability: its output costs more than the dummy          (4.5, C7)
  C05 warning  an input that nothing in its region supplies (no process, no trade)                       (4.5, rest)
  C06 warning  a production floor (COM_BNDPRD LO): what the consumers do not take is thrown away         (4.2, C2)
  C07 warning  CHP vintages above 100 % in total (electrical efficiency x (1 + heat-to-power ratio))      (4.2, C4)
  C08 info     bounds at +/-9,999,999 (stand-ins for infinity): run with TIMES_GRB_INF                     (3, finding 6)
  C09 info     bounds and stocks below 1e-12 in magnitude (floating-point noise): run with TIMES_GRB_TINY    (3, finding 2)
  C10 info     the dummy and slack prices, and VAR_UC                                                     (4.1, 4.5)

They read the run folder's input tables (data/<scenario>/inputs_*.parquet, made from its DD files when missing or
older than the run folder). The base year is the first year with demand data. Each finding says why and what the
corrected cases did about it; a check is a warning sign, not a proof (the model may find another way).
"""
import math
import os
import re
from dataclasses import dataclass, field
from pathlib import Path

import duckdb
import pandas as pd

from . import config, runs, scenarios

DUMMIES = ("IMPNRGZ", "IMPMATZ", "IMPDEMZ", "IMPDUCZ")
BOUNDS = ("ACT_BND", "CAP_BND", "NCAP_BND", "COM_BNDNET", "COM_BNDPRD", "FLO_BND", "FLO_SHAR", "IRE_BND",
          "UC_RHSRT", "UC_RHSRTS", "UC_RHS", "UC_RHST", "UC_RHSTS", "UC_RHSR", "UC_RHSRS", "PRC_RESID", "NCAP_PASTI")


@dataclass
class Check:
    id: str
    title: str
    severity: str                       # error, warning, info
    why: str
    remedy: str
    rows: pd.DataFrame = field(default_factory=pd.DataFrame)
    summary: str = ""

    @property
    def count(self) -> int:
        return len(self.rows)

    @property
    def status(self) -> str:
        return "ok" if self.count == 0 else self.severity

    def as_dict(self) -> dict:
        return {"id": self.id, "title": self.title, "severity": self.severity, "status": self.status,
                "count": self.count, "summary": self.summary, "why": self.why, "remedy": self.remedy,
                "rows": self.rows.head(500).to_dict("records")}


def ensure_inputs(s: scenarios.Scenario) -> Path:
    """the scenario's input tables, (re)made from its run folder when missing or older than it"""
    d, case = s.data_dir(), scenarios.build(s, quiet=True)
    p = d / "inputs_params.parquet"
    newest = max(f.stat().st_mtime for f in case.iterdir() if f.is_file())     # links: the published files' times
    if not p.exists() or p.stat().st_mtime < newest:
        runs.import_results(case, None, d)
    return d


class Data:
    """the input tables of a case, upper-cased, the last value of each key (as the DD files' order gives)"""

    def __init__(self, d: Path):
        self.con = duckdb.connect()
        self.con.execute(f"SET temp_directory='{config.path('tmp') / 'duckdb'}'")
        D = ", ".join(f"upper(d{i}) AS d{i}" for i in range(1, 9))
        self.con.sql(f"""CREATE TABLE p AS SELECT param, {D}, value, file FROM (SELECT *, row_number() OVER
                         (PARTITION BY param, upper(d1), upper(d2), upper(d3), upper(d4), upper(d5), upper(d6), upper(d7),
                          upper(d8) ORDER BY seq DESC) k FROM read_parquet('{d / 'inputs_params.parquet'}')) WHERE k = 1""")
        self.con.sql(f"CREATE TABLE s AS SELECT set, {D} FROM read_parquet('{d / 'inputs_sets.parquet'}')")
        self.base = int(self.con.sql("""SELECT min(d2::INT) FROM p WHERE param = 'COM_PROJ' AND d2 SIMILAR TO '[0-9]{4}'
                                        AND d2::INT > 1900""").fetchone()[0])
        # the value of (region, process) parameters in the base year: the last data year up to it
        B = self.base
        self.con.sql(f"""CREATE TABLE at_base AS SELECT param, d1 R, d3 P, d4, d5, last(value ORDER BY d2::INT) v FROM p
                         WHERE d2 SIMILAR TO '[0-9]{{4}}' AND d2::INT > 1900 AND d2::INT <= {B}
                           AND param IN ('PRC_RESID', 'NCAP_AFA', 'NCAP_AF', 'ACT_EFF', 'VDA_FLOP', 'NCAP_CHPR')
                         GROUP BY ALL""")

    def q(self, sql: str) -> pd.DataFrame:
        return self.con.sql(sql).df()


def _stock_sql(B: int) -> str:
    # the existing capacity of each process in the base year: PRC_RESID, or the past investments NCAP_PASTI
    return f"""stock AS (SELECT R, P, sum(v) cap FROM (
                   SELECT R, P, v FROM at_base WHERE param = 'PRC_RESID'
                   UNION ALL SELECT d1, d3, value FROM p WHERE param = 'NCAP_PASTI' AND d2 SIMILAR TO '[0-9]{{4}}'
                             AND d2::INT > 1900 AND d2::INT <= {B}) GROUP BY ALL),
               capact AS (SELECT d1 R, d2 P, value ca FROM p WHERE param = 'PRC_CAPACT'),
               af AS (SELECT R, P, min(v) af, bool_or(bd = 'FX') fx FROM (
                   SELECT R, P, v, d4 bd FROM at_base WHERE param = 'NCAP_AFA' AND d4 IN ('UP', 'FX')
                   UNION ALL SELECT R, P, v, d5 FROM at_base WHERE param = 'NCAP_AF' AND d4 = 'ANNUAL' AND d5 IN ('UP', 'FX'))
                   GROUP BY ALL)"""


def c01_free_slack(D: Data) -> Check:
    c = Check("C01", "Dummy imports or user-constraint slack without a cost", "error",
              "Veda adds a dummy import to every balance (IMPNRGZ, IMPMATZ, IMPDEMZ) and a slack IMPDUCZ to every user "
              "constraint; without an ACT_COST they are free, so the model ignores any constraint it finds expensive "
              "(the published JRC-EU-TIMES: 8,900 TWh of electricity in BAU 2050, 81,000 TWh in NetZero).",
              "Give them a cost: the _ucfix and later cases give IMPDUCZ the 2222 MEUR/unit of IMPNRGZ "
              "(scripts/make_ucfix_case.py, zz_ucdummy_cost.dd).")
    c.rows = D.q(f"""SELECT t.d3 AS region, t.d5 AS process, count(DISTINCT t.d4) AS commodities
                     FROM s t WHERE t.set = 'TOP_IRE' AND t.d5 IN {DUMMIES}
                     AND (t.d3, t.d5) NOT IN (SELECT (d1, d3) FROM p WHERE param = 'ACT_COST' AND value > 0)
                     GROUP BY ALL ORDER BY 2, 1""")
    if c.count:
        c.summary = ", ".join(f"{p} free in {n} regions" for p, n in c.rows.groupby("process").size().items())
    return c


def c02_demand_without_producer(D: Data) -> Check:
    c = Check("C02", "Demands that nothing in their region can produce", "error",
              "A demand (COM_PROJ > 0) with no process producing it in the region can only be met by the dummy "
              "IMPDEMZ (5555 MEUR per unit as published).",
              "Lower the demand to what the region can produce, or add the missing technology (v4: C8, "
              "scripts/dummy_relaxation.py --downstream).")
    c.rows = D.q(f"""SELECT p.d1 AS region, p.d3 AS commodity, min(p.d2::INT) AS first_year, max(p.value) AS max_demand
                     FROM p WHERE p.param = 'COM_PROJ' AND p.value > 0 AND p.d2 SIMILAR TO '[0-9]{{4}}'
                     AND (p.d1, p.d3) NOT IN (SELECT (d1, d3) FROM s WHERE set = 'TOP' AND d4 = 'OUT' AND d2 NOT IN {DUMMIES})
                     GROUP BY ALL ORDER BY 1, 2""")
    return c


def c03_base_year_stock(D: Data) -> Check:
    B = D.base
    c = Check("C03", f"Base-year ({B}) demand above what the existing stock can deliver", "warning",
              "In the base year new capacity cannot be built yet (NCAP_START after it, or NCAP_BND UP 0 in it as v5's "
              "run folders set), so the existing stock (PRC_RESID, NCAP_PASTI) times "
              "its availability must cover the demand (COM_PROJ) and the services that the fixed-use stocks consume "
              "(buildings: NCAP_AF FX, times their input per unit, VDA_FLOP). When it does not, the gap is met by a "
              "dummy import: in v3, 20 of the 44 units of dummy imports of BAU (e.g. Italian flat air conditioners "
              "14.1 of 15.6 PJ of cooling in 2010, Swiss appliances 12.2 of 13.4 PJ).",
              "Scale the existing stock to the demand (v4: C6, scripts/dummy_relaxation.py, resid_v4_<case>.csv), or "
              "lower the base-year demand (C8). The check ignores availability by timeslice and the producers "
              "that are limited by their inputs: a stock that passes here may still be short.")
    S = _stock_sql(B)
    c.rows = D.q(f"""WITH {S},
        prod AS (SELECT DISTINCT d1 R, d2 P, d3 C FROM s WHERE set = 'TOP' AND d4 = 'OUT' AND d2 NOT IN {DUMMIES}),
        cons AS (SELECT DISTINCT d1 R, d2 P, d3 C FROM s WHERE set = 'TOP' AND d4 = 'IN'),
        actunit AS (SELECT DISTINCT d1 R, d2 P, d3 C FROM s WHERE set = 'PRC_ACTUNT'),
        newtech AS (SELECT DISTINCT d1 R, d3 P FROM p WHERE param = 'NCAP_COST' AND d2 SIMILAR TO '[0-9]{{4}}' AND d2::INT > 1900),
        startlate AS (SELECT DISTINCT d1 R, d2 P FROM p WHERE param = 'NCAP_START' AND value > {B}
                      UNION SELECT DISTINCT d1, d3 FROM p WHERE param = 'NCAP_BND' AND d2 = '{B}' AND d4 IN ('UP', 'FX')
                      AND value <= 0),
        firstcost AS (SELECT d1 R, d3 P, min(d2::INT) y FROM p WHERE param = 'NCAP_COST' AND d2 SIMILAR TO '[0-9]{{4}}'
                      AND d2::INT > 1900 GROUP BY ALL),
        info AS (SELECT prod.R, prod.C, prod.P, stock.cap, coalesce(capact.ca, 1) ca, least(coalesce(af.af, 1), 1) af,
                        actunit.C IS NOT NULL AS measured,
                        firstcost.y IS NOT NULL AND firstcost.y <= {B} AND startlate.P IS NULL AS investable,
                        stock.cap IS NOT NULL OR newtech.P IS NOT NULL AS capacity_process
                 FROM prod LEFT JOIN stock USING (R, P) LEFT JOIN capact USING (R, P) LEFT JOIN af USING (R, P)
                 LEFT JOIN actunit USING (R, P, C) LEFT JOIN newtech USING (R, P) LEFT JOIN firstcost USING (R, P)
                 LEFT JOIN startlate USING (R, P)),
        avail AS (SELECT R, C, sum(CASE WHEN measured THEN coalesce(cap, 0) * ca * af ELSE 0 END) avail,
                         count(*) producers, bool_or(investable) investable,
                         bool_and(capacity_process AND (measured OR cap IS NULL)) known,
                         string_agg(CASE WHEN cap IS NOT NULL THEN P END, ' ') existing
                  FROM info GROUP BY ALL),
        dem AS (SELECT d1 R, d3 C, value need FROM p WHERE param = 'COM_PROJ' AND d2 = '{B}'),
        fixeduse AS (SELECT cons.R, cons.C, sum(stock.cap * coalesce(capact.ca, 1) * af.af * f.v) need
                     FROM cons JOIN stock USING (R, P) JOIN af USING (R, P) LEFT JOIN capact USING (R, P)
                     JOIN (SELECT R, P, d4 C, v FROM at_base WHERE param = 'VDA_FLOP') f USING (R, P, C)
                     WHERE af.fx GROUP BY ALL),
        need AS (SELECT R, C, sum(need) need FROM (SELECT * FROM dem UNION ALL SELECT * FROM fixeduse) GROUP BY ALL)
        SELECT need.R AS region, need.C AS commodity, need.need AS required, avail.avail AS available,
               need.need - avail.avail AS shortfall, left(avail.existing, 80) AS existing_stock
        FROM need JOIN avail USING (R, C)
        WHERE avail.known AND NOT avail.investable AND need.need > avail.avail * 1.001 + 1e-6
        ORDER BY shortfall DESC""")
    if c.count:
        c.summary = f"{c.count} (region, commodity), {c.rows.shortfall.sum():,.1f} units short in {B}"
    return c


def c04_tiny_availability(D: Data, dummy_price: float) -> Check:
    c = Check("C04", "Technologies whose output costs more than the dummy import", "warning",
              "A technology with a near-zero annual availability (NCAP_AFA/NCAP_AF) needs so much capacity per unit of "
              "output that a unit of it costs more than the dummy import, which the model then prefers: residential "
              f"air conditioners of cold countries run 2-5 full-load hours a year (AFA 0.0003-0.0006), ~2,300 MEUR/PJ "
              f"against a dummy price of {dummy_price:,.0f}.",
              "Raise the dummies' price so that real devices serve however expensive (v4: C7, --dummy-cost 10), or "
              "revise the availability data.")
    S = _stock_sql(D.base)
    rows = D.q(f"""WITH {S},
        cost AS (SELECT d1 R, d3 P, min(d2::INT) y, arg_min(value, d2::INT) inv FROM p WHERE param = 'NCAP_COST'
                 AND d2 SIMILAR TO '[0-9]{{4}}' AND d2::INT > 1900 GROUP BY ALL),
        fom AS (SELECT d1 R, d3 P, arg_min(value, d2::INT) fom FROM p WHERE param = 'NCAP_FOM' AND d2 SIMILAR TO '[0-9]{{4}}' GROUP BY ALL),
        life AS (SELECT d1 R, d3 P, arg_min(value, d2::INT) life FROM p WHERE param = 'NCAP_TLIFE' AND d2 SIMILAR TO '[0-9]{{4}}' GROUP BY ALL),
        rate AS (SELECT d1 R, d3 P, arg_min(value, d2::INT) dr FROM p WHERE param = 'NCAP_DRATE' AND d2 SIMILAR TO '[0-9]{{4}}' GROUP BY ALL),
        afy AS (SELECT d1 R, d3 P, min(value) af FROM p WHERE (param = 'NCAP_AFA' AND d4 IN ('UP', 'FX'))
                OR (param = 'NCAP_AF' AND d4 = 'ANNUAL' AND d5 IN ('UP', 'FX')) GROUP BY ALL)
        SELECT cost.R AS region, cost.P AS process, afy.af AS availability, cost.inv AS investment, coalesce(fom.fom, 0) AS fom,
               coalesce(life.life, 20) AS life, coalesce(rate.dr, 0.05) AS rate, coalesce(capact.ca, 1) AS capact
        FROM cost JOIN afy USING (R, P) LEFT JOIN fom USING (R, P) LEFT JOIN life USING (R, P)
        LEFT JOIN rate USING (R, P) LEFT JOIN capact USING (R, P) WHERE afy.af > 0 AND afy.af < 0.01""")
    if len(rows):
        r, L = rows.rate.clip(lower=1e-6), rows.life.clip(lower=1)
        crf = r / (1 - (1 + r) ** (-L))
        rows["cost_per_unit"] = (rows.investment * crf + rows.fom) / (rows.availability * rows.capact)
        rows["full_load_hours"] = rows.availability * 8760
        rows = rows[rows.cost_per_unit >= 0.5 * dummy_price].sort_values("cost_per_unit", ascending=False)
        c.rows = rows[["region", "process", "availability", "full_load_hours", "cost_per_unit"]].reset_index(drop=True)
    if c.count:
        c.summary = (f"{c.count} (region, process) at {c.rows.cost_per_unit.min():,.0f}-{c.rows.cost_per_unit.max():,.0f} "
                     f"MEUR per unit of output (dummy {dummy_price:,.0f})")
    return c


def c05_missing_supply(D: Data) -> Check:
    c = Check("C05", "Inputs that nothing in their region supplies", "warning",
              "A process that needs a commodity no process makes in its region and no trade brings can only run on a "
              "dummy import: v4's remaining cases are of this kind (alumina for Icelandic aluminium, raw iron in "
              "Luxembourg, coke-oven gas for Luxembourg's industry, hydrogen for Maltese coaches). Harmless when the "
              "process is not needed.",
              "Add a supply (a trade link, a production process), or let the consumers use another input (FLO_SHAR).")
    c.rows = D.q(f"""WITH kind AS (SELECT d1 R, d3 C, d2 k FROM s WHERE set = 'COM_TMAP'),
        made AS (SELECT DISTINCT d1 R, d3 C FROM s WHERE set = 'TOP' AND d4 = 'OUT' AND d2 NOT IN {DUMMIES}
                 UNION SELECT DISTINCT d3, d4 FROM s WHERE set = 'TOP_IRE'),
        used AS (SELECT d1 R, d3 C, count(DISTINCT d2) consumers, string_agg(DISTINCT d2, ' ') users FROM s
                 WHERE set = 'TOP' AND d4 = 'IN' GROUP BY ALL)
        SELECT used.R AS region, used.C AS commodity, kind.k AS type, used.consumers, left(used.users, 120) AS consumers_list
        FROM used JOIN kind USING (R, C) WHERE kind.k IN ('NRG', 'MAT') AND (used.R, used.C) NOT IN (SELECT (R, C) FROM made)
        ORDER BY 1, 2""")
    return c


def c06_production_floors(D: Data) -> Check:
    c = Check("C06", "Production floors (COM_BNDPRD LO)", "warning",
              "TIMES balances a commodity as production >= consumption, so a minimum on production that the end uses "
              "do not consume is thrown away: up to 1.1 EJ/yr in the published BAU (the 2030 floor of residential "
              "biomass extrapolated to 2060).",
              "Drop the floors (v2: C2, the 1,020 lines of zatemp_calibration.dd), or turn them into consumption "
              "floors on the end uses.")
    c.rows = D.q(f"""SELECT d1 AS region, d3 AS commodity, min(d2::INT) AS first_year, max(d2::INT) AS last_year,
                     count(*) AS data_points, max(value) AS max_floor, any_value(file) AS file
                     FROM p WHERE param = 'COM_BNDPRD' AND d5 = 'LO' AND value > 0 AND d2 SIMILAR TO '[0-9]{{4}}'
                     AND d2::INT > 1900 GROUP BY ALL ORDER BY max_floor DESC""")
    return c


def c07_chp_above_100(D: Data) -> Check:
    c = Check("C07", "CHP vintages above 100 % in total", "warning",
              "With the heat-to-power ratio NCAP_CHPR of one source and the electrical efficiency ACT_EFF of another, "
              "older CHP vintages reach up to 178 % in total: energy created from nothing (the Sankey's check). Only "
              "the vintages whose two values come from different DD files are listed (where one source defines both, "
              "the activity may be counted otherwise).",
              "Give those vintages a consistent efficiency (v2: C4, the JRC-IDEES-2015 efficiency of the same plant).")
    c.rows = D.q("""WITH e AS (SELECT d1 R, d2 V, d3 P, value eff, file fe FROM p WHERE param = 'ACT_EFF' AND d4 = 'ACT'),
                     h AS (SELECT d1 R, d3 P, max(value) chpr, any_value(file) fh FROM p WHERE param = 'NCAP_CHPR' GROUP BY ALL)
                     SELECT e.R AS region, e.P AS process, e.V AS vintage, e.eff AS electrical, h.chpr AS heat_to_power,
                            e.eff * (1 + h.chpr) AS total, e.fe AS efficiency_from, h.fh AS ratio_from
                     FROM e JOIN h USING (R, P)
                     WHERE e.eff * (1 + h.chpr) > 1.0001 AND e.fe != h.fh ORDER BY total DESC""")
    if c.count:
        c.summary = f"{c.count} vintages, up to {c.rows.total.max():.0%}"
    return c


def c08_infinities(D: Data) -> Check:
    c = Check("C08", "Bounds at +/-9,999,999 (stand-ins for infinity)", "info",
              "Veda writes COM_BNDNET LO -9999999 so that net CO2 may be negative; to the solver it is a real bound, "
              "which spreads the bounds over 4e-8...1e7 and stalled the NetZero barrier at a 0.01 % gap.",
              "Run with TIMES_GRB_INF=9.99e6 (patch 0003: such bounds made infinite), as the v2-v4 NetZero cases do.")
    c.rows = D.q(f"""SELECT param, count(*) AS bounds, min(value) AS min, max(value) AS max FROM p
                     WHERE param IN {BOUNDS} AND abs(value) >= 9.99e6 GROUP BY ALL ORDER BY 2 DESC""")
    return c


def c09_noise(D: Data) -> Check:
    c = Check("C09", "Bounds and stocks below 1e-12 (floating-point noise)", "info",
              "Values such as PRC_RESID = 1e-20 are leftovers of the data's arithmetic; the barrier chases them.",
              "Run with TIMES_GRB_TINY=1e-12 (patch 0002: set to 0 before Gurobi sees them).")
    c.rows = D.q(f"""SELECT param, count(*) AS values, min(abs(value)) AS smallest FROM p
                     WHERE param IN {BOUNDS} AND value != 0 AND abs(value) < 1e-12 GROUP BY ALL ORDER BY 2 DESC""")
    return c


def c10_prices(D: Data, case_dir: Path) -> tuple[Check, float]:
    c = Check("C10", "Dummy and slack prices; VAR_UC", "info",
              "The dummies are the model's last resort: their price decides when it gives up on a balance. VAR_UC YES "
              "(Veda's default) adds a free variable and an equality per user constraint, only to report them.",
              "Keep them unused: check the runs' dummy imports (Sankey: Dummy imports; README 4.5).")
    rows = D.q(f"""SELECT d3 AS process, min(value) AS min_price, max(value) AS max_price, count(DISTINCT d1) AS regions
                   FROM p WHERE param = 'ACT_COST' AND d3 IN {DUMMIES} GROUP BY ALL ORDER BY 1""")
    run = next(case_dir.glob("*.run"), None)
    var_uc = bool(run and re.search(r"^\$SET VAR_UC YES", run.read_text(errors="replace"), flags=re.M | re.I))
    if var_uc:
        rows = pd.concat([rows, pd.DataFrame([{"process": "VAR_UC YES (run file)", "regions": None}])], ignore_index=True)
    c.rows = rows
    price = rows.loc[rows.process == "IMPNRGZ", "min_price"]
    return c, float(price.iloc[0]) if len(price) and not math.isnan(price.iloc[0]) else 2222.0


ALL = ("C01", "C02", "C03", "C04", "C05", "C06", "C07", "C08", "C09", "C10", "C11")


def c11_capacity_drops(D: Data) -> Check:
    c = Check("C11", "Capacity bounds below an earlier fixed or lower bound, within the technical life", "warn",
              "New capacity lives its whole technical life (no early retirement unless allowed): a capacity fixed at 1.5 "
              "in 2010 and fixed at 0 in 2015 cannot be met. The first regeneration of JRC_BAU from the workbooks was "
              "infeasible for 116 such electricity lines (ScenTrade_01's bounds applied after ScenTrade_02's).",
              "Check the order of the files that set CAP_BND (the later one wins), or allow early retirement.")
    c.rows = D.q("""WITH b AS (SELECT d1 R, d3 P, d2::INT y, d4 bd, value v FROM p
                               WHERE param = 'CAP_BND' AND d2 SIMILAR TO '[0-9]{4}' AND d2::INT > 1900),
                         life AS (SELECT d1 R, d3 P, max(value) l FROM p WHERE param = 'NCAP_TLIFE' GROUP BY ALL)
                    SELECT lo.R region, lo.P process, lo.y first_year, lo.bd first_bound, lo.v first_value,
                           hi.y later_year, hi.bd later_bound, hi.v later_value, coalesce(life.l, 30) life
                    FROM b lo JOIN b hi ON hi.R = lo.R AND hi.P = lo.P AND hi.y > lo.y AND hi.bd IN ('FX', 'UP')
                    LEFT JOIN life ON life.R = lo.R AND life.P = lo.P
                    WHERE lo.bd IN ('FX', 'LO') AND lo.v > 0 AND hi.v < lo.v - 1e-6 AND hi.y - lo.y < coalesce(life.l, 30)
                    ORDER BY lo.v - hi.v DESC""")
    return c


def run(s: scenarios.Scenario, only: list | None = None) -> list[Check]:
    d = ensure_inputs(s)
    D = Data(d)
    c10, price = c10_prices(D, s.case_dir())
    fns = {"C01": lambda: c01_free_slack(D), "C02": lambda: c02_demand_without_producer(D),
           "C03": lambda: c03_base_year_stock(D), "C04": lambda: c04_tiny_availability(D, price),
           "C05": lambda: c05_missing_supply(D), "C06": lambda: c06_production_floors(D),
           "C07": lambda: c07_chp_above_100(D), "C08": lambda: c08_infinities(D), "C09": lambda: c09_noise(D),
           "C10": lambda: c10, "C11": lambda: c11_capacity_drops(D)}
    return [fns[k]() for k in ALL if not only or k in [o.upper() for o in only]]


def text_report(s: scenarios.Scenario, res: list[Check], rows: int = 8) -> str:
    out = [f"Pre-run checks of {s.name} ({s.case_dir()}):"]
    for c in res:
        mark = {"ok": "  ok ", "error": "ERROR", "warning": " WARN", "info": " info"}[c.status]
        out.append(f"[{mark}] {c.id} {c.title}: " + (c.summary or (f"{c.count} found" if c.count else "none")))
        if c.count and c.status != "ok":
            out.append("        " + c.remedy)
            with pd.option_context("display.width", 160, "display.max_columns", 12, "display.float_format", "{:,.4g}".format):
                out += ["        " + ln for ln in c.rows.head(rows).to_string(index=False).splitlines()]
            if c.count > rows:
                out.append(f"        ... {c.count - rows} more (--json for all)")
    return "\n".join(out)
