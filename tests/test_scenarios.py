"""studio.scenarios: the catalogue, the chain of bases and their solve settings, building a derived run folder with
parameter overrides (TWh converted to the model's PJ), a new scenario."""
import pytest

from conftest import ROOT
from studio import config, scenarios


def test_catalogue_loads_and_chains():
    names = {s.name for s in scenarios.catalogue()}
    assert {"JRC_BAU", "JRC_NetZero", "JRC_BAU_v4", "JRC_NetZero_v4", "DemoS_012"} <= names
    v4 = scenarios.load("JRC_NetZero_v4")
    assert [s.name for s in scenarios.chain(v4)] == ["JRC_NetZero_v4", "JRC_NetZero"]
    st = v4.solve_settings()
    assert st["options"][-1] == "Seed=7" and st["cpus"] == 48
    assert st["env"] == {"TIMES_GRB_TINY": "1e-12", "TIMES_GRB_INF": "9.99e6"}
    assert scenarios.load("JRC_BAU").solve_settings()["env"] == {"TIMES_GRB_TINY": "0", "TIMES_GRB_INF": "0"}
    assert scenarios.load("JRC_BAU").case_dir() == ROOT / "TIMES-OS-models" / "JRC-EU-TIMES" / "JRC_BAU"
    with pytest.raises(SystemExit):
        scenarios.load("no_such_scenario")


def test_settings_of_a_derived_scenario_come_from_its_base(studio_tmp):
    f = scenarios.new("Demo_child", "DemoS_012", "a child")
    s = scenarios.load("Demo_child")
    assert f.exists() and s.base == "DemoS_012"
    assert s.solve_settings()["solver"] == "highs"          # the base's, not studio.toml's gurobi


def test_build_with_overrides_in_twh(studio_tmp):
    ov = studio_tmp["scenarios"] / "ov.csv"
    ov.write_text("parameter,indices,value,unit,comment\n"
                  "COM_PROJ,REG1.2030.DCSH,300,TWh,a demand\n"
                  "# NCAP_COST,REG1.2030.X,1,,a comment line\n"
                  "ACT_COST,REG1.2020.IMPNRGZ.CUR,5,MEUR/TWh,a price per TWh\n"
                  "NCAP_BND,REG1.2030.ELCTNUC.UP,2,,no unit: as given\n")
    f = scenarios.new("Demo_ov", "DemoS_012", "test", str(ov))
    d = scenarios.build(scenarios.load("Demo_ov"), quiet=True)
    dd = (d / "zz_overrides.dd").read_text()
    assert "'REG1'.2030.'DCSH' 1080.0" in dd                       # 300 TWh = 1080 PJ
    assert "'REG1'.2020.'IMPNRGZ'.'CUR' 1.3888888888888888" in dd  # 5 MEUR/TWh = 1.389 MEUR/PJ
    assert "'REG1'.2030.'ELCTNUC'.'UP' 2.0" in dd
    assert "NCAP_COST" not in dd and "!" not in dd                  # comments skipped; no GAMS ! comments
    run = (d / "demo_ov.run").read_text()
    assert run.count("$BATINCLUDE zz_overrides.dd") == 1 and "$SET RUN_NAME 'demo_ov'" in run
    assert run.index("$BATINCLUDE zz_overrides.dd") > run.index("$BATINCLUDE refinery.dd")
    assert not (d / "expected.json").exists()                       # the base's published result is not carried
    assert (d / "base.dd").is_symlink() and (d / "base.dd").resolve() == (ROOT / "TIMES-OS/models/DemoS_012/base.dd").resolve()
    assert scenarios.load("Demo_ov").built()
    assert f.read_text().startswith('description = "test"')


def test_bad_overrides_are_refused(studio_tmp):
    bad = studio_tmp["scenarios"] / "bad.csv"
    bad.write_text("parameter,indices,value,unit,comment\nCOM_PROJ,REG1.2030.DCSH,lots,,\n")
    with pytest.raises(SystemExit, match="not a number"):
        scenarios.read_overrides([bad])
    with pytest.raises(SystemExit):
        scenarios.new("bad name!", "DemoS_012")
    with pytest.raises(SystemExit):
        scenarios.new("Demo_x", "no_such_base")


def test_derived_case_rebuilt_when_its_inputs_change(studio_tmp):
    """a derived run folder is rebuilt when its overrides or its base's run folder are newer than it: the base-year
    debugging case JRC_BAU_v5_fast must follow each regeneration of JRC_BAU_v5 (docs/data/phase1.md section 71)"""
    import os
    scenarios.new("Demo_st", "DemoS_012", "test")
    s = scenarios.load("Demo_st")
    run = scenarios._run_file(scenarios.build(s, quiet=True))
    t0 = run.stat().st_mtime
    assert scenarios.build(s, quiet=True) and run.stat().st_mtime == t0          # nothing changed: kept
    ov = studio_tmp["scenarios"] / "Demo_st" / "overrides.csv"
    ov.write_text("parameter,indices,value,unit,comment\nNCAP_BND,REG1.2030.ELCTNUC.UP,2,,\n")
    os.utime(ov, (t0 + 10, t0 + 10))
    d = scenarios.build(s, quiet=True)
    assert "'REG1'.2030.'ELCTNUC'.'UP' 2.0" in (d / "zz_overrides.dd").read_text()
