"""Variables and equations of a TIMES-OS solution (solution.db3, SQLite) by TIMES name: extreme bounds, and how
many columns end strictly between their bounds (what crossover has to push), per family.

    python scripts/db3_bounds_report.py <run folder>/solution.db3
"""
import sqlite3
import sys

con = sqlite3.connect(f"file:{sys.argv[1]}?mode=ro", uri=True)
tabs = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")]
print(f"{'family':14s} {'n':>10s} {'lo>=1e5':>8s} {'0<|lo|,|up|<1e-12':>18s} {'interior':>10s} {'max level':>10s}")
for t in tabs:
    cols = [r[1] for r in con.execute(f"PRAGMA table_info('{t}')")]
    if "level" not in cols:
        continue
    n, big, tiny, inner, mx = con.execute(f"""SELECT count(*),
        sum(lower >= 1e5 AND lower < 1e20),
        sum((lower <> 0 AND abs(lower) < 1e-12) OR (upper <> 0 AND abs(upper) < 1e-12)),
        sum(level > lower + 1e-6 * (1 + abs(lower)) AND level < upper - 1e-6 * (1 + abs(upper)) AND abs(level) > 1e-9),
        max(abs(level)) FROM '{t}'""").fetchone()
    print(f"{t:14s} {n:>10,} {big or 0:>8,} {tiny or 0:>18,} {inner or 0:>10,} {mx or 0:>10.3g}")
for t in tabs:
    cols = [r[1] for r in con.execute(f"PRAGMA table_info('{t}')")]
    if "lower" in cols:
        rows = con.execute(f"SELECT * FROM '{t}' WHERE lower >= 1e5 AND lower < 1e20 LIMIT 3").fetchall()
        if rows:
            print(t, "lower >= 1e5, e.g.:", rows)
