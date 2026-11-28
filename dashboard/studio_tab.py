"""The dashboard's "Scenarios & runs" tab: the studio (studio/) in the browser. Scenarios: list, build, pre-run
checks, a new scenario with its parameter overrides; runs: start on a backend, follow (status, the solver's live
log, the barrier's progress), stop, fetch the results for the other tabs, verify against the reference.

The long actions (building, checking, starting, fetching) run in a thread of this process; the page polls them.
"""
import io
import sys
import threading
import traceback
import uuid
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
from dash import Input, Output, State, ctx, dash_table, dcc, html, no_update

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from studio import checks, config, runs, scenarios  # noqa: E402

TASKS: dict[str, dict] = {}            # id -> {"label", "state": running|done|failed, "output", "result"}
SEV = {"error": "#c62828", "warning": "#ef6c00", "info": "#1565c0", "ok": "#2e7d32"}


def task(label: str, fn, *args, **kw) -> str:
    """run fn in a thread, capturing what it prints; -> the task's id"""
    tid = uuid.uuid4().hex[:8]
    TASKS[tid] = {"label": label, "state": "running", "output": "", "result": None}

    def go_():
        buf = io.StringIO()
        try:
            with redirect_stdout(buf), redirect_stderr(buf):
                TASKS[tid]["result"] = fn(*args, **kw)
            TASKS[tid]["state"] = "done"
        except BaseException as e:                       # SystemExit included: the studio's errors
            buf.write(f"\n{e if isinstance(e, SystemExit) else traceback.format_exc()}")
            TASKS[tid]["state"] = "failed"
        TASKS[tid]["output"] = buf.getvalue()

    threading.Thread(target=go_, daemon=True).start()
    return tid


def scenario_rows() -> list[dict]:
    last = {}
    for r in runs.all_runs():
        last.setdefault(r["scenario"], r)
    rows = []
    for s in scenarios.catalogue():
        d = s.data_dir()
        r = last.get(s.name, {})
        rows.append({"scenario": s.name, "base": s.base or "(published)", "built": "yes" if s.built() else "no",
                     "data": "results" if (d / "results.parquet").exists() else ("inputs" if (d / "inputs_params.parquet").exists() else "-"),
                     "last run": f"{r.get('backend', '')} {r.get('state', '')}".strip() or "-",
                     "reference objective": f"{s.reference['objective']:,.0f}" if s.reference.get("objective") else "",
                     "description": s.description})
    return rows


def run_rows() -> list[dict]:
    out = []
    for r in runs.all_runs():
        b = runs.barrier(r.get("progress", ""))
        out.append({"run": r["run_id"], "scenario": r["scenario"], "backend": r["backend"], "job": r.get("job", ""),
                    "state": r.get("state", ""), "stage": r.get("stage", ""),
                    "progress": f"it. {b['iteration']}, gap {b['gap']:.1e}, {b['seconds']} s" if b else "",
                    "objective": f"{r['objective']:,.2f}" if r.get("objective") else "",
                    "verdict": r.get("verdict", ""), "submitted": r["submitted"]})
    return out


def dt(id_, rows, cols=None, selectable=False, page=12, editable=False):
    cols = cols or (list(rows[0]) if rows else [])
    return dash_table.DataTable(
        id=id_, data=rows, columns=[{"name": c, "id": c} for c in cols], page_size=page, sort_action="native",
        filter_action="native" if not editable else "none", editable=editable, row_deletable=editable,
        row_selectable="single" if selectable else False, style_table={"overflowX": "auto"},
        style_cell={"fontSize": 12, "padding": "3px 6px", "textAlign": "left", "maxWidth": 420, "overflow": "hidden",
                    "textOverflow": "ellipsis"},
        style_header={"fontWeight": "bold", "backgroundColor": "#eef2f5"},
        style_data_conditional=[{"if": {"filter_query": f'{{state}} = "{k}"', "column_id": "state"}, "color": c, "fontWeight": "bold"}
                                for k, c in (("RUNNING", "#1565c0"), ("DONE", "#2e7d32"), ("FAILED", "#c62828"),
                                             ("PENDING", "#ef6c00"), ("CANCELLED", "#757575"))])


