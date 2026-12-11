"""Runs: started on a backend, followed, stopped, fetched; one JSON record each in runs/registry/.

A backend is a script (backends/<name>.sh, declared in studio.toml) with one verb per action; the contract is in
backends/TEMPLATE.sh. The studio passes the scenario's settings in the environment (STUDIO_*), reads the lines
"KEY value" the script prints, and keeps the record of each run.
"""
import datetime as dt
import json
import os
import re
import subprocess
from pathlib import Path

from . import config, scenarios

STATES = ("PENDING", "RUNNING", "DONE", "FAILED", "CANCELLED", "UNKNOWN")
BARRIER = re.compile(r"^\s*(\d+)\s+([-+0-9.eE]+)\s+([-+0-9.eE]+)\s+([0-9.eE+-]+)\s+([0-9.eE+-]+)\s+([0-9.eE+-]+)\s+(\d+)s")


def registry() -> Path:
    p = config.path("runs") / "registry"
    p.mkdir(parents=True, exist_ok=True)
    return p


def save(rec: dict) -> dict:
    (registry() / f"{rec['run_id']}.json").write_text(json.dumps(rec, indent=1))
    return rec


def all_runs() -> list[dict]:
    recs = [json.loads(p.read_text()) for p in registry().glob("*.json")]
    return sorted(recs, key=lambda r: r["submitted"], reverse=True)


def get(ref: str) -> dict:
    """a run by its id, or the last run of a scenario, or "last" """
    recs = all_runs()
    for r in recs:
        if r["run_id"] == ref:
            return r
    for r in recs:
        if ref == "last" or r["scenario"] == ref:
            return r
    raise SystemExit(f"no run {ref}; `studio runs` lists them")


def backend(name: str) -> dict:
    b = config.backends().get(name)
    if not b:
        raise SystemExit(f"no backend {name} in studio.toml (there are: {', '.join(config.backends())})")
    return b


def call(rec_or_backend, verb: str, *args, env: dict | None = None, timeout: int = 120, stream: bool = False):
    """run a verb of the backend script; -> (exit code, output). stream: the output goes to the terminal"""
    name = rec_or_backend["backend"] if isinstance(rec_or_backend, dict) else rec_or_backend
    b = backend(name)
    script = config.ROOT / b["script"]
    e = dict(os.environ)
    e.update({k: str(v) for k, v in b.get("env", {}).items()})
    e["STUDIO_ROOT"] = str(config.ROOT)
    e["STUDIO_RUNS"] = str(config.path("runs"))
    if isinstance(rec_or_backend, dict):
        e["STUDIO_JOB"] = str(rec_or_backend.get("job", ""))
        e["STUDIO_CASE"] = rec_or_backend["case"]
    e.update({k: str(v) for k, v in (env or {}).items()})
    if stream:
        return subprocess.run(["bash", str(script), verb, *map(str, args)], env=e, cwd=config.ROOT).returncode, ""
    p = subprocess.run(["bash", str(script), verb, *map(str, args)], env=e, cwd=config.ROOT,
                       capture_output=True, text=True, timeout=timeout)
    return p.returncode, p.stdout + (("\n" + p.stderr) if p.returncode and p.stderr else "")


def fields(out: str) -> dict:
    d = {}
    for ln in out.splitlines():
        m = re.match(r"^([A-Z_]+)\s+(.*)$", ln)
        if m:
            d[m.group(1)] = m.group(2).strip()
    return d


def start(name: str, on: str, options: list | None = None, solver: str | None = None, cpus: int | None = None,
          time: str | None = None, dry: bool = False, env: dict | None = None) -> dict:
    s = scenarios.load(name)
    case_dir = scenarios.build(s)
    st = s.solve_settings()
    st["env"] = {**st["env"], **(env or {})}                 # the run's own (studio run --env), over the scenario's
    if solver and solver != st["solver"]:
        st["solver"], st["options"] = solver, []          # the scenario's options are for its own solver
    opts = list(st["options"]) + list(options or [])
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    rec = {"run_id": f"{name}-{stamp}", "scenario": name, "case": case_dir.name, "case_dir": str(case_dir),
           "backend": on, "solver": st["solver"], "options": opts, "env": st["env"],
           "cpus": cpus or st["cpus"], "time": time or st["time"], "submitted": dt.datetime.now().isoformat(timespec="seconds"),
           "state": "PENDING", "job": ""}
    env = {"STUDIO_SOLVER": rec["solver"], "STUDIO_SOLVER_OPTIONS": " ".join(opts), "STUDIO_CPUS": rec["cpus"],
           "STUDIO_TIME": rec["time"], "STUDIO_ENV": " ".join(f"{k}={v}" for k, v in st["env"].items())}
    if dry:
        rec["dry_run_env"] = env
        return rec
    code, out = call(on, "start", rec["run_id"], case_dir, env=env, timeout=1800)
    f = fields(out)
    if code or "JOB" not in f:
        raise SystemExit(f"backend {on} could not start {name}:\n{out}")
    rec["job"] = f["JOB"]
    return save(rec)


