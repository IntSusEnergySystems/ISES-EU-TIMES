"""JRC-EU-TIMES explorer: inputs (DD files) and results (Veda result files of TIMES-OS) of the model runs.

    .venv/bin/python dashboard/app.py [--port 8050]      then open http://127.0.0.1:8050

Every TIMES code shown (parameter, result attribute, process, commodity, user constraint, index dimension) carries
its meaning: in the dropdown labels ("CODE - description"), in the hover text of the charts, in the table
tooltips, and in the "Look up a code" tab.
"""
import argparse
import re
from functools import lru_cache

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from dash import Dash, Input, Output, State, dash_table, dcc, html, no_update

import data as D
import sankey as S
import studio_tab
from studio import units

ALL = "__ALL__"
app = Dash(__name__, title="JRC-EU-TIMES explorer", suppress_callback_exceptions=True)
server = app.server

CASE_INFO = {
    "JRC_BAU": "Business as usual, DD files as published: reproduces the GAMS objective, but its user constraints "
               "can be violated at no cost (see README)",
    "JRC_NetZero": "Net-zero 2050, DD files as published: reproduces the GAMS objective, but its user constraints "
                   "can be violated at no cost (see README)",
    "JRC_BAU_ucfix": "Business as usual, corrected: violating a user constraint costs 2222 MEUR per unit (recommended)",
    "JRC_NetZero_ucfix": "Net-zero 2050, corrected: violating a user constraint costs 2222 MEUR per unit "
                         "(solved to within 0.01 % of the optimum, see README)",
    "JRC_BAU_v2": "Business as usual, corrected v2: _ucfix plus fixes of data errors found with the energy balance "
                  "(no forced fuel thrown away, CHP efficiencies, infeasible district heat floors; README section 4)",
    "JRC_NetZero_v2": "Net-zero 2050, corrected v2: _ucfix plus fixes of data errors found with the energy balance "
                      "(no forced fuel thrown away, CHP efficiencies, infeasible district heat floors; README section 4)",
    "JRC_BAU_v3": "Business as usual, v3: v2 with the user constraints it cannot meet relaxed to what it reaches, so that "
                  "no UC penalty is paid; the objective is the system cost (README section 4.4)",
    "JRC_NetZero_v3": "Net-zero 2050, v3: v2 with the user constraints it cannot meet relaxed to what it reaches, so that "
                      "no UC penalty is paid; the objective is the system cost (README section 4.4)",
    "JRC_BAU_v4": "Business as usual, v4: v3 with the base-year data made consistent (existing stocks, base-year "
                  "demands), so that no energy, material or demand comes from Veda's dummy imports (README section 4.5)",
    "JRC_NetZero_v4": "Net-zero 2050, v4: v3 with the base-year data made consistent (existing stocks, base-year "
                      "demands), so that no energy, material or demand comes from Veda's dummy imports (README section 4.5)",
}
CASES = D.cases()
RCASES = D.result_cases() or CASES
# the corrected cases first: they are the ones to look at
RCASES = sorted(RCASES, key=lambda c: (not c.endswith("_v4"), not c.endswith("_v3"), not c.endswith("_v2"),
                                        not c.endswith("_ucfix"), c))
CASE0 = RCASES[0] if RCASES else None


def case_options(cases):
    return [{"label": c, "value": c, "title": CASE_INFO.get(c, "")} for c in cases]


# ---- helpers ------------------------------------------------------------------------------------------------
def info_box(id_):
    return html.Div(id=id_, className="info")


def label(code, desc, n=70):
    desc = (desc or "").strip()
    if not desc or desc == code:
        return code
    return f"{code} — {desc[:n]}{'…' if len(desc) > n else ''}"


def code_options(case, kind, codes=None):
    n = D.names(case)
    if kind not in n.index.get_level_values(0):
        return []
    t = n.loc[kind]
    if codes is not None:
        t = t[t.index.isin(codes)]
    return [{"label": label(c, d), "value": c, "search": f"{c} {d}"} for c, d in t["desc"].items()]


def region_options(case):
    return [{"label": "All regions (EU total)", "value": ALL}] + [{"label": r, "value": r} for r in D.regions(case)]


def table(df, id_, case=None, code_cols=(), header_tips=None, page_size=20):
    tips = []
    if case and code_cols:
        for _, row in df.iterrows():
            tips.append({c: {"value": D.describe(case, row[c]) or "", "type": "markdown"} for c in code_cols if c in df})
    return dash_table.DataTable(
        id=id_, data=df.to_dict("records"), columns=[{"name": c, "id": c} for c in df.columns],
        tooltip_data=tips, tooltip_header=header_tips or {}, tooltip_delay=200, tooltip_duration=None,
        page_size=page_size, sort_action="native", filter_action="native", export_format="csv",
        style_table={"overflowX": "auto"}, style_cell={"fontSize": 12, "padding": "3px 6px", "maxWidth": 380, "textAlign": "left",
                                                        "overflow": "hidden", "textOverflow": "ellipsis"},
        style_header={"fontWeight": "bold", "backgroundColor": "#eef2f5"},
    )


def empty_fig(msg):
    return go.Figure().update_layout(title=msg, xaxis_visible=False, yaxis_visible=False, height=300)


def region_where(region, col="region"):
    return "" if region in (None, ALL) else f" AND {col} = '{region}'"


