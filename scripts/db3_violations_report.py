"""Largest constraint and bound violations of a TIMES-OS solution (solution.db3, SQLite), by TIMES family: where a
barrier stopped short of optimality is stuck (level outside [lower, upper] by more than 1e-6).

    python scripts/db3_violations_report.py <run folder>/solution.db3
"""
import sqlite3, sys
con = sqlite3.connect(f"file:{sys.argv[1]}?mode=ro", uri=True)
tabs = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")]
res = []
for t in tabs:
    cols = [r[1] for r in con.execute(f"PRAGMA table_info('{t}')")]
    if not {"level", "lower", "upper"} <= set(cols):
        continue
    v = "max(lower - level, level - upper, 0.0)"
    n, s, m = con.execute(f"SELECT sum({v} > 1e-6), sum({v}), max({v}) FROM '{t}' WHERE lower > -1e20 OR upper < 1e20").fetchone()
    if m and m > 1e-6:
        top = con.execute(f"SELECT *, {v} AS viol FROM '{t}' ORDER BY viol DESC LIMIT 4").fetchall()
        res.append((m, t, n, s, top, cols))
for m, t, n, s, top, cols in sorted(res, reverse=True)[:12]:
    print(f"{t}: {n} rows violated > 1e-6, sum {s:.3g}, max {m:.3g}; columns {cols}")
    for r in top:
        print("   ", r)
