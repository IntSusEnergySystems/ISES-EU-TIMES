"""The studio's command line: ./studio.sh <command> ...  (./studio.sh <command> --help for its options)

  scenarios                                   the scenarios, whether they are built, have data, their last run
  show <scenario>                             its definition, its chain of bases, its solve settings
  new <name> --base <scenario> [--description <text>] [--overrides <csv>]
                                              a new scenario derived from another, with a CSV of parameter overrides
  build <scenario> [--force]                  its run folder (cases/<name>/; the bases first)
  check <scenario> [--json] [--only <id,...>] the pre-run checks: what will make it infeasible, or use dummies/penalties
  run <scenario> --on <backend> [--option k=v ...] [--env K=v ...] [--solver s] [--cpus n] [--time d-hh:mm:ss] [--dry-run]
  batch <scenario> ... --on <backend>         start several
  runs [--refresh]                            the runs, newest first
  status <run>                                state, stage, last line of the solver's log, verdict
  log <run> [-n N] [-f] [--console]           the solver's log (or the console's); -f follows it live
  stop <run> [--hard]                         interrupt the solver (keeps its best point) or kill the run
  fetch <run> [--as <name>] [--db3]           copy the results here and convert them for the dashboard
  verify <run>                                its objective against the scenario's [reference]
<run> is a run id, a scenario name (its last run) or "last". Backends: studio.toml [backends.*].
"""
import argparse
import json
import sys

from . import checks, config, runs, scenarios


def _scenarios(a):
    last = {}
    for r in runs.all_runs():
        last.setdefault(r["scenario"], r)
    print(f"{'scenario':22} {'built':6} {'data':8} {'last run':40} description")
    for s in scenarios.catalogue():
        d = s.data_dir()
        data = "results" if (d / "results.parquet").exists() else ("inputs" if (d / "inputs_params.parquet").exists() else "-")
        r = last.get(s.name)
        rr = f"{r['run_id'][len(s.name) + 1:]} {r['backend']} {r.get('state', '')}" if r else "-"
        print(f"{s.name:22} {'yes' if s.built() else 'no':6} {data:8} {rr:40} {s.description[:70]}")


def _show(a):
    s = scenarios.load(a.scenario)
    print(s.file.read_text())
    print("chain:", " <- ".join(x.name for x in scenarios.chain(s)))
    print("run folder:", s.case_dir(), "(built)" if s.built() else "(not built)")
    print("solve:", json.dumps(s.solve_settings()))


def _new(a):
    f = scenarios.new(a.name, a.base, a.description or "", a.overrides)
    print(f"{f} written; fill in {config.path('scenarios') / a.name / 'overrides.csv'}, then `studio check {a.name}`")


def _build(a):
    scenarios.build(scenarios.load(a.scenario), force=a.force)


def _check(a):
    s = scenarios.load(a.scenario)
    res = checks.run(s, only=a.only.split(",") if a.only else None)
    if a.json:
        print(json.dumps([c.as_dict() for c in res], indent=1, default=str))
    else:
        print(checks.text_report(s, res))
    return 1 if any(c.severity == "error" and c.count for c in res) else 0


def _run(a):
    r = runs.start(a.scenario, a.on, a.option, a.solver, a.cpus, a.time, dry=a.dry_run,
                   env=dict(e.split("=", 1) for e in a.env))
    if a.dry_run:
        print(json.dumps(r, indent=1))
    else:
        print(f"{r['run_id']} started on {r['backend']} (job {r['job']}); follow it with `studio status {r['run_id']}` "
              f"or `studio log -f {r['run_id']}`")


def _batch(a):
    for n in a.scenarios:
        _run(argparse.Namespace(scenario=n, on=a.on, option=a.option, solver=None, cpus=None, time=None, dry_run=False))