# ---- layout -------------------------------------------------------------------------------------------------
def tab_overview():
    return html.Div([
        html.P("Main indicators of each scenario, per model period. Hover any series for the meaning of its code.",
               className="hint"),
        html.Div([html.Div([html.Label("Scenarios"), dcc.Dropdown(id="ov-cases", options=case_options(RCASES), multi=True,
                                                                  value=([c for c in RCASES if c.endswith("_v4")] or [c for c in RCASES if c.endswith("_v3")]
                                                                        or RCASES[:1]))],
                           className="ctl wide"),
                  html.Div([html.Label("Region"), dcc.Dropdown(id="ov-region", options=region_options(CASE0), value=ALL, clearable=False)],
                           className="ctl")], className="ctls"),
        html.Div(id="ov-objective", className="kpis"),
        dcc.Loading(html.Div([dcc.Graph(id="ov-co2"), dcc.Graph(id="ov-elc"), dcc.Graph(id="ov-fin"), dcc.Graph(id="ov-prim"),
                              dcc.Graph(id="ov-slack")], className="grid2")),
        html.P(["Last chart: use of IMPDUCZ, the slack Veda adds to every user constraint (UC). Each unit is a unit of "
                "violation of that UC (kt CO2, PJ, GW... depending on the UC). In the cases as published it costs nothing, "
                "so the model ignores UCs it finds expensive; in the _ucfix and _v2 cases it costs 2222 MEUR per unit; in "
                "the _v3 and _v4 cases the UCs that cannot be met are relaxed to what the model reaches, so it is (nearly) "
                "unused (in _v4 it costs 22,220 MEUR per unit, as the dummy imports do)."], className="hint"),
    ])


def tab_sankey():
    return html.Div([
        html.P(["Energy flows of one scenario, period and region. ", html.B("System view"),
                ": carriers (coloured) flow into sectors (grey) and out as other carriers; distribution steps are "
                "skipped and emissions, materials and demand services are left out. ", html.B("Commodity view"),
                ": what produces and what consumes one commodity. Hover a node or a link: the largest processes "
                "behind it are listed with their descriptions."], className="hint"),
        html.Div([
            html.Div([html.Label("Scenario"), dcc.Dropdown(id="sk-case", options=case_options(RCASES), value=CASE0, clearable=False)], className="ctl"),
            html.Div([html.Label("Period"), dcc.Dropdown(id="sk-period", clearable=False)], className="ctl"),
            html.Div([html.Label("Region"), dcc.Dropdown(id="sk-region", options=region_options(CASE0), value=ALL, clearable=False)], className="ctl"),
            html.Div([html.Label("View"), dcc.RadioItems(id="sk-mode", options=[
                {"label": "System: sectors & carriers", "value": "sys"},
                {"label": "System: sub-sectors & fuels", "value": "sysd"},
                {"label": "One commodity", "value": "com"}], value="sys", inline=False)], className="ctl"),
            html.Div([html.Label("Commodity (one-commodity view)"),
                      dcc.Dropdown(id="sk-com", value="ELCHIG", searchable=True)], className="ctl wide"),
            html.Div([html.Label("Hide links smaller than (% of largest)"),
                      dcc.Slider(id="sk-min", min=0, max=5, step=0.25, value=0.5, marks={0: "0", 1: "1", 2: "2", 5: "5"})],
                     className="ctl wide"),
        ], className="ctls"),
        dcc.Loading(dcc.Graph(id="sk-fig", config={"toImageButtonOptions": {"format": "svg"}})),
        html.Div(id="sk-note", className="hint"),
        html.H4("Energy balance checks"),
        html.P(["Every carrier and every conversion node of the system view balances: what goes in comes out, or "
                "is drawn as a loss, as energy produced and not used, or as energy that appears from nowhere. "
                "The table lists what points at the model data: processes giving out more energy than they take in, "
                "energy produced and thrown away (TIMES balances commodities as production ≥ consumption), energy "
                "used and not produced. Shares: of the process output, or of the commodity production."],
               className="hint"),
        dcc.Loading(html.Div(id="sk-checks")),
    ])


def tab_results():
    return html.Div([
        html.P("Any result attribute of the Veda result file, filtered and summed as you choose. The table "
               "below the chart shows the records; hover a code for its description.", className="hint"),
        html.Div([
            html.Div([html.Label("Scenario(s)"), dcc.Dropdown(id="rs-case", options=case_options(RCASES), value=RCASES[:1], multi=True)], className="ctl"),
            html.Div([html.Label("Attribute"), dcc.Dropdown(id="rs-attr", value="VAR_FOut", clearable=False)], className="ctl wide"),
            html.Div([html.Label("Region"), dcc.Dropdown(id="rs-region", options=region_options(CASE0), value=ALL, clearable=False)], className="ctl"),
            html.Div([html.Label("Commodity"), dcc.Dropdown(id="rs-com", multi=True, placeholder="any (type a code or words)")], className="ctl wide"),
            html.Div([html.Label("Process"), dcc.Dropdown(id="rs-prc", multi=True, placeholder="any (type a code or words)")], className="ctl wide"),
            html.Div([html.Label("Process sector"), dcc.Dropdown(id="rs-sector", multi=True, placeholder="any")], className="ctl"),
            html.Div([html.Label("Commodity carrier"), dcc.Dropdown(id="rs-carrier", multi=True, placeholder="any")], className="ctl"),
            html.Div([html.Label("Colour by"), dcc.Dropdown(id="rs-by", value="commodity", clearable=False, options=[
                {"label": l, "value": v} for v, l in [("commodity", "Commodity"), ("process", "Process"), ("region", "Region"),
                                                       ("sector", "Process sector"), ("subsector", "Process sub-sector"),
                                                       ("carrier", "Commodity carrier"), ("carrier_detail", "Commodity fuel"),
                                                       ("timeslice", "Timeslice"), ("vintage", "Vintage"), ("uc", "User constraint / item"),
                                                       ("case", "Scenario")]])], className="ctl"),
            html.Div([html.Label("Chart"), dcc.RadioItems(id="rs-kind", value="bar", inline=True, options=[
                {"label": "stacked bars", "value": "bar"}, {"label": "lines", "value": "line"}])], className="ctl"),
        ], className="ctls"),
        info_box("rs-info"),
        dcc.Loading([dcc.Graph(id="rs-fig"), html.Div(id="rs-table")]),
    ])


