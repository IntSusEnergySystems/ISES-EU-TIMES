"""Why is a TIMES-OS model infeasible? Gurobi's feasibility relaxation of the model's matrix, as TIMES-OS writes it
(write_matrix: `python TIMES.py run <case> --no-solve --jacobian` leaves it in runs/<case>/matrix_here): every row and
bound gets a slack with a unit cost, the LP of the slacks is solved, and the rows and bounds that must give way are
listed with TIMES's names (equation or variable, and its indices). Run where gurobipy and a licence are (nic6).

    python scripts/feasrelax.py <matrix_here folder> <out.csv> [--threads 40] [--rows-only]

--rows-only: relax the rows only (the bounds stay), a smaller LP that is enough when a bound and a row conflict.
"""
import json
import os
import sys
import time

import numpy as np


def main(argv):
    folder, out = argv[0], argv[1]
    threads = int(argv[argv.index("--threads") + 1]) if "--threads" in argv else 0
    rows_only = "--rows-only" in argv
    import gurobipy as gp
    from gurobipy import GRB

    t0 = time.time()
    meta = json.load(open(os.path.join(folder, "meta.json")))
    rd = lambda n, t: np.fromfile(os.path.join(folder, n), dtype=t)
    names = open(os.path.join(folder, "names.txt")).read().split("\n")
    labels = [""] + open(os.path.join(folder, "labels.txt")).read().split("\n")      # numbered from 1
    rlo, rup = rd("rows_lower.f64", "<f8"), rd("rows_upper.f64", "<f8")
    clo, cup = rd("cols_lower.f64", "<f8"), rd("cols_upper.f64", "<f8")
    cj = rd("cols_j.i32", "<i4")
    ai, aj, av = rd("a_i.i32", "<i4") - 1, rd("a_j.i32", "<i4"), rd("a_value.f64", "<f8")
    nr, nc = len(rlo), len(clo)
    pos = np.full(int(cj.max()) + 1, -1, np.int64)
    pos[cj] = np.arange(nc)
    cols = pos[aj]
    keep = cols >= 0
    print(f"{nr} rows, {nc} columns, {int(keep.sum())} entries ({time.time() - t0:.0f} s)", flush=True)

    import scipy.sparse as sp
    A = sp.csr_matrix((av[keep], (ai[keep], cols[keep])), shape=(nr, nc))
    m = gp.Model()
    x = m.addMVar(nc, lb=np.where(np.isfinite(clo), clo, -GRB.INFINITY), ub=np.where(np.isfinite(cup), cup, GRB.INFINITY))
    # rows as two-sided constraints through slacks: lo <= A x <= up becomes A x - s = 0, lo <= s <= up
    s = m.addMVar(nr, lb=np.where(np.isfinite(rlo), rlo, -GRB.INFINITY), ub=np.where(np.isfinite(rup), rup, GRB.INFINITY))
    m.addConstr(A @ x - s == 0)
    m.update()
    # relaxing the bounds of s relaxes the rows; relaxing those of x, the variables' bounds
    vars_ = m.getVars()
    relax = vars_[nc:] if rows_only else vars_
    lbpen = [1.0] * len(relax)
    print(f"model built ({time.time() - t0:.0f} s); relaxing {len(relax)} bounds", flush=True)
    m.Params.Method, m.Params.Crossover = 2, 0
    if threads:
        m.Params.Threads = threads
    m.feasRelax(0, False, relax, lbpen, lbpen, None, None)
    m.optimize()
    print(f"status {m.Status}, total violation {m.ObjVal:.6g} ({time.time() - t0:.0f} s)", flush=True)

    rk = [rd(f"rows_k{n}.i32", "<i4") for n in range(1, meta["row_dims"] + 1)]
    ck = [rd(f"cols_k{n}.i32", "<i4") for n in range(1, meta["col_dims"] + 1)]
    rname, cname = rd("rows_name.i32", "<i4"), rd("cols_name.i32", "<i4")
    sv, xv = s.X, x.X
    lines = ["kind,name,indices,value,lower,upper,violation"]
    for i in range(nr):
        v = max(rlo[i] - sv[i], sv[i] - rup[i], 0.0)
        if v > 1e-6:
            idx = ".".join(labels[k[i]] for k in rk if k[i] > 0)
            lines.append(f"row,{names[rname[i]]},{idx},{sv[i]:.9g},{rlo[i]:.9g},{rup[i]:.9g},{v:.9g}")
    if not rows_only:
        for j in range(nc):
            v = max(clo[j] - xv[j], xv[j] - cup[j], 0.0)
            if v > 1e-6:
                idx = ".".join(labels[k[j]] for k in ck if k[j] > 0)
                lines.append(f"column,{names[cname[j]]},{idx},{xv[j]:.9g},{clo[j]:.9g},{cup[j]:.9g},{v:.9g}")
    open(out, "w").write("\n".join(lines) + "\n")
    print(f"{len(lines) - 1} rows and bounds give way: {out}", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