def _runs(a):
    for r in runs.all_runs():
        if a.refresh and r.get("state") in ("PENDING", "RUNNING", "UNKNOWN"):
            r = runs.status(r["run_id"])
        obj = f"{r['objective']:,.0f}" if r.get("objective") else ""
        b = runs.barrier(r.get("progress", ""))
        what = r.get("verdict") or " ".join(x for x in (r.get("stage", ""), f"it. {b['iteration']}, gap {b['gap']:.1e}" if b else "") if x)
        print(f"{r['run_id']:38} {r['backend']:6} {r.get('state', ''):9} {obj:>14}  {what[:70]}")


def _status(a):
    r = runs.status(a.run)
    for k in ("run_id", "scenario", "backend", "job", "state", "stage", "progress", "verdict", "objective", "error"):
        if r.get(k) not in (None, ""):
            print(f"{k:10} {r[k]}")
    b = runs.barrier(r.get("progress", ""))
    if b:
        print(f"{'barrier':10} iteration {b['iteration']}, relative gap {b['gap']:.1e}, primal infeasibility "
              f"{b['primal_inf']:.1e}, {b['seconds']} s")


def _log(a):
    out = runs.log(a.run, a.n, a.follow, "console" if a.console else "solver")
    if out:
        print(out, end="" if out.endswith("\n") else "\n")


def _stop(a):
    print(runs.stop(a.run, a.hard))


def _fetch(a):
    r = runs.fetch(a.run, a.as_case, a.db3)
    print(f"{r['run_id']}: results in runs/{r['run_id']}/, dashboard data in {r['fetched_to']}"
          + (f"; objective {r['objective']:,.6f}" if r.get("objective") else ""))


def _verify(a):
    ok, msg = runs.verify(a.run)
    print(msg)
    return 0 if ok else 1


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="studio", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("scenarios").set_defaults(f=_scenarios)
    x = sub.add_parser("show"); x.add_argument("scenario"); x.set_defaults(f=_show)
    x = sub.add_parser("new"); x.add_argument("name"); x.add_argument("--base", required=True)
    x.add_argument("--description"); x.add_argument("--overrides"); x.set_defaults(f=_new)
    x = sub.add_parser("build"); x.add_argument("scenario"); x.add_argument("--force", action="store_true"); x.set_defaults(f=_build)
    x = sub.add_parser("check"); x.add_argument("scenario"); x.add_argument("--json", action="store_true")
    x.add_argument("--only"); x.set_defaults(f=_check)
    x = sub.add_parser("run"); x.add_argument("scenario"); x.add_argument("--on", required=True)
    x.add_argument("--option", action="append", default=[], help="a solver option name=value (repeat)")
    x.add_argument("--env", action="append", default=[],
                   help="an environment variable NAME=value for the run, over the scenario's (repeat): e.g. "
                        "TIMES_POINTS=<an earlier run's result folder> for a case with FIXBOH")
    x.add_argument("--solver", help="another solver than the scenario's (its options are then not used)")
    x.add_argument("--cpus", type=int); x.add_argument("--time"); x.add_argument("--dry-run", action="store_true")
    x.set_defaults(f=_run)
    x = sub.add_parser("batch"); x.add_argument("scenarios", nargs="+"); x.add_argument("--on", required=True)
    x.add_argument("--option", action="append", default=[]); x.set_defaults(f=_batch)
    x = sub.add_parser("runs"); x.add_argument("--refresh", action="store_true"); x.set_defaults(f=_runs)
    x = sub.add_parser("status"); x.add_argument("run"); x.set_defaults(f=_status)
    x = sub.add_parser("log"); x.add_argument("run"); x.add_argument("-n", type=int, default=60)
    x.add_argument("-f", "--follow", action="store_true"); x.add_argument("--console", action="store_true"); x.set_defaults(f=_log)
    x = sub.add_parser("stop"); x.add_argument("run"); x.add_argument("--hard", action="store_true"); x.set_defaults(f=_stop)
    x = sub.add_parser("fetch"); x.add_argument("run"); x.add_argument("--as", dest="as_case")
    x.add_argument("--db3", action="store_true"); x.set_defaults(f=_fetch)
    x = sub.add_parser("verify"); x.add_argument("run"); x.set_defaults(f=_verify)
    a = p.parse_args(argv)
    return a.f(a) or 0


if __name__ == "__main__":
    sys.exit(main())