def status(ref: str, refresh: bool = True) -> dict:
    rec = get(ref)
    if not refresh or (rec.get("state") in ("DONE", "FAILED", "CANCELLED") and rec.get("verdict")):
        return rec
    code, out = call(rec, "status", rec["run_id"], timeout=90)
    f = fields(out)
    if code == 0 and f.get("STATE") in STATES:
        rec.update({"state": f["STATE"], "stage": f.get("STAGE", ""), "progress": f.get("PROGRESS", ""),
                    "verdict": f.get("VERDICT", rec.get("verdict", "")), "checked": dt.datetime.now().isoformat(timespec="seconds")})
        if f.get("OBJECTIVE"):
            rec["objective"] = float(f["OBJECTIVE"])
        save(rec)
    else:
        rec["error"] = out.strip()[-500:]
    return rec


def barrier(progress: str) -> dict | None:
    """the fields of a line of Gurobi's barrier log (iteration, objectives, infeasibilities, time)"""
    m = BARRIER.search(progress or "")
    if not m:
        return None
    it, p, d, pi, di, c, t = m.groups()
    p, d = float(p), float(d)
    return {"iteration": int(it), "primal": p, "dual": d, "gap": abs(p - d) / max(abs(p), 1.0),
            "primal_inf": float(pi), "dual_inf": float(di), "compl": float(c), "seconds": int(t)}


def log(ref: str, lines: int = 60, follow: bool = False, which: str = "solver") -> str:
    rec = get(ref)
    if follow:
        call(rec, "follow", rec["run_id"], which, stream=True)
        return ""
    return call(rec, "log", rec["run_id"], lines, which, timeout=60)[1]


def stop(ref: str, hard: bool = False) -> str:
    rec = get(ref)
    code, out = call(rec, "stop", rec["run_id"], "--hard" if hard else "--soft", timeout=120)
    rec["stop_requested"] = "hard" if hard else "soft"
    save(rec)
    return out


def fetch(ref: str, as_case: str | None = None, db3: bool = False) -> dict:
    """copy the run's results here (runs/<run_id>/) and convert them, with the run folder's inputs, for the dashboard
    (data/<scenario> or data/<as_case>)"""
    rec = get(ref)
    dest = config.path("runs") / rec["run_id"]
    dest.mkdir(parents=True, exist_ok=True)
    code, out = call(rec, "fetch", rec["run_id"], dest, env={"FETCH_DB3": "1" if db3 else "0"}, timeout=3600)
    if code:
        raise SystemExit(f"fetch failed:\n{out}")
    target = config.path("data") / (as_case or rec["scenario"])
    import_results(Path(rec["case_dir"]), dest, target)
    rec["fetched_to"] = str(target)
    rep = next(dest.glob("report_*.json"), None)
    if rep:
        j = json.loads(rep.read_text())
        obj = (j.get("julia") or {}).get("objective")
        if isinstance(obj, (int, float)):
            rec["objective"] = float(obj)
    return save(rec)


def import_results(case_dir: Path, results: Path | None, target: Path) -> None:
    py, sc = config.python(), config.ROOT / "scripts"
    env = dict(os.environ, TMPDIR=str(config.path("tmp")))
    subprocess.run([py, str(sc / "dd2parquet.py"), str(case_dir), str(target)], check=True, env=env)
    subprocess.run([py, str(sc / "build_names.py"), str(target)], check=True, env=env)
    if results is not None and any(results.glob("*.vd")):
        subprocess.run([py, str(sc / "vd2parquet.py"), str(results), str(target)], check=True, env=env)


def verify(ref: str) -> tuple[bool, str]:
    """the run's objective against the scenario's [reference]"""
    rec = get(ref)
    s = scenarios.load(rec["scenario"])
    ref_obj, tol = s.reference.get("objective"), float(s.reference.get("tolerance", 1e-6))
    obj = rec.get("objective")
    if ref_obj is None or obj is None:
        return False, f"{rec['run_id']}: objective {obj}, reference {ref_obj}: nothing to compare"
    rel = abs(obj - ref_obj) / max(abs(ref_obj), 1.0)
    ok = rel <= tol
    return ok, (f"{rec['run_id']}: objective {obj:,.6f}, reference {ref_obj:,.6f} ({s.reference.get('run', '')}), "
                f"relative difference {rel:.2e} {'<=' if ok else '>'} {tol:g}: {'SAME' if ok else 'DIFFERENT'}")
