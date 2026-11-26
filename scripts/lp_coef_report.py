"""Magnitudes of the LP that TIMES-OS hands to Gurobi (the arrays of its gamslp/ folder): matrix coefficients,
bounds and right-hand sides by decade, to find what makes the problem badly scaled.

    python scripts/lp_coef_report.py <run folder>/gamslp
"""
import json
import sys
from pathlib import Path

import numpy as np

d = Path(sys.argv[1])
print(json.loads((d / "meta.json").read_text()) if (d / "meta.json").exists() else "")
for name in sorted(p.name for p in d.glob("*.f64")):
    v = np.fromfile(d / name, dtype=np.float64)
    a = np.abs(v[np.isfinite(v) & (v != 0) & (np.abs(v) < 1e20)])
    if not len(a):
        continue
    h, e = np.histogram(np.log10(a), bins=np.arange(-20, 12))
    dec = " ".join(f"1e{int(x)}:{n}" for x, n in zip(e[:-1], h) if n)
    print(f"{name:20s} n={len(v):>10,} nonzero={len(a):>10,}  {dec}")
