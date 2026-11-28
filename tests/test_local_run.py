"""A real run: TIMES-OS's demo model through the studio on this machine (backend "local", HiGHS), verified against
its published objective; a second run killed while it preprocesses. Needs TIMES-OS installed (setup)."""
import time

import pytest

from conftest import ROOT
from studio import runs, scenarios

pytestmark = [pytest.mark.slow,
              pytest.mark.skipif(not (ROOT / "TIMES-OS" / ".venv" / "bin" / "python").exists(), reason="TIMES-OS not set up")]


def wait(run_id, states=("DONE", "FAILED", "CANCELLED"), timeout=600):
    t = time.time()
    while time.time() - t < timeout:
        r = runs.status(run_id)
        if r.get("state") in states:
            return r
        time.sleep(2)
    raise TimeoutError(run_id)


def test_demo_runs_and_verifies(studio_tmp):
    rec = runs.start("DemoS_012", "local")
    r = wait(rec["run_id"])
    assert r["state"] == "DONE" and r["verdict"].startswith("SAME OBJECTIVE")
    ok, msg = runs.verify(rec["run_id"])
    assert ok, msg
    assert "Objective value" in runs.log(rec["run_id"], 400) or "objective" in runs.log(rec["run_id"], 400, which="console")
    got = runs.fetch(rec["run_id"])
    assert (studio_tmp["data"] / "DemoS_012" / "results.parquet").exists() and got["objective"] == pytest.approx(25271809.428, rel=1e-9)


def test_kill_while_preprocessing(studio_tmp):
    (studio_tmp["scenarios"] / "Demo_k.toml").write_text('base = "DemoS_012"\n')
    scenarios.build(scenarios.load("Demo_k"), quiet=True)
    rec = runs.start("Demo_k", "local")
    time.sleep(1)
    runs.stop(rec["run_id"], hard=True)
    r = wait(rec["run_id"], timeout=60)
    assert r["state"] == "CANCELLED"
