"""Shared fixtures. The tests run on this project's own data: those that need a converted case (data/<case>/) or
TIMES-OS installed are skipped when it is not there. Slow tests (a real TIMES-OS run): pytest -m slow."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "dashboard"))


def has_data(case: str, table: str = "inputs_params") -> bool:
    return (ROOT / "data" / case / f"{table}.parquet").exists()


def need(case: str, table: str = "inputs_params"):
    return pytest.mark.skipif(not has_data(case, table), reason=f"data/{case}/{table}.parquet not built")



@pytest.fixture
def studio_tmp(monkeypatch, tmp_path):
    """the studio's folders (scenarios, cases, data, runs, tmp) in a temporary folder, with the scenario DemoS_012
    (TIMES-OS's demo model) in it; the backends of studio.toml plus "fake" (tests/fake_backend.sh)"""
    from studio import config
    demo = ROOT / "TIMES-OS" / "models" / "DemoS_012"
    if not demo.is_dir():
        pytest.skip("TIMES-OS/models/DemoS_012 is not there")
    dirs = {k: tmp_path / k for k in ("scenarios", "cases", "data", "runs", "tmp")}
    for d in dirs.values():
        d.mkdir()
    (dirs["scenarios"] / "DemoS_012.toml").write_text((ROOT / "scenarios" / "DemoS_012.toml").read_text())
    monkeypatch.setattr(config, "path", lambda key: dirs[key])
    monkeypatch.setattr(config, "backends", lambda: {**config.settings()["backends"],
                                                     "fake": {"script": "tests/fake_backend.sh", "env": {"FAKE": "1"}}})
    return dirs
