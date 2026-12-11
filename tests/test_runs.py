"""studio.runs with a fake backend (tests/fake_backend.sh): start with the scenario's settings, status read through
backends/lib.sh, log, stop, fetch and verify; the CLI on top; and lib.sh's TIMES-OS command line."""
import json
import os
import subprocess

from conftest import ROOT
from studio import cli, runs


def test_lifecycle(studio_tmp):
    rec = runs.start("DemoS_012", "fake", ["presolve=off"])
    assert rec["job"] == "4242" and rec["state"] == "PENDING"
    args = (studio_tmp["runs"] / rec["run_id"] / "args").read_text()
    assert "solver=highs" in args and "options=presolve=off" in args and "cpus=4" in args and "fake=1" in args
    st = runs.status(rec["run_id"])
    assert st["state"] == "DONE" and st["stage"] == "finished"
    assert st["verdict"].startswith("SOLVED") and st["objective"] == 25271809.42808876
    b = runs.barrier(st["progress"])
    assert b["iteration"] == 20 and b["gap"] < 1e-8 and b["seconds"] == 9
    assert "2.52718094e+07" in runs.log("DemoS_012", 2)
    assert runs.log("last", 5, which="console").startswith("console of")
    ok, msg = runs.verify("DemoS_012")
    assert ok and "SAME" in msg
    assert "stopped (--soft)" in runs.stop(rec["run_id"])
    assert runs.get(rec["run_id"])["stop_requested"] == "soft"
    got = runs.fetch(rec["run_id"])
    assert (studio_tmp["runs"] / rec["run_id"] / "report_DemoS_012.txt").exists()
    assert (studio_tmp["data"] / "DemoS_012" / "inputs_params.parquet").exists()     # the dashboard's input tables
    assert got["fetched_to"].endswith("DemoS_012")
    saved = json.loads((studio_tmp["runs"] / "registry" / f"{rec['run_id']}.json").read_text())
    assert saved["state"] == "DONE"


def test_cli(studio_tmp, capsys):
    assert cli.main(["run", "DemoS_012", "--on", "fake", "--option", "Seed=1"]) == 0
    assert cli.main(["status", "last"]) == 0
    out = capsys.readouterr().out
    assert "state      DONE" in out and "barrier    iteration 20" in out
    assert cli.main(["verify", "DemoS_012"]) == 0
    assert cli.main(["run", "DemoS_012", "--on", "fake", "--solver", "gurobi", "--dry-run"]) == 0
    dry = capsys.readouterr().out
    assert '"STUDIO_SOLVER": "gurobi"' in dry and '"STUDIO_SOLVER_OPTIONS": ""' in dry    # the highs options dropped
    assert cli.main(["runs"]) == 0 and "DemoS_012-" in capsys.readouterr().out


def lib(fn: str, *args: str, env=None) -> str:
    cmd = f'source {ROOT}/backends/lib.sh; {fn} "$@"'
    return subprocess.run(["bash", "-c", cmd, "x", *args], capture_output=True, text=True, check=True,
                          env={**os.environ, **(env or {})}).stdout


def test_times_args():
    g = lib("times_args", "/c", "/o", "40", env={"STUDIO_SOLVER": "gurobi", "STUDIO_SOLVER_OPTIONS": "Method=2 Seed=7"})
    assert g.split("\n")[:-1] == ["run", "/c", "--solve", "--out", "/o", "--gurobi", "--threads", "40",
                                   "--solver-option", "Method=2", "--solver-option", "Seed=7"]
    h = lib("times_args", "/c", "/o", "4", env={"STUDIO_SOLVER": "highs", "STUDIO_SOLVER_OPTIONS": "presolve=off"})
    assert "--highs-option\npresolve=off" in h and "--gurobi" not in h


