"""studio.checks on the cases of this project: what each check finds in the published case, that the corrected
cases fixed it, and how well C03 foresaw the dummy imports of v3 (README section 8.3)."""
import duckdb
import pandas as pd
import pytest

from conftest import ROOT, need
from studio import checks, scenarios


def run(name):
    return {c.id: c for c in checks.run(scenarios.load(name))}


@need("JRC_BAU")
def test_published_case():
    c = run("JRC_BAU")
    assert c["C01"].status == "error" and set(c["C01"].rows.process) == {"IMPDUCZ"} and len(c["C01"].rows) == 31
    assert c["C02"].count == 0
    c03 = c["C03"].rows.set_index(["region", "commodity"])
    assert c03.loc[("IT", "R_ES-FL-SPCOOL"), "shortfall"] == pytest.approx(1.4414, abs=1e-3)   # v3: 1.441 PJ of dummy
    assert c03.loc[("CH", "ROEL"), "shortfall"] == pytest.approx(1.2863, abs=1e-3)
    assert c["C06"].count > 300 and set(c["C06"].rows.file) == {"zatemp_calibration.dd"}
    assert c["C07"].rows.total.max() == pytest.approx(1.782, abs=1e-3)                        # "up to 178 %"
    assert c["C08"].rows.loc[c["C08"].rows.param == "COM_BNDNET", "bounds"].iloc[0] > 0
    assert set(c["C10"].rows.process) >= {"IMPNRGZ", "IMPDEMZ", "IMPMATZ"}


@need("JRC_BAU_v4")
def test_corrected_case():
    c = run("JRC_BAU_v4")
    assert c["C01"].count == 0                      # IMPDUCZ has a cost (C1)
    assert c["C06"].count == 0                      # the production floors are dropped (C2)
    assert c["C07"].count < 20                      # the base.dd CHP vintages are corrected (C4)
    assert c["C03"].rows.shortfall.sum() < 0.01     # the existing stocks are scaled (C6)


@need("JRC_BAU")
@need("JRC_BAU_v3", "results")
def test_c03_foresees_the_v3_dummy_imports():
    """of the base-year shortfalls C03 lists, nearly all were met by a dummy import in the v3 run (precision); the
    ones it cannot see are input chains (README 8.3)"""
    f = run("JRC_BAU")["C03"].rows
    d = duckdb.sql(f"""SELECT DISTINCT upper(region) AS region, upper(commodity) AS commodity
                       FROM read_parquet('{ROOT}/data/JRC_BAU_v3/results.parquet') WHERE attribute = 'VAR_FOut'
                       AND process IN ('IMPNRGZ', 'IMPDEMZ', 'IMPMATZ') AND period = '{checks.Data(scenarios.load('JRC_BAU').data_dir()).base}'
                       AND value > 1e-6""").df()
    hits = f.merge(d, on=["region", "commodity"])
    assert len(f) >= 30 and len(hits) / len(f) >= 0.95
    assert f[~f.set_index(["region", "commodity"]).index.isin(hits.set_index(["region", "commodity"]).index)].shortfall.sum() < 0.01


@need("JRC_BAU")
def test_text_report():
    s = scenarios.load("JRC_BAU")
    txt = checks.text_report(s, checks.run(s, only=["C01", "C02"]))
    assert "[ERROR] C01" in txt and "[  ok ] C02" in txt and "IMPDUCZ free in 31 regions" in txt


def test_c11_capacity_fixed_below_an_earlier_fixed_capacity(tmp_path):
    """the infeasibility of the first regeneration of JRC_BAU (docs/data/phase0.md): a line fixed at 1.5 in 2010
    and at 0 in 2015, while new capacity lives 40 years"""
    rows = [("COM_PROJ", "AT", "2010", "DEM", None, 1.0), ("CAP_BND", "AT", "2010", "LINE", "FX", 1.5),
            ("CAP_BND", "AT", "2015", "LINE", "FX", 0.0), ("NCAP_TLIFE", "AT", "2010", "LINE", None, 40.0),
            ("CAP_BND", "AT", "2010", "OLD", "FX", 2.0), ("CAP_BND", "AT", "2050", "OLD", "UP", 0.0),
            ("NCAP_TLIFE", "AT", "2010", "OLD", None, 20.0)]
    p = pd.DataFrame([{"param": a, "file": "x.dd", "seq": i, "ndim": 4, "d1": r, "d2": y, "d3": c, "d4": bd,
                       "d5": None, "d6": None, "d7": None, "d8": None, "value": v}
                      for i, (a, r, y, c, bd, v) in enumerate(rows)])
    p.to_parquet(tmp_path / "inputs_params.parquet")
    pd.DataFrame([{"set": "PRC", "file": "x.dd", "seq": 0, "ndim": 1, "d1": "LINE", "d2": None, "d3": None,
                   "d4": None, "d5": None, "d6": None, "d7": None, "d8": None, "text": ""}]).to_parquet(
        tmp_path / "inputs_sets.parquet")
    c = checks.c11_capacity_drops(checks.Data(tmp_path))
    assert list(c.rows.process) == ["LINE"]         # OLD's bound falls after its 20-year life: fine
    assert c.rows.iloc[0][["first_year", "later_year", "later_value"]].tolist() == [2010, 2015, 0.0]


def _tables(tmp_path, params, sets):
    pd.DataFrame([{"param": a, "file": "x.dd", "seq": i, "ndim": 4, "d1": r, "d2": y, "d3": c, "d4": bd,
                   "d5": None, "d6": None, "d7": None, "d8": None, "value": v}
                  for i, (a, r, y, c, bd, v) in enumerate(params)]).to_parquet(tmp_path / "inputs_params.parquet")
    pd.DataFrame([{"set": s, "file": "x.dd", "seq": i, "ndim": 4, "d1": a, "d2": b, "d3": c, "d4": d,
                   "d5": None, "d6": None, "d7": None, "d8": None, "text": ""}
                  for i, (s, a, b, c, d) in enumerate(sets)]).to_parquet(tmp_path / "inputs_sets.parquet")
    return checks.Data(tmp_path)


@pytest.mark.parametrize("blocked", [True, False])
def test_c03_base_year_investment_bound(tmp_path, blocked):
    """v5's run folders forbid new capacity in the base year with NCAP_BND(r, 2019, p, UP) = 0 (run_folder.py
    base_year_bounds), not with NCAP_START: a new technology so bounded is no way out of a short stock (the 2019 cooking
    dummies of the twenty-sixth v5 solve, docs/data/phase1.md section 71)"""
    params = [("COM_PROJ", "AT", "2019", "DEM", None, 10.0), ("PRC_RESID", "AT", "2019", "OLD", None, 5.0),
              ("NCAP_COST", "AT", "2019", "NEW", None, 100.0)]
    if blocked:
        params.append(("NCAP_BND", "AT", "2019", "NEW", "UP", 0.0))
    sets = [("TOP", "AT", "OLD", "DEM", "OUT"), ("TOP", "AT", "NEW", "DEM", "OUT"),
            ("PRC_ACTUNT", "AT", "OLD", "DEM", None), ("PRC_ACTUNT", "AT", "NEW", "DEM", None)]
    c = checks.c03_base_year_stock(_tables(tmp_path, params, sets))
    if blocked:
        assert c.rows[["region", "commodity", "shortfall"]].values.tolist() == [["AT", "DEM", 5.0]]
    else:
        assert c.count == 0
