"""Rows of a TIMES-OS solution.db3 that bind (nonzero marginal) for a list of (region, name) pairs, a name being a
process or a commodity: why the producers of a commodity that a dummy import tops up produce no more (capacity and
availability rows, activity and flow bounds, investment bounds...). Runs on nic6 (Python with sqlite3).

    python binding_db3.py <run>/solution.db3 <pairs.txt: REGION,NAME per line, upper case> <out.csv> [<min |marginal|>]

NAME * stands for every name of that region; <min |marginal|> keeps only the rows whose marginal is at least that
large (the rows on the path of a dummy import, whose marginals are of the order of its 2222 MEUR per unit).
"""
import csv
import sqlite3
import sys

db, pairs_txt, out = sys.argv[1:4]
mmin = float(sys.argv[4]) if len(sys.argv) > 4 else 0.0
pairs = {tuple(l.split(",", 1)) for l in open(pairs_txt).read().split()}
regions = sorted({r for r, _ in pairs})
every = {r for r, x in pairs if x == "*"}
con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
w = csv.writer(open(out, "w"))
w.writerow(["table", "d0", "d1", "d2", "d3", "d4", "d5", "d6", "level", "marginal", "lower", "upper"])
n = 0
for (t,) in con.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall():
    cols = [r[1] for r in con.execute(f"PRAGMA table_info('{t}')")]
    if "marginal" not in cols or "d0" not in cols:
        continue
    ds = [c for c in cols if c.startswith("d") and c[1:].isdigit()]
    q = f"SELECT {', '.join(ds)}, level, marginal, lower, upper FROM '{t}' WHERE abs(marginal) > {mmin} AND marginal != 0 AND d0 IN ({', '.join('?' * len(regions))})"
    for r in con.execute(q, regions):
        dv = r[:len(ds)]
        if dv[0] in every or any((dv[0], x) in pairs for x in dv[1:]):
            w.writerow([t] + list(dv) + [""] * (7 - len(ds)) + list(r[len(ds):]))
            n += 1
print(f"{n} binding rows -> {out}")