def tab_inputs():
    return html.Div([
        html.P("The model data as TIMES reads it from the DD files that Veda wrote. 'Effective value' keeps, for each "
               "index, the value of the last file that sets it (later files override earlier ones, as in TIMES). "
               "Compare scenarios to see what a scenario file changes.", className="hint"),
        html.Div([
            html.Div([html.Label("Scenario(s)"), dcc.Dropdown(id="in-case", options=case_options(CASES), value=CASES[:1], multi=True)], className="ctl"),
            html.Div([html.Label("Parameter or set"), dcc.Dropdown(id="in-param", value="NCAP_COST", clearable=False)], className="ctl wide"),
            html.Div([html.Label("Region"), dcc.Dropdown(id="in-region", options=region_options(CASES[0]) if CASES else [], value=ALL, clearable=False)], className="ctl"),
            html.Div([html.Label("Process / commodity / text filter"), dcc.Dropdown(id="in-code", multi=True,
                                                                                   placeholder="any (type a code or words)")], className="ctl wide"),
            html.Div([html.Label("Records"), dcc.RadioItems(id="in-eff", value="eff", options=[
                {"label": "effective value", "value": "eff"}, {"label": "every record, with its file", "value": "all"}])], className="ctl"),
        ], className="ctls"),
        info_box("in-info"),
        dcc.Loading([dcc.Graph(id="in-fig"), html.Div(id="in-table")]),
    ])


def tab_lookup():
    return html.Div([
        html.P("Type any code or words: parameters, result attributes, processes, commodities, user constraints and "
               "index names are searched by code and description.", className="hint"),
        html.Div([html.Div([html.Label("Scenario"), dcc.Dropdown(id="lk-case", options=case_options(CASES), value=CASE0, clearable=False)], className="ctl"),
                  html.Div([html.Label("Search"), dcc.Input(id="lk-q", type="text", value="electricity", debounce=True,
                                                            style={"width": "100%"})], className="ctl wide")], className="ctls"),
        dcc.Loading(html.Div(id="lk-out")),
    ])


app.layout = html.Div([
    html.Div([html.H2("JRC-EU-TIMES explorer"),
              html.Span("TIMES-OS + Gurobi runs of the open JRC-EU-TIMES model (31 regions, 2005–2060)", className="sub"),
              html.Div([html.Span("energy in ", className="sub"),
                        dcc.RadioItems(id="unit", options=["TWh", "PJ"], value=units.DISPLAY, inline=True,
                                       className="unitsel")],
                       className="unitbox", title="The model computes in PJ; 1 TWh = 3.6 PJ. Shown converted: flows, "
                       "balances, demands, prices per unit of energy; capacities and costs as they are.")],
             className="top"),
    dcc.Tabs(id="tabs", value="ov", children=[
        dcc.Tab(label="Overview", value="ov", children=tab_overview()),
        dcc.Tab(label="Energy flows (Sankey)", value="sk", children=tab_sankey()),
        dcc.Tab(label="Results explorer", value="rs", children=tab_results()),
        dcc.Tab(label="Inputs explorer", value="in", children=tab_inputs()),
        dcc.Tab(label="Look up a code", value="lk", children=tab_lookup()),
        dcc.Tab(label="Scenarios & runs", value="st", children=studio_tab.layout()),
    ]),
])
studio_tab.register(app)


@app.callback(Output("ov-cases", "options"), Output("sk-case", "options"), Output("rs-case", "options"),
              Output("in-case", "options"), Output("lk-case", "options"), Input("tabs", "value"))
def refresh_cases(_tab):
    """the scenarios with data, again at each change of tab: a run fetched in "Scenarios & runs" shows at once"""
    rc = sorted(D.result_cases() or D.cases(), key=lambda c: (not c.endswith("_v4"), not c.endswith("_v3"),
                                                            not c.endswith("_v2"), not c.endswith("_ucfix"), c))
    ic = D.cases()
    return case_options(rc), case_options(rc), case_options(rc), case_options(ic), case_options(ic)


# ---- overview -----------------------------------------------------------------------------------------------
def _flows_by(cases, region, where, by, io=None):
    frames = []
    for c in cases:
        if not D.has(c, "flows"):
            continue
        n = D.names(c)
        sql = f"SELECT period, process, commodity, io, sum(value) AS value FROM {D.pq(c, 'flows')} WHERE 1=1 {region_where(region)}"
        if io:
            sql += f" AND io = '{io}'"
        f = D.q(sql + " GROUP BY ALL")
        f = S.annotate(f, n)
        f = f[where(f)]
        g = f.groupby(["period", by]).pj.sum().rename("value").reset_index()
        g["case"] = c
        frames.append(g)
    return pd.concat(frames) if frames else pd.DataFrame()


@app.callback(Output("ov-objective", "children"), Output("ov-co2", "figure"), Output("ov-elc", "figure"),
              Output("ov-fin", "figure"), Output("ov-prim", "figure"), Output("ov-slack", "figure"), Input("ov-region", "value"),
              Input("ov-cases", "value"), Input("unit", "value"))
def overview(region, cases, unit):
    return _overview(region, tuple(c for c in RCASES if c in (cases or [])), unit or units.DISPLAY)