def layout():
    backends = [{"label": f"{k} — {v.get('description', '')}", "value": k} for k, v in config.backends().items()]
    names = [s.name for s in scenarios.catalogue()]
    return html.Div([
        html.P(["Scenarios are TOML files in scenarios/ (README section 8): a published case, or another scenario plus a "
                "build step and parameter overrides. Select one to build it, run the ", html.B("pre-run checks"),
                " (what will make the model fall back on dummy imports or penalties, from the lessons of README section 4), "
                "or start it on a backend. The same is available from the command line: ./studio.sh --help."], className="hint"),
        dcc.Store(id="st-task"), dcc.Interval(id="st-poll", interval=2000, disabled=True),
        dcc.Interval(id="st-live", interval=8000),
        html.H4("Scenarios"),
        html.Div(dt("st-scen", scenario_rows(), selectable=True), id="st-scen-box"),
        html.Div([
            html.Button("Build", id="st-build", className="btn"),
            html.Button("Run the pre-run checks", id="st-check", className="btn"),
            html.Span("  run on ", className="hint"),
            dcc.Dropdown(id="st-backend", options=backends, value=next(iter(config.backends()), None), clearable=False,
                         style={"width": 420, "display": "inline-block", "verticalAlign": "middle"}),
            dcc.Input(id="st-opts", placeholder="extra solver options: Seed=7 NumericFocus=1", style={"width": 300}),
            html.Button("Start run", id="st-start", className="btn primary"),
        ], className="ctls", style={"alignItems": "center"}),
        dcc.Loading(html.Div(id="st-out", className="taskout")),
        html.Div(id="st-checks"),
        html.H4("Runs"),
        html.Div(dt("st-runs", run_rows(), selectable=True), id="st-runs-box"),
        html.Div([
            html.Button("Refresh status", id="st-refresh", className="btn"),
            html.Button("Stop (keep the best point)", id="st-stop", className="btn"),
            html.Button("Kill", id="st-kill", className="btn"),
            html.Button("Fetch results for the dashboard", id="st-fetch", className="btn primary"),
            html.Button("Verify against the reference", id="st-verify", className="btn"),
            dcc.RadioItems(id="st-logkind", options=[{"label": "solver log", "value": "solver"},
                                                     {"label": "console", "value": "console"}], value="solver", inline=True),
        ], className="ctls", style={"alignItems": "center"}),
        html.Div([html.Pre(id="st-log", className="log"), dcc.Graph(id="st-progress", style={"height": 300})],
                 className="grid2"),
        html.Div(id="st-log-end", style={"display": "none"}),
        html.H4("New scenario"),
        html.P("Derived from another scenario, with parameter values that replace the base's (written to zz_overrides.dd, "
               "included last). Indices in TIMES's order, dot-separated (e.g. COM_PROJ: region.year.commodity: "
               "AT.2030.TCAR; the Inputs explorer shows a parameter's dimensions and current values). A unit TWh (or "
               "MEUR/TWh...) is converted to the model's PJ; no unit: the model's own.", className="hint"),
        html.Div([
            html.Div([html.Label("Name"), dcc.Input(id="st-new-name", placeholder="JRC_BAU_v4_mytest")], className="ctl"),
            html.Div([html.Label("Base scenario"), dcc.Dropdown(id="st-new-base", options=names,
                                                                 value="JRC_BAU_v4" if "JRC_BAU_v4" in names else None)], className="ctl"),
            html.Div([html.Label("Description"), dcc.Input(id="st-new-desc", style={"width": "100%"})], className="ctl wide"),
        ], className="ctls"),
        dt("st-new-ov", [{"parameter": "", "indices": "", "value": "", "unit": "", "comment": ""}],
           ["parameter", "indices", "value", "unit", "comment"], editable=True, page=10),
        html.Div([html.Button("Add a row", id="st-new-row", className="btn"),
                  html.Button("Save the scenario", id="st-new-save", className="btn primary")], className="ctls"),
        html.Div(id="st-new-out", className="taskout"),
    ])


