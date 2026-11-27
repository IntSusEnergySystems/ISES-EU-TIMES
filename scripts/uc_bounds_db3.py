"""Bounds of the UC variables (VAR_UCRT, VAR_UCRTS) of a TIMES-OS solution.db3 for a list of UCs (any case): the
right-hand sides TIMES-OS applied, input of scripts/uc_relaxation.py. Runs on nic6 (Python with sqlite3).

    python uc_bounds_db3.py <run>/solution.db3 <ucs.txt, one name per line, upper case> <out.csv>
"""
import sqlite3, sys, csv
db, ucs, out = sys.argv[1], set(open(sys.argv[2]).read().split()), sys.argv[3]
con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
w = csv.writer(open(out, "w"))
w.writerow(["table", "uc", "region", "period", "timeslice", "lower", "upper", "level"])
for t in ("VAR_UCRT", "VAR_UCRTS"):
    for r in con.execute(f"SELECT * FROM '{t}'"):
        if r[0].upper() in ucs:
            if t == "VAR_UCRT":
                w.writerow([t, r[0], r[1], r[2], "", r[5], r[6], r[3]])
            else:
                w.writerow([t, r[0], r[1], r[2], r[3], r[6], r[7], r[4]])