@lru_cache(maxsize=64)
def _overview(region, cases, unit="PJ"):
    k = units.factor(unit)                   # the flows are in PJ
    kpis = []
    for c in cases:
        if not D.has(c, "results"):
            continue
        o = D.q(f"SELECT sum(value) v FROM {D.pq(c, 'results')} WHERE attribute = 'ObjZ'")
        v = o.v.iloc[0] if len(o) else None
        pen = D.q(f"SELECT sum(value) v FROM {D.pq(c, 'results')} WHERE attribute = 'Cost_NPV' AND process = 'IMPDUCZ'").v.iloc[0]
        pen = 0.0 if pen != pen or pen is None else pen
        kpis.append(html.Div([html.Div(c, className="k", title=CASE_INFO.get(c, "")), html.Div(f"{v:,.0f} MEUR" if v == v and v is not None else "–", className="v"),
                              html.Div("total discounted system cost (objective)", className="d"),
                              html.Div(f"of which penalty for violated user constraints: {pen:,.0f} MEUR" if pen else
                                       "no penalty for violated user constraints", className="d"),
                              html.Div(CASE_INFO.get(c, ""), className="d")], className="kpi"))
    # CO2: the model's sector emission commodities (VAR_Comnet, kt -> Mt) stacked, and its total TOTCO2 as a line
    co2 = []
    for c in cases:
        if not D.has(c, "results"):
            continue
        df = D.q(f"""SELECT CAST(period AS INT) period, commodity, sum(value)/1000 AS value FROM {D.pq(c, 'results')}
                     WHERE attribute = 'VAR_Comnet' AND commodity IN ({','.join('?' * len(CO2_SECTORS))}) {region_where(region)}
                     AND regexp_matches(period,'^[0-9]+$') GROUP BY 1, 2 ORDER BY 1""", list(CO2_SECTORS))
        df["sector"] = df.commodity.map(CO2_SECTORS)
        df["case"] = c
        co2.append(df)
    co2 = pd.concat(co2) if co2 else pd.DataFrame()
    if len(co2):
        sec = co2[co2.sector != "Total"].groupby(["case", "period", "sector"]).value.sum().reset_index()
        f1 = px.bar(sec, x="period", y="value", color="sector", facet_col="case",
                    title="CO2 emissions by sector (Mt/yr; line: model total TOTCO2)",
                    hover_data={"value": ":.0f"}, labels={"value": "Mt CO2"})
        for i, c in enumerate(sorted(co2.case.unique())):
            tot = co2[(co2.case == c) & (co2.sector == "Total")]
            f1.add_scatter(x=tot.period, y=tot.value, mode="lines+markers", line=dict(color="black"), name="Total (TOTCO2)",
                           showlegend=i == 0, row=1, col=i + 1)
    else:
        f1 = empty_fig("CO2 emissions: no data")

    elc = _flows_by(cases, region, lambda f: (f.c_carrier == "Electricity") & (f.p_sector == "Power and heat") & (f.io == "out"),
                    "p_subsector")
    if len(elc):
        # electricity by the main fuel of the plant: the carrier of its inputs
        elc = _elc_by_fuel(cases, region).assign(value=lambda x: x.value / k)
    f2 = (px.bar(elc, x="period", y="value", color="fuel", facet_col="case", title=f"Electricity generation by fuel ({unit}/yr)",
                 color_discrete_map=S.CARRIER_COLORS) if len(elc) else empty_fig("Electricity generation: no data"))

    fin = _final_energy(cases, region)
    if len(fin):
        fin["value"] = fin.value / k
    f3 = (px.bar(fin, x="period", y="value", color="carrier", facet_col="case", color_discrete_map=S.CARRIER_COLORS,
                 hover_data={"sector": True}, title=f"Final energy consumption by carrier ({unit}/yr; end-use sectors, as in the Sankey)")
          if len(fin) else empty_fig("Final energy: no data"))

    prim = _flows_by(cases, region, lambda f: (f.io == "out") & f.p_sector.isin(["Primary production", "Imports"])
                     & ~f.c_carrier.isin(S.NON_ENERGY) & f.pj.notna(), "c_carrier")
    if len(prim):
        prim["value"] = prim.value / k
    f4 = (px.bar(prim, x="period", y="value", color="c_carrier", facet_col="case", color_discrete_map=S.CARRIER_COLORS,
                 title=f"Primary supply: domestic production + imports from outside the model ({unit}/yr)", labels={"c_carrier": "carrier"})
          if len(prim) else empty_fig("Primary supply: no data"))
    slack = []
    for c in cases:
        if not D.has(c, "flows"):
            continue
        df = D.q(f"""SELECT period, regexp_replace(commodity, '[-_]$', '') AS uc, sum(value) AS value FROM {D.pq(c, 'flows')}
                     WHERE process = 'IMPDUCZ' {region_where(region)} GROUP BY ALL""")
        df["case"] = c
        slack.append(df)
    slack = pd.concat(slack) if slack else pd.DataFrame()
    if len(slack) and slack.value.abs().sum() > 0:
        top = slack.groupby("uc").value.sum().sort_values(ascending=False).index[:12]
        slack["uc"] = slack.uc.where(slack.uc.isin(top), "other UCs")
        slack = slack.groupby(["case", "period", "uc"]).value.sum().reset_index()
        slack["about"] = [D.describe(cases[0], u, "uc") for u in slack.uc]
        f5 = px.bar(slack, x="period", y="value", color="uc", facet_col="case", hover_data={"about": True}, log_y=False,
                    title="User-constraint violations: slack IMPDUCZ used (units of each UC)")
    else:
        f5 = empty_fig("No user-constraint violation (IMPDUCZ unused)")
    for f in (f1, f2, f3, f4, f5):
        f.update_layout(height=420)
    return kpis, f1, f2, f3, f4, f5