def _selected(rows, sel, key):
    return rows[sel[0]][key] if rows and sel else None


def checks_view(res: list) -> html.Div:
    items = []
    for c in res:
        st = c.status
        head = html.Summary([html.Span(f"{st.upper():8}", style={"color": SEV[st], "fontWeight": "bold", "fontFamily": "monospace"}),
                             f" {c.id} {c.title}: ", html.Span(c.summary or (f"{c.count} found" if c.count else "none"))])
        body = [html.P(c.why, className="hint"), html.P(["What to do: ", c.remedy], className="hint")]
        if c.count:
            df = c.rows.head(300).copy()
            for col in df.columns:
                if df[col].dtype.kind == "f":
                    df[col] = df[col].map(lambda x: f"{x:,.4g}" if pd.notna(x) else "")
            body.append(dt(f"st-ck-{c.id}", df.to_dict("records"), page=10))
        items.append(html.Details([head] + body, open=st in ("error",)))
    return html.Div(items, className="checks")


def progress_fig(log: str) -> go.Figure:
    pts = [b for b in (runs.barrier(ln) for ln in log.splitlines()) if b]
    fig = go.Figure()
    if pts:
        fig.add_scatter(x=[p["iteration"] for p in pts], y=[max(p["gap"], 1e-12) for p in pts], name="relative gap")
        fig.add_scatter(x=[p["iteration"] for p in pts], y=[max(p["primal_inf"], 1e-12) for p in pts], name="primal infeasibility")
    fig.update_layout(title="Barrier progress (from the log shown)", yaxis_type="log", height=300,
                      margin=dict(l=40, r=10, t=40, b=30), xaxis_title="iteration")
    return fig


