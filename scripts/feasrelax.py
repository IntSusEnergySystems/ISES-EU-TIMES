"""Why is a TIMES-OS model infeasible? Gurobi's feasibility relaxation of the model, read from its jacobian GDX
(`python TIMES.py run <case> --no-solve --jacobian --out <folder>` writes <folder>/<case>/<case>.gdx, with TIMES's
names of the equations and variables): every row and bound gets a slack with a unit cost, the LP of the slacks is
solved (barrier), and the rows and bounds that must give way are listed with their names. Run where gurobipy, the GDX
packages (gams.transfer, gamspy_base: TIMES.py installs them for --jacobian) and a Gurobi licence are (nic6).

    python scripts/feasrelax.py <jacobian.gdx> <out.csv> [--threads 26] [--rows-only]

--rows-only: relax the rows only (the bounds stay), a smaller LP, enough when a bound and a row conflict.
"""
import sys
import time

import numpy as np


def main(argv):
    gdx, out = argv[0], argv[1]
    threads = int(argv[argv.index("--threads") + 1]) if "--threads" in argv else 0
    rows_only = "--rows-only" in argv
    import gams.transfer as gt
    import gamspy_base
    import gurobipy as gp
    import scipy.sparse as sp
    from gurobipy import GRB

    t0 = time.time()
    c = gt.Container(gdx, system_directory=gamspy_base.directory)
    num = lambda s: s.astype(str).str[1:].astype(np.int64).to_numpy() - 1           # "e12" / "x12" -> 11
    e, x, A = c["e"].records, c["x"].records, c["A"].records
    ename = c["i"].records.set_index("uni")["element_text"]
    xname = c["j"].records.set_index("uni")["element_text"]
    nr, nc = len(e), len(x)
    rlo, rup = np.empty(nr), np.empty(nr)
    rlo[num(e["i"])], rup[num(e["i"])] = e["lower"].to_numpy(), e["upper"].to_numpy()
    clo, cup = np.empty(nc), np.empty(nc)
    clo[num(x["j"])], cup[num(x["j"])] = x["lower"].to_numpy(), x["upper"].to_numpy()
    M = sp.csr_matrix((A["value"].to_numpy(), (num(A["i"]), num(A["j"]))), shape=(nr, nc))
    print(f"{nr} rows, {nc} columns, {M.nnz} entries ({time.time() - t0:.0f} s)", flush=True)

    m = gp.Model()
    inf = lambda v, s: np.where(np.isfinite(v), v, s * GRB.INFINITY)
    xv = m.addMVar(nc, lb=inf(clo, -1), ub=inf(cup, 1))
    # each row through a slack variable: lo <= A x <= up becomes A x - s = 0, lo <= s <= up
    sv = m.addMVar(nr, lb=inf(rlo, -1), ub=inf(rup, 1))
    m.addConstr(M @ xv - sv == 0)
    m.update()
    allv = m.getVars()
    relax = allv[nc:] if rows_only else allv          # relaxing the bounds of s relaxes the rows
    pen = [1.0] * len(relax)
    print(f"model built ({time.time() - t0:.0f} s); relaxing {len(relax)} bounds", flush=True)
    m.Params.Method, m.Params.Crossover = 2, 0
    if threads:
        m.Params.Threads = threads
    m.feasRelax(0, False, relax, pen, pen, None, None)
    m.optimize()
    print(f"status {m.Status}, total violation {m.ObjVal:.6g} ({time.time() - t0:.0f} s)", flush=True)

    s_, x_ = sv.X, xv.X
    lines = ["kind,name,value,lower,upper,violation"]
    for i in np.nonzero((s_ < rlo - 1e-6) | (s_ > rup + 1e-6))[0]:
        v = max(rlo[i] - s_[i], s_[i] - rup[i])
        lines.append(f'row,"{ename[f"e{i + 1}"]}",{s_[i]:.9g},{rlo[i]:.9g},{rup[i]:.9g},{v:.9g}')
    if not rows_only:
        for j in np.nonzero((x_ < clo - 1e-6) | (x_ > cup + 1e-6))[0]:
            v = max(clo[j] - x_[j], x_[j] - cup[j])
            lines.append(f'column,"{xname[f"x{j + 1}"]}",{x_[j]:.9g},{clo[j]:.9g},{cup[j]:.9g},{v:.9g}')
    open(out, "w").write("\n".join(lines) + "\n")
    print(f"{len(lines) - 1} rows and bounds give way: {out}", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