CO2_SECTORS = {"ELCCO2N": "Power and heat", "ELCCO2P": "Power and heat", "INDCO2N": "Industry", "INDCO2P": "Industry",
               "TRACO2N": "Transport", "TRACO2P": "Transport", "RSDCO2N": "Residential", "COMCO2N": "Commercial",
               "AGRCO2N": "Agriculture", "SUPCO2N": "Fuel supply", "SUPCO2P": "Fuel supply", "TOTCO2": "Total"}


def _final_energy(cases, region):
    frames = []
    for c in cases:
        if not D.has(c, "flows"):
            continue
        f = D.q(f"SELECT period, process, commodity, io, sum(value) AS value FROM {D.pq(c, 'flows')} WHERE 1=1 {region_where(region)} GROUP BY ALL")
        f = S.annotate(f, D.names(c))
        for per, g in f.groupby("period"):
            fe = S.final_energy(g, region == ALL).groupby(["carrier"]).agg(value=("value", "sum"),
                                                                          sector=("sector", lambda s: ", ".join(sorted(set(s)))))
            fe = fe.reset_index().assign(period=per, case=c)
            frames.append(fe)
    return pd.concat(frames) if frames else pd.DataFrame()


def _co2_commodity(case):
    n = D.names(case)
    if "commodity" not in n.index.get_level_values(0):
        return None
    for c in ("TOTCO2", "CO2TOT", "GHGTOT"):
        if c in n.loc["commodity"].index:
            return c
    return None


def _elc_by_fuel(cases, region):
    frames = []
    for c in cases:
        n = D.names(c)
        f = D.q(f"SELECT period, process, commodity, io, sum(value) AS value FROM {D.pq(c, 'flows')} WHERE 1=1 {region_where(region)} GROUP BY ALL")
        f = S.annotate(f, n)
        f = f[f.p_sector == "Power and heat"]
        out = f[(f.io == "out") & (f.c_carrier == "Electricity")].groupby(["period", "process"]).value.sum()
        fin = f[(f.io == "in") & ~f.c_carrier.isin(S.NON_ENERGY)]
        main = fin.groupby(["period", "process", "c_carrier"]).value.sum().reset_index().sort_values("value").drop_duplicates(
            ["period", "process"], keep="last").set_index(["period", "process"]).c_carrier
        df = out.reset_index()
        df["fuel"] = [main.get((p, q), "Other energy") for p, q in zip(df.period, df.process)]
        g = df.groupby(["period", "fuel"]).value.sum().reset_index()
        g["case"] = c
        frames.append(g)
    return pd.concat(frames) if frames else pd.DataFrame()


# ---- sankey -------------------------------------------------------------------------------------------------
@app.callback(Output("sk-period", "options"), Output("sk-period", "value"), Output("sk-com", "options"),
              Input("sk-case", "value"), State("sk-period", "value"))
