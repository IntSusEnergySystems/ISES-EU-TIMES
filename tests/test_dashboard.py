"""The dashboard in TWh: the Sankey's links, balance checks and final energy are the PJ ones / 3.6, the overview's
charts likewise; the "Scenarios & runs" tab's helpers; the app's callbacks run on the converted cases."""
import pandas as pd
import pytest

from conftest import need

import data as D
import sankey as S

CASE, PERIOD = "JRC_BAU_v4", 2030


def flows(case=CASE, period=PERIOD):
    f = D.q(f"SELECT process, commodity, io, sum(value) AS value FROM {D.pq(case, 'flows')} WHERE period = ? GROUP BY ALL", [period])
    return S.annotate(f, D.names(case))


@need(CASE, "flows")
def test_sankey_in_twh_is_pj_over_3_6():
    f = flows()
    pj = S.system_links(f, False, True, unit="PJ")
    twh = S.system_links(f, False, True, unit="TWh")
    key = ["source", "target", "carrier"]
    # (several balance links may share a key: compared by their sums; plain frames: pandas compares attrs on merge)
    tot = lambda d: pd.DataFrame(d.to_dict("list")).groupby(key).value.sum().reset_index()
    m = tot(pj).merge(tot(twh), on=key, suffixes=("_pj", "_twh"))
    assert len(m) == len(tot(pj)) == len(tot(twh)) and len(pj) == len(twh)
    assert (m.value_pj / 3.6 - m.value_twh).abs().max() < 1e-9 * m.value_pj.abs().max()
    assert twh.attrs["unit"] == "TWh" and "TWh" in next(iter(v for k, v in twh.attrs["nodes"].items() if "largest" in v))
    fe_pj = S.final_energy(f, True, unit="PJ").value.sum()
    fe_twh = S.final_energy(f, True, unit="TWh").value.sum()
    assert fe_twh == pytest.approx(fe_pj / 3.6, rel=1e-12)
    ck_pj, ck_twh = S.checks(pj), S.checks(twh)
    assert "TWh" in ck_twh.columns and "PJ" in ck_pj.columns
    a = ck_pj.set_index(["check", "code"])["PJ"]
    b = ck_twh.set_index(["check", "code"])["TWh"]
    common = a.dropna().index.intersection(b.dropna().index)     # (dummy imports of materials have no energy value)
    assert len(common) and ((a[common] / 3.6 - b[common]).abs() <= 0.05 / 3.6 + 0.05 + 1e-9).all()   # both rounded to 0.1


@need(CASE, "flows")
def test_app_callbacks():
    import app
    import studio_tab
    k_pj = app._overview(app.ALL, (CASE,), "PJ")
    k_twh = app._overview(app.ALL, (CASE,), "TWh")
    for i in (2, 3, 4):                                   # electricity, final energy, primary supply
        y_pj = sum(sum(t.y) for t in k_pj[i].data)
        y_twh = sum(sum(t.y) for t in k_twh[i].data)
        assert y_twh == pytest.approx(y_pj / 3.6, rel=1e-9)
        assert "TWh/yr" in k_twh[i].layout.title.text
    fig, note, tbl = app.sk_fig(CASE, PERIOD, app.ALL, "sys", None, 0.5, "TWh")
    assert "(TWh/yr)" in fig.layout.title.text and "TWh per year" in note
    fig, note, _ = app.sk_fig(CASE, PERIOD, app.ALL, "com", "ELCHIG", 0.5, "TWh")
    assert "in TWh per year" in note
    info, fig, tbl = app.rs_fig([CASE], "VAR_FOut", app.ALL, ["ELCHIG"], None, None, None, "process", "bar", "TWh")
    assert "TWh" in fig.layout.title.text
    info, fig2, _ = app.rs_fig([CASE], "VAR_FOut", app.ALL, ["ELCHIG"], None, None, None, "process", "bar", "PJ")
    assert sum(sum(t.y) for t in fig.data) == pytest.approx(sum(sum(t.y) for t in fig2.data) / 3.6, rel=1e-9)
    assert len(app.refresh_cases("st")[0]) >= 1
    assert studio_tab.scenario_rows() and isinstance(studio_tab.run_rows(), list)


def test_in_unit_prices_and_activities():
    import app
    names = pd.DataFrame({"kind": ["commodity", "commodity", "process"], "code": ["ELC", "STL", "PP"],
                          "unit": ["PJ", "MT", "PJ"]}).set_index(["kind", "code"])
    df = pd.DataFrame({"commodity": ["ELC", "STL"], "process": ["PP", "PP"], "value": [36.0, 2.0]})
    out = app._in_unit(df, "VAR_FOut", names, "TWh")
    assert list(out.value) == [10.0, 2.0] and list(out.unit) == ["TWh", "MT"]
    out = app._in_unit(df, "EQ_CombalM", names, "TWh")          # MEUR/PJ -> MEUR/TWh: x 3.6
    assert out.value.iloc[0] == pytest.approx(129.6) and out.unit.iloc[0] == "MEUR/TWh"
    out = app._in_unit(df.iloc[:1], "VAR_Act", names, "TWh")
    assert out.value.iloc[0] == 10.0
    assert app._in_unit(df, "VAR_Cap", names, "TWh").value.tolist() == [36.0, 2.0]       # capacities unchanged


def test_progress_and_checks_views():
    import studio_tab
    from studio.checks import Check
    log = "  10   3.0e+07  2.0e+07  1.0e+02 1.0e-01  1.0e+01     5s\n  20   2.5e+07  2.5e+07  1.0e-06 1.0e-07  1.0e-08     9s\n"
    fig = studio_tab.progress_fig(log)
    assert len(fig.data) == 2 and list(fig.data[0].x) == [10, 20]
    view = studio_tab.checks_view([Check("C99", "t", "warning", "why", "fix", pd.DataFrame({"a": [1.5]}), "s"),
                                   Check("C98", "u", "error", "why", "fix")])
    assert len(view.children) == 2