def test_run_status_stages(tmp_path):
    r = tmp_path / "case"
    r.mkdir()
    assert "STAGE starting" in lib("run_status", str(r))
    (tmp_path / "console.log").write_text("x")
    assert "STAGE preprocessing" in lib("run_status", str(r), str(tmp_path / "console.log"))
    (r / "julia.log").write_text("building\n")
    assert "STAGE building the equations" in lib("run_status", str(r))
    (r / "gamslp.log").write_text("  12   1.0e+07  9.0e+06  1.0e+00 1.0e-01  1.0e+00    30s\n")
    out = lib("run_status", str(r))
    assert "STAGE solving" in out and "PROGRESS   12" in out and "VERDICT" not in out


def test_cluster_runs_get_their_own_case_copy(tmp_path):
    """The cluster backend copied a run folder to studio/cases/<folder name>: the BAU and NetZero folders are both named
    "case", so NetZero's submission (rsync --delete) replaced the files of a BAU run still pending on nic5, which then
    solved the NetZero data (the forty-eighth BAU full solve: 42.21 M, NetZero's objective and UC slack;
    docs/data/phase1.md section 113). Each run now gets studio/cases/<run_id>/<folder name>."""
    import os
    import subprocess
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    bin_, log = tmp_path / "bin", tmp_path / "calls.log"
    bin_.mkdir()
    (bin_ / "ssh").write_text(f"""#!/bin/bash
echo "ssh $*" >> {log}
if [ "$1" = "-G" ]; then echo "controlmaster auto"; fi
case "$*" in *sbatch*) echo 4242 ;; esac
cat > /dev/null
""")
    (bin_ / "rsync").write_text(f'#!/bin/bash\necho "rsync $*" >> {log}\n')
    for f in ("ssh", "rsync"):
        os.chmod(bin_ / f, 0o755)
    env = {**os.environ, "PATH": f"{bin_}:{os.environ['PATH']}", "NIC6_ROOT": "/scratch/x", "NIC6_HOST": "nic5",
           "STUDIO_SOLVER": "gurobi", "STUDIO_CPUS": "4"}
    for run, case in (("JRC_BAU_v5-1", tmp_path / "bau" / "case"), ("JRC_NetZero_v5-1", tmp_path / "nz" / "case")):
        case.mkdir(parents=True)
        out = subprocess.run(["bash", str(root / "backends" / "nic6.sh"), "start", run, str(case)], env=env,
                             capture_output=True, text=True, timeout=60)
        assert out.returncode == 0 and "JOB 4242" in out.stdout, out.stderr
    calls = log.read_text().splitlines()
    dest = [c.split()[-1] for c in calls if c.startswith("rsync")]
    assert dest == ["nic5:/scratch/x/studio/cases/JRC_BAU_v5-1/case/", "nic5:/scratch/x/studio/cases/JRC_NetZero_v5-1/case/"]
    jobs = [c for c in calls if "cat > /scratch/x/studio/runs/" in c]
    assert len(jobs) == 2


def test_netzero_on_the_bau_base_year(tmp_path):
    """NetZero's foresight moved its 2019 within the calibration corridor (industry's fuels: Finland's bioenergy 42 TWh
    against BAU's 34) and took UC slack there (primary aluminium, the OCGT twins, centralised electricity). Its run file
    now fixes 2019 to the BAU run's solution (TIMES's FIXBOH, LPOINT), solved with that run's result folder in
    TIMES_POINTS (studio run --env); docs/data/phase1.md section 114"""
    from datapipe.veda import run_folder as R
    from studio import runs
    body = "$SET RUN_NAME 'case'\r\nSET MILESTONYR /2019 2020/\r\n"
    out = R.fixboh_lines(body, 2019, "case", "\r\n")
    assert out.splitlines()[1:3] == ["$SET FIXBOH 2019", "$SET LPOINT case"]
    assert R.fixboh_lines(out, 2019, "case", "\r\n") == out                    # once, on a rebuild
    rec = runs.start("JRC_BAU_v5", "nic5", env={"TIMES_POINTS": "/scratch/x/studio/runs/R/case"}, dry=True)
    assert "TIMES_POINTS=/scratch/x/studio/runs/R/case" in rec["dry_run_env"]["STUDIO_ENV"]
    assert rec["env"]["TIMES_POINTS"] == "/scratch/x/studio/runs/R/case"