def register(app):
    # the log shows its last lines (the newest), as tail does
    app.clientside_callback("function(t){var e=document.getElementById('st-log');"
                            "if(e){setTimeout(function(){e.scrollTop=e.scrollHeight;},50);} return '';}",
                            Output("st-log-end", "children"), Input("st-log", "children"))

    @app.callback(Output("st-task", "data"), Output("st-poll", "disabled"), Output("st-out", "children"),
                  Input("st-build", "n_clicks"), Input("st-check", "n_clicks"), Input("st-start", "n_clicks"),
                  Input("st-fetch", "n_clicks"), Input("st-verify", "n_clicks"), Input("st-stop", "n_clicks"),
                  Input("st-kill", "n_clicks"),
                  State("st-scen", "data"), State("st-scen", "selected_rows"), State("st-runs", "data"),
                  State("st-runs", "selected_rows"), State("st-backend", "value"), State("st-opts", "value"),
                  prevent_initial_call=True)
    def act(_b, _c, _s, _f, _v, _st, _k, srows, ssel, rrows, rsel, backend, opts):
        b = ctx.triggered_id
        scen, run = _selected(srows, ssel, "scenario"), _selected(rrows, rsel, "run")
        if b in ("st-build", "st-check", "st-start") and not scen:
            return no_update, True, "Select a scenario first."
        if b in ("st-fetch", "st-verify", "st-stop", "st-kill") and not run:
            return no_update, True, "Select a run first."
        if b == "st-build":
            tid = task(f"build {scen}", lambda: scenarios.build(scenarios.load(scen), force=True))
        elif b == "st-check":
            tid = task(f"checks of {scen}", lambda: checks.run(scenarios.load(scen)))
        elif b == "st-start":
            tid = task(f"start {scen} on {backend}", runs.start, scen, backend, (opts or "").split())
        elif b == "st-fetch":
            tid = task(f"fetch {run}", runs.fetch, run)
        elif b == "st-verify":
            tid = task(f"verify {run}", runs.verify, run)
        else:
            tid = task(f"{'kill' if b == 'st-kill' else 'stop'} {run}", runs.stop, run, b == "st-kill")
        return tid, False, f"{TASKS[tid]['label']}: running..."

    @app.callback(Output("st-out", "children", allow_duplicate=True), Output("st-poll", "disabled", allow_duplicate=True),
                  Output("st-checks", "children"), Output("st-scen-box", "children"), Output("st-runs-box", "children"),
                  Input("st-poll", "n_intervals"), State("st-task", "data"), prevent_initial_call=True)
    def poll(_n, tid):
        t = TASKS.get(tid or "")
        if not t:
            return no_update, True, no_update, no_update, no_update
        if t["state"] == "running":
            return f"{t['label']}: running...", False, no_update, no_update, no_update
        res, extra = t["result"], no_update
        msg = [html.B(f"{t['label']}: {t['state']}")]
        if isinstance(res, list) and res and isinstance(res[0], checks.Check):
            extra = checks_view(res)
        elif isinstance(res, tuple) and len(res) == 2:
            msg.append(html.Div(res[1]))
        elif isinstance(res, dict) and res.get("run_id"):
            msg.append(html.Div(f"run {res['run_id']} (job {res.get('job', '')})"
                                + (f", data in {res['fetched_to']}: reload the page to see it in the other tabs"
                                   if res.get("fetched_to") else "")))
        if t["output"].strip():
            msg.append(html.Pre(t["output"][-4000:], className="log small"))
        return msg, True, extra, dt("st-scen", scenario_rows(), selectable=True), dt("st-runs", run_rows(), selectable=True)

    @app.callback(Output("st-log", "children"), Output("st-progress", "figure"), Output("st-runs", "data"),
                  Input("st-live", "n_intervals"), Input("st-refresh", "n_clicks"), Input("st-runs", "selected_rows"),
                  Input("st-logkind", "value"), State("st-runs", "data"))
    def live(_n, _r, rsel, kind, rrows):
        """the selected run's log (and status, while it runs); every 8 s"""
        run = _selected(rrows, rsel, "run")
        if not run:
            return "Select a run to see its log.", progress_fig(""), no_update
        rec = runs.get(run)
        active = rec.get("state") in ("PENDING", "RUNNING", "UNKNOWN") or ctx.triggered_id == "st-refresh"
        if ctx.triggered_id == "st-live" and not active:
            return no_update, no_update, no_update
        if active:
            runs.status(run)
        try:
            log = runs.log(run, 200, which=kind)
        except BaseException as e:
            log = f"(no log: {e})"
        rows = run_rows()
        return log[-20000:], progress_fig(log), rows if [r["run"] for r in rows] == [r["run"] for r in rrows] else no_update

    @app.callback(Output("st-new-ov", "data"), Input("st-new-row", "n_clicks"), State("st-new-ov", "data"),
                  prevent_initial_call=True)
    def add_row(_n, rows):
        return (rows or []) + [{"parameter": "", "indices": "", "value": "", "unit": "", "comment": ""}]

    @app.callback(Output("st-new-out", "children"), Output("st-scen-box", "children", allow_duplicate=True),
                  Input("st-new-save", "n_clicks"), State("st-new-name", "value"), State("st-new-base", "value"),
                  State("st-new-desc", "value"), State("st-new-ov", "data"), prevent_initial_call=True)
    def save_new(_n, name, base, desc, rows):
        rows = [r for r in rows or [] if (r.get("parameter") or "").strip()]
        try:
            if not name or not base:
                raise SystemExit("A name and a base are needed.")
            tmp = config.path("tmp") / f"overrides_{uuid.uuid4().hex[:6]}.csv"
            pd.DataFrame(rows, columns=["parameter", "indices", "value", "unit", "comment"]).to_csv(tmp, index=False)
            scenarios.read_overrides([tmp])                     # checks the values before anything is written
            f = scenarios.new(name.strip(), base, desc or "", str(tmp))
            tmp.unlink()
        except SystemExit as e:
            return f"Not saved: {e}", no_update
        return (f"Saved {f.relative_to(config.ROOT)} with {len(rows)} overrides: select it above to build, check and run it.",
                dt("st-scen", scenario_rows(), selectable=True))