def sk_case(case, period):
    if not case or not D.has(case, "flows"):
        return [], None, []
    ps = D.periods(case)
    coms = D.q(f"SELECT DISTINCT commodity FROM {D.pq(case, 'flows')}").commodity.tolist()
    val = period if period in ps else (2030 if 2030 in ps else ps[len(ps) // 2])
    return [{"label": str(p), "value": p} for p in ps], val, code_options(case, "commodity", coms)


@app.callback(Output("sk-fig", "figure"), Output("sk-note", "children"), Output("sk-checks", "children"),
              Input("sk-case", "value"), Input("sk-period", "value"), Input("sk-region", "value"),
              Input("sk-mode", "value"), Input("sk-com", "value"), Input("sk-min", "value"), Input("unit", "value"))
def sk_fig(case, period, region, mode, com, minpct, unit):
    unit = unit or units.DISPLAY
    if not case or period is None or not D.has(case, "flows"):
        return empty_fig("No results for this scenario yet"), "", ""
    f = D.q(f"SELECT process, commodity, io, sum(value) AS value FROM {D.pq(case, 'flows')} WHERE period = ? "
            f"{region_where(region)} GROUP BY ALL", [period])
    n = D.names(case)
    f = S.annotate(f, n)
    where = "EU (all regions)" if region == ALL else region
    if mode == "com":
        if not com:
            return empty_fig("Choose a commodity"), "", ""
        links = S.commodity_links(f, com)
        cd = n.loc["commodity"].loc[com] if com in n.loc["commodity"].index else None
        cunit = (cd["unit"] if cd is not None else "") or "PJ"
        if units.factor(cunit) != 1 or cunit == "PJ":        # an energy unit: shown in the chosen one
            links["value"] = links.value * units.factor(cunit) / units.factor(unit)
            cunit = unit
        nd = {r.source: r.members for r in links.itertuples() if r.target == com}
        nd.update({r.target: r.members for r in links.itertuples() if r.source == com})
        nd[com] = D.describe(case, com, "commodity")
        car = cd["carrier"] if cd is not None else ""
        links["carrier"] = car
        fig = S.figure(links, nd, lambda x: S.CARRIER_COLORS.get(car, "#888") if x == com else S.SECTOR_COLOR,
                       f"{com} — {nd[com]} · {case} · {period} · {where}", cunit, minpct / 100)
        return fig, (f"Producers on the left, consumers on the right, in {cunit} per year (summed over timeslices and "
                     "vintages; the hover lists keep the model's PJ)."), ""
    detail = mode == "sysd"
    unused = D.q(f"SELECT commodity, sum(value) AS value FROM {D.pq(case, 'results')} WHERE attribute = 'EQ_Combal' "
                 f"AND period = ? {region_where(region)} GROUP BY 1", [str(period)]).set_index("commodity").value
    links = S.system_links(f, detail, region == ALL, unused=unused, unit=unit)
    carriers = set(n.loc["commodity"]["carrier_detail" if detail else "carrier"])
    sub2car = n.loc["commodity"].groupby("carrier_detail").carrier.first().to_dict()
    nd = links.attrs.get("nodes", {})
    color = lambda x: (S.CARRIER_COLORS.get(sub2car.get(x, x), "#9e9e9e") if x in carriers
                       else S.BALANCE_COLORS.get(x, S.SECTOR_COLOR))
    sub2sec = n.loc["process"].groupby("subsector").sector.first().to_dict()
    sub2sec.update({"Imports from other regions": "Imports from other regions", "Exports to other regions": "Exports"})
    coarse = lambda x: sub2car.get(x, sub2sec.get(x, x))
    fig = S.figure(links, nd, color, f"Energy flows · {case} · {period} · {where} ({unit}/yr)", unit, minpct / 100, coarse)
    note = (f"Coloured nodes are energy carriers, grey nodes are groups of processes. Flows in {unit} per year. "
            "Imports/exports 'from/to other regions' are trade between model regions; 'Imports' and 'Exports' "
            "are with the world outside the model. Light grey on the right: losses; pink: produced and thrown "
            "away; red on the left: energy that appears from nowhere (a data error); brown: energy that enters "
            "with material inputs (wood, pig iron). Hover a node for what it means.")
    forced = set(D.q(f"SELECT DISTINCT d3 FROM {D.pq(case, 'inputs_params')} WHERE param = 'COM_BNDPRD' AND d5 = 'LO'"
                     f"{region_where(region, 'd1')}").d3)
    ck = S.checks(links, forced)
    tips = {"check": "Energy created: energy out above energy in at a process (efficiency above 100 %). Energy in "
                     "material inputs: the same at a process that also takes inputs not counted in PJ. Produced, "
                     "not used: the surplus of a commodity balance (EQ_Combal). Used, not produced: a deficit.",
            unit: f"{unit} per year", "share %": "of the process output (processes) or of the commodity production"}
    tbl = (table(ck, "sk-checks-t", case, code_cols=("code",), header_tips=tips, page_size=15) if len(ck)
           else html.P(f"No imbalance above {0.5 / units.factor(unit):.2g} {unit}.", className="hint"))
    return fig, note, tbl


# ---- results explorer ---------------------------------------------------------------------------------------
# result attributes in the unit of their commodity, of their process's activity, or per unit of either (prices)
COMMODITY_ATTRS = {"VAR_FIn", "VAR_FOut", "VAR_Comnet", "VAR_Comprd", "EQ_Combal", "VAR_Eout", "VAR_POut", "VAR_SIn",
                   "VAR_SOut", "VAR_IMP", "VAR_EXP"}
COMMODITY_PRICES = {"EQ_CombalM", "VAR_ComnetM", "VAR_ComprdM", "EQ_PeakM"}
ACTIVITY_ATTRS, ACTIVITY_PRICES = {"VAR_Act"}, {"VAR_ActM"}


def _in_unit(df, attr, names, unit):
    """the values of a result attribute in the chosen energy unit, with a column of their unit"""
    if attr in COMMODITY_ATTRS | COMMODITY_PRICES and "commodity" in names.index.get_level_values(0):
        model = df.commodity.map(names.loc["commodity"]["unit"]).fillna("")
    elif attr in ACTIVITY_ATTRS | ACTIVITY_PRICES:
        model = df.process.map(names.loc["process"]["unit"]).fillna("")
    else:
        return df
    price = attr in COMMODITY_PRICES | ACTIVITY_PRICES
    model = ("MEUR/" + model).where(model != "", "") if price else model
    f = {u: units.display_factor(u, unit) for u in model.unique()}
    df = df.assign(value=df.value * model.map(f), unit=model.map(lambda u: units.label(u, unit)))
    return df
@app.callback(Output("rs-attr", "options"), Output("rs-com", "options"), Output("rs-prc", "options"),
              Output("rs-sector", "options"), Output("rs-carrier", "options"), Input("rs-case", "value"))
def rs_opts(cases):
    if not cases:
        return [], [], [], [], []
    c = cases[0]
    if not D.has(c, "results"):
        return [], [], [], [], []
    g = D.glossary()["vd_attributes"]
    att = D.attributes(c)
    aopts = [{"label": label(a, (g.get(a, {}).get("label", "") + ": " + g.get(a, {}).get("desc", "")).strip(": "), 110),
              "value": a, "search": f"{a} {g.get(a, {}).get('label', '')} {g.get(a, {}).get('desc', '')}"} for a in att.attribute]
    n = D.names(c)
    return (aopts, code_options(c, "commodity"), code_options(c, "process"),
            sorted(n.loc["process"].sector.dropna().unique()), sorted(n.loc["commodity"].carrier.dropna().unique()))


@app.callback(Output("rs-info", "children"), Output("rs-fig", "figure"), Output("rs-table", "children"),
              Input("rs-case", "value"), Input("rs-attr", "value"), Input("rs-region", "value"), Input("rs-com", "value"),
              Input("rs-prc", "value"), Input("rs-sector", "value"), Input("rs-carrier", "value"), Input("rs-by", "value"),
              Input("rs-kind", "value"), Input("unit", "value"))
def rs_fig(cases, attr, region, coms, prcs, sectors, carriers, by, kind, unit):
    unit = unit or units.DISPLAY
    if not cases or not attr:
        return "", empty_fig("Choose a scenario and an attribute"), ""
    g = D.glossary()["vd_attributes"].get(attr, {})
    info = [html.B(f"{attr} — {g.get('label', '')}"), html.Span(f": {g.get('desc', 'no description')}")]
    frames = []
    for c in cases:
        if not D.has(c, "results"):
            continue
        n = D.names(c)
        w = f"attribute = ? {region_where(region)}"
        args = [attr]
        if coms:
            w += f" AND commodity IN ({','.join('?' * len(coms))})"
            args += coms
        if prcs:
            w += f" AND process IN ({','.join('?' * len(prcs))})"
            args += prcs
        df = D.q(f"SELECT * FROM {D.pq(c, 'results')} WHERE {w}", args)
        if df.empty:
            continue
        df["case"] = c
        com = n.loc["commodity"][["carrier", "carrier_detail"]] if "commodity" in n.index.get_level_values(0) else None
        prc = n.loc["process"][["sector", "subsector"]]
        df = df.merge(com, left_on="commodity", right_index=True, how="left").merge(prc, left_on="process", right_index=True, how="left")
        df = _in_unit(df, attr, n, unit)
        if sectors:
            df = df[df.sector.isin(sectors)]
        if carriers:
            df = df[df.carrier.isin(carriers)]
        frames.append(df)
    if not frames:
        return info, empty_fig("No records for this selection"), ""
    df = pd.concat(frames)
    df[by] = df[by].fillna("-").astype(str)
    num = df[df.period.astype(str).str.isdigit()].copy()
    num["period"] = num.period.astype(int)
    agg = num.groupby(["case", "period", by]).value.sum().reset_index()
    # keep the 20 largest groups, the rest as 'other'
    big = agg.groupby(by).value.apply(lambda s: s.abs().sum()).sort_values(ascending=False)
    keep = set(big.index[:20])
    agg[by] = agg[by].where(agg[by].isin(keep), "other")
    agg = agg.groupby(["case", "period", by]).value.sum().reset_index()
    kindcode = {"commodity": "commodity", "process": "process", "uc": "uc"}.get(by)
    agg["about"] = [D.describe(cases[0], x, kindcode) if kindcode else "" for x in agg[by]]
    agg["legend"] = [label(x, a, 40) if kindcode else x for x, a in zip(agg[by], agg["about"])]
    facet = "case" if len(cases) > 1 and by != "case" else None
    plot = px.bar if kind == "bar" else px.line
    shown = sorted(set(df["unit"].dropna())) if "unit" in df else []
    fig = plot(agg, x="period", y="value", color="legend", facet_col=facet, hover_data={"about": True, "legend": False},
               title=f"{attr} ({g.get('label', '')}) by {by}" + (f" — {', '.join(u for u in shown if u)}" if shown else ""))
    fig.update_layout(height=520, legend_title_text=by, legend=dict(font=dict(size=10)))
    show = df.drop(columns=[c for c in ("carrier_detail", "subsector") if c in df]).head(3000)
    tips = {c: D.glossary()["vd_dims"].get(c.capitalize(), "") for c in show.columns}
    tips.update({"uc": "User constraint, or the item of a report attribute", "value": "Value (PV)",
                 "sector": "Process sector (dashboard grouping)", "carrier": "Commodity carrier (dashboard grouping)"})
    return info, fig, table(show.head(500), "rs-tab", cases[0], ("commodity", "process", "uc"), tips)


# ---- inputs explorer ----------------------------------------------------------------------------------------
@app.callback(Output("in-param", "options"), Output("in-code", "options"), Input("in-case", "value"))
def in_opts(cases):
    if not cases:
        return [], []
    c = cases[0]
    g = D.glossary()["names"]
    opts = []
    for kind, lst, col in (("parameter", D.param_list(c), "param"), ("set", D.set_list(c), "set")):
        for r in lst.itertuples():
            name = getattr(r, col)
            e = g.get(name, {})
            opts.append({"label": label(f"{name}", f"[{kind}] " + (e.get("desc") or ""), 90), "value": f"{kind}:{name}",
                         "search": f"{name} {e.get('desc', '')} {e.get('long', '')}"})
    codes = code_options(c, "process") + code_options(c, "commodity") + code_options(c, "uc")
    return opts, codes


@app.callback(Output("in-param", "value"), Input("in-param", "options"), State("in-param", "value"))
def in_default(opts, val):
    vals = [o["value"] for o in opts or []]
    if val in vals:
        return val
    return "parameter:NCAP_COST" if "parameter:NCAP_COST" in vals else (vals[0] if vals else None)


@app.callback(Output("in-info", "children"), Output("in-fig", "figure"), Output("in-table", "children"),
              Input("in-case", "value"), Input("in-param", "value"), Input("in-region", "value"),
              Input("in-code", "value"), Input("in-eff", "value"))
def in_view(cases, pv, region, codes, eff):
    if not cases or not pv:
        return "", empty_fig("Choose a parameter"), ""
    kind, name = pv.split(":", 1)
    pi = D.param_info(name)
    dims = pi["domain"]
    info = [html.B(f"{name}"), html.Span(f" — {pi['desc']}. "), html.Span(pi["long"]),
            html.Br(), html.Span("Index: " + ", ".join(f"{d} ({t})" for d, t in zip(dims, pi["dim_desc"])) if dims else "")]
    frames = []
    for c in cases:
        if kind == "parameter":
            if name not in set(D.param_list(c).param):
                continue
            w = "d1 = '" + region + "'" if region != ALL else ""
            df = D.param_records(c, name, eff == "eff", w)
        else:
            if name not in set(D.set_list(c)["set"]):
                continue
            nd = int(D.set_list(c).set_index("set").loc[name, "ndim"])
            cols = ", ".join(f"d{i}" for i in range(1, nd + 1))
            w = f" AND d1 = '{region}'" if region != ALL else ""
            df = D.q(f"SELECT DISTINCT {cols}, text, file FROM {D.pq(c, 'inputs_sets')} WHERE \"set\" = ? {w} LIMIT 100000", [name])
        df.insert(0, "case", c)
        frames.append(df)
    if not frames:
        return info, empty_fig(f"{name} is not in this scenario"), ""
    df = pd.concat(frames, ignore_index=True)
    dcols = [c for c in df.columns if re.fullmatch(r"d\d", c)]
    if codes:
        mask = pd.Series(False, index=df.index)
        for c in dcols:
            mask |= df[c].isin(codes)
        df = df[mask]
    rename = {f"d{i + 1}": (dims[i] if i < len(dims) else f"d{i + 1}") for i in range(len(dcols))}
    df = df.rename(columns=rename).drop(columns=["seq"], errors="ignore")
    ncols = [rename[c] for c in dcols]
    # a chart when the parameter has a year index and a value
    fig = empty_fig(f"{len(df):,} records")
    ycol = next((c for c in ncols if c in ("ALLYEAR", "DATAYEAR", "YEAR", "LL", "T")), None)
    if kind == "parameter" and ycol and len(df):
        num = df[pd.to_numeric(df[ycol], errors="coerce").fillna(0) > 1900].copy()
        num["year"] = num[ycol].astype(int)
        others = [c for c in ncols if c not in (ycol, "REG", "CUR")]
        if len(num) and others:
            key = others[0]
            if len(num[key].unique()) > 15:
                top = num.groupby(key).value.apply(lambda s: s.abs().mean()).sort_values(ascending=False).index[:15]
                num = num[num[key].isin(top)]
            g = num.groupby(["case", "year", key]).value.mean().reset_index()
            g["about"] = [D.describe(cases[0], x) for x in g[key]]
            g["series"] = [label(x, a, 35) for x, a in zip(g[key], g.about)]
            fig = px.line(g, x="year", y="value", color="series", line_dash="case" if len(cases) > 1 else None, markers=True,
                          hover_data={"about": True, "series": False},
                          title=f"{name} by year (mean over regions{' and other indices' if len(others) > 1 else ''}; at most 15 series)")
            fig.update_layout(height=480, legend=dict(font=dict(size=10)))
    tips = {r: D.glossary()["dims"].get(r, "") for r in ncols}
    tips.update({"value": pi["desc"], "file": "DD file the record comes from", "case": "Scenario"})
    code_cols = [c for c in ncols if c in ("PRC", "COM", "COM_GRP", "P", "C", "CG", "UC_N", "ITEM")]
    return info, fig, table(df.head(500), "in-tab", cases[0], code_cols, tips)


# ---- look-up ------------------------------------------------------------------------------------------------
@app.callback(Output("lk-out", "children"), Input("lk-case", "value"), Input("lk-q", "value"))
def lookup(case, qtext):
    if not case or not qtext or len(qtext) < 2:
        return html.P("Type at least two characters.")
    pat = re.compile(re.escape(qtext), re.I)
    rows = []
    g = D.glossary()
    for a, e in g["vd_attributes"].items():
        if pat.search(a) or pat.search(e["label"]) or pat.search(e["desc"]):
            rows.append(("result attribute", a, f"{e['label']}: {e['desc']}", ""))
    for nme, e in g["names"].items():
        txt = (e.get("desc") or "") + " " + (e.get("long") or "")
        if pat.search(nme) or pat.search(txt):
            rows.append((("input parameter" if e.get("kind") == "par" else "TIMES set" if e.get("kind") == "set" else "TIMES name"),
                         nme, txt.strip(), "(" + ", ".join(e.get("domain", [])) + ")"))
    n = D.names(case).reset_index()
    hit = n[n.code.str.contains(qtext, case=False, regex=False) | n.desc.fillna("").str.contains(qtext, case=False, regex=False)]
    for r in hit.itertuples():
        grp = " / ".join(x for x in (r.type, r.carrier, r.carrier_detail, r.sector, r.subsector, r.unit) if isinstance(x, str) and x)
        rows.append((r.kind, r.code, r.desc, grp))
    if not rows:
        return html.P("Nothing found.")
    df = pd.DataFrame(rows, columns=["kind", "code", "meaning", "groups / index"]).head(1000)
    out = [html.P(f"{len(rows)} matches" + (" (first 1000 shown)" if len(rows) > 1000 else ""))]
    # topology of a single process / commodity match
    exact = n[n.code.str.lower() == qtext.lower()]
    if len(exact) and exact.kind.iloc[0] in ("process", "commodity"):
        code = exact.code.iloc[0]
        col = "d2" if exact.kind.iloc[0] == "process" else "d3"
        top = D.q(f"SELECT DISTINCT d2 AS process, d3 AS commodity, d4 AS io FROM {D.pq(case, 'inputs_sets')} "
                  f"WHERE \"set\" = 'TOP' AND {col} = ?", [code])
        top["process meaning"] = [D.describe(case, p, "process") for p in top.process]
        top["commodity meaning"] = [D.describe(case, c, "commodity") for c in top.commodity]
        out += [html.H4(f"Topology of {code} (which commodities go in and out)"), table(top, "lk-top", page_size=15)]
    out.insert(1, table(df, "lk-tab", page_size=25))
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8050)
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--debug", action="store_true")
    a = ap.parse_args()
    app.run(host=a.host, port=a.port, debug=a.debug)
