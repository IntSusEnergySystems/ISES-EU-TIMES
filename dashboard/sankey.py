"""Energy-flow Sankey diagrams from the annual process flows (data/<case>/flows.parquet).

System view: nodes are groups of commodities (carriers) and groups of processes (sectors); links are the inputs
(carrier -> sector) and outputs (sector -> carrier) of the processes. To keep the picture readable:
  - only energy commodities are drawn (no emissions, materials, demand services or accounting dummies);
  - a process whose energy inputs and outputs are all of one carrier (grids, distribution, sector fuel techs such
    as RSDELC00: low-voltage electricity -> residential electricity, storage) is transparent: it is skipped;
  - when a sector both gives and takes the same carrier (industry boilers making process heat for the same
    industry, power plants own use), the two links are netted;
  - with all regions together, the trade between model regions cancels out and is left out.
Commodity view: the processes producing one commodity -> the commodity -> the processes consuming it.
"""
import sys
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from studio import units  # noqa: E402

NON_ENERGY = {"Emissions", "Energy services", "Materials", "Accounting"}
CARRIER_COLORS = {
    "Electricity": "#f2c12e", "Heat": "#e4572e", "Natural gas": "#5b8def", "Coal": "#4a4a4a", "Crude oil": "#7a4f2a",
    "Oil products": "#a0522d", "Bioenergy": "#4caf50", "Hydrogen": "#00bcd4", "Synthetic fuels": "#9c27b0",
    "Nuclear": "#ff9800", "Solar": "#ffd54f", "Wind": "#90caf9", "Hydro": "#1565c0", "Geothermal": "#bf360c",
    "Ambient heat": "#ef9a9a", "Ocean": "#26a69a", "Process heat & services": "#bdbdbd", "Other energy": "#9e9e9e",
}
SECTOR_COLOR = "#607d8b"


def _alpha(hex_color: str, a: float) -> str:
    h = hex_color.lstrip("#")
    return f"rgba({int(h[0:2], 16)},{int(h[2:4], 16)},{int(h[4:6], 16)},{a})"


def annotate(flows: pd.DataFrame, names: pd.DataFrame) -> pd.DataFrame:
    com = names.loc["commodity"][["desc", "carrier", "carrier_detail", "unit", "pj_per_unit"]].add_prefix("c_")
    prc = names.loc["process"][["desc", "sector", "subsector"]].add_prefix("p_")
    f = flows.merge(com, left_on="commodity", right_index=True, how="left").merge(prc, left_on="process", right_index=True, how="left")
    f["c_carrier"] = f["c_carrier"].fillna("Other energy")
    f["c_carrier_detail"] = f["c_carrier_detail"].fillna(f["c_carrier"])
    f["p_sector"] = f["p_sector"].fillna("Other")
    f["p_subsector"] = f["p_subsector"].fillna(f["p_sector"])
    f["pj"] = f["value"] * f["c_pj_per_unit"]          # NaN for commodities not measured in energy
    return f


# balance nodes: every carrier and conversion node of the system view balances, with what TIMES loses, dumps or
# (wrongly) creates drawn as links to or from these nodes, so that an unbalanced node points at the model data
LOSS_CONV = "Conversion losses & own use"
LOSS_GRID = "Transport, distribution & storage losses"
UNUSED = "Produced, not used"
GAIN_MAT = "Energy in material inputs"
CREATED = "Energy created (check data)"
DEFICIT = "Used, not produced (check data)"
DUMMY = "Dummy imports (infeasibility)"
DUMMIES = {"IMPNRGZ", "IMPMATZ", "IMPDEMZ"}
NUC_HEAT = "Primary production"
BALANCE_COLORS = {LOSS_CONV: "#b0b0b0", LOSS_GRID: "#cfcfcf", UNUSED: "#e91e63", GAIN_MAT: "#8d6e63",
                  CREATED: "#d50000", DEFICIT: "#d50000", DUMMY: "#d50000"}
BALANCE_DESC = {
    LOSS_CONV: "energy in minus energy out of the conversion processes (power plants, refineries, electrolysers, "
               "biofuel plants...) and the energy used by processes without an energy output (CO2 capture)",
    LOSS_GRID: "losses of grids and pipelines (COM_IE of ELCHIG and HETHTH), of trade between regions, of storage "
               "and of the distribution steps that are not drawn (one carrier in, the same carrier out)",
    UNUSED: "produced but consumed by no process: the commodity balance of TIMES is 'production >= consumption', "
            "and the surplus (EQ_Combal) is thrown away. Flared by-product gases, or production forced by a bound "
            "(COM_BNDPRD LO of zatemp_calibration.dd) that nothing consumes",
    GAIN_MAT: "energy out minus energy in of processes that also take material inputs not counted in PJ (wood for "
              "pulp gives black liquor, pig iron gives converter gas)",
    CREATED: "energy out above energy in, at processes with no other input: an efficiency above 100 % in the data",
    DEFICIT: "consumed above what is produced: should not happen in a TIMES solution (a unit or conversion error)",
    DUMMY: "the dummy imports Veda adds so that a commodity balance that cannot be met does not make the model "
           "infeasible (IMPNRGZ for energy, 2222 MEUR/PJ): energy from nowhere, used where the data are inconsistent",
}
SINK_SECTORS = {"Imports", "Imports from other regions", "Primary production", "Exports", "Exports to other regions",
                "Trade", "Non-energy use", DUMMY}


def _top(g: pd.DataFrame, by, value="value", n=6) -> str:
    t = g.groupby(by)[value].sum().sort_values(ascending=False).head(n)
    return "<br>".join(f"  {' : '.join(map(str, k)) if isinstance(k, tuple) else k} ({x:,.1f})" for k, x in t.items())


def system_links(f: pd.DataFrame, detail: bool, all_regions: bool, members: bool = True,
                 unused: pd.Series | None = None, unit: str = "PJ") -> pd.DataFrame:
    """Links (source, target, carrier, value, members) of the system Sankey from annotated flows, in <unit> (the
    flows are in PJ; TWh: / 3.6, see studio.units). attrs: "checks", "nodes", "unit".

    unused: commodity -> surplus of its balance (EQ_Combal, in the commodity's unit), to tell what is thrown away
    from the other surplus (grid losses through COM_IE)."""
    # nuclear fuel is counted in tonnes of uranium: draw it as the heat of the reactor, electricity output / 0.33
    # (the physical energy content method of Eurostat), and leave out the fuel chain (mining, enrichment) in tU
    nuc_in = f[(f.io == "in") & (f.c_carrier == "Nuclear")].process.unique()
    nuc_out = f[f.process.isin(nuc_in) & (f.io == "out") & (f.c_carrier.isin(["Electricity", "Heat"]))]
    nuc = nuc_out.groupby(["process", "p_desc", "p_sector", "p_subsector"], dropna=False).value.sum().reset_index()
    nuc = nuc.assign(commodity="(nuclear heat)", io="in", value=nuc.value / 0.33, c_desc="Nuclear heat (electricity / 0.33)",
                     c_carrier="Nuclear", c_carrier_detail="Nuclear heat", c_unit="PJ", c_pj_per_unit=1.0)
    # processes with inputs that carry energy not counted in PJ (materials, nuclear fuel aside)
    unmeasured = f[(f.io == "in") & ((f.c_carrier == "Materials") | (~f.c_carrier.isin(NON_ENERGY) & f.pj.isna()
                                                                      & (f.c_carrier != "Nuclear")))]
    # dummy imports of any commodity (energy, demand services, materials), for the checks
    dummies = f[f.process.isin(DUMMIES) & (f.io == "out")].groupby(["commodity", "c_desc", "c_carrier", "c_unit", "process"],
                                                                     dropna=False).value.sum()
    f = f[~f.c_carrier.isin(NON_ENERGY) & f.pj.notna()].assign(value=lambda x: x.pj)
    nuc["pj"] = nuc["value"]
    k = units.factor(unit)                       # PJ per display unit: everything below is in the display unit
    if k != 1:
        f = f.assign(value=f.value / k, pj=f.pj / k)
        nuc = nuc.assign(value=nuc.value / k, pj=nuc.pj / k)
    f = pd.concat([f, nuc[[c for c in f.columns if c in nuc.columns]]], ignore_index=True)
    ccol = "c_carrier_detail" if detail else "c_carrier"
    pcol = "p_subsector" if detail else "p_sector"
    f["node_c"] = f[ccol]
    f["node_p"] = f[pcol]
    f.loc[f.process.isin(DUMMIES), "node_p"] = DUMMY
    trade = f.p_sector == "Trade"
    # surplus of each commodity over all its producers and consumers (before any process is hidden)
    cb = f[f.commodity != "(nuclear heat)"].pivot_table(index=["commodity", "c_desc", "node_c", "c_carrier", "c_pj_per_unit"], columns="io",
                       values="value", aggfunc="sum", fill_value=0.0)
    cb = cb.reindex(columns=["in", "out"], fill_value=0.0).reset_index()
    cb["surplus"] = cb["out"] - cb["in"]
    # transparent processes: one carrier (node) on both sides; drawn only through their losses. Trade between
    # regions is transparent with all regions (exports of one = imports of another); with one region it is drawn.
    sides = f.groupby(["process", "io"])["node_c"].agg(lambda s: frozenset(s)).unstack()
    through = pd.Index([])
    if {"in", "out"} <= set(sides.columns):
        both = sides[(sides["in"].notna()) & (sides["out"].notna())]
        through = both[[a == b and len(a) == 1 for a, b in zip(both["in"], both["out"])]].index
    if not all_regions:
        through = through.difference(f.loc[trade, "process"].unique())
        f.loc[trade & (f.io == "out"), "node_p"] = "Imports from other regions"
        f.loc[trade & (f.io == "in"), "node_p"] = "Exports to other regions"
    t = f[f.process.isin(through)]
    f = f[~f.process.isin(through)]
    rows = []
    if members:
        for (io, pn, cn, car), g in f.groupby(["io", "node_p", "node_c", "c_carrier"]):
            txt = _top(g, ["process", "p_desc"])
            rows.append((cn, pn, car, g.value.sum(), txt) if io == "in" else (pn, cn, car, g.value.sum(), txt))
    else:
        for (io, pn, cn, car), v in f.groupby(["io", "node_p", "node_c", "c_carrier"]).value.sum().items():
            rows.append((cn, pn, car, v, "") if io == "in" else (pn, cn, car, v, ""))
    links = pd.DataFrame(rows, columns=["source", "target", "carrier", "value", "members"])
    # net the two directions between the same pair of nodes
    key = links.set_index(["source", "target"]).value
    out = []
    for r in links.itertuples(index=False):
        back = key.get((r.target, r.source), 0.0)
        net = r.value - back
        if net > 1e-6 / k:                       # (the thresholds are in PJ, whatever the unit shown)
            out.append(r._replace(value=net))
    res = pd.DataFrame(out, columns=links.columns)

    # balance links
    extra = []

    def add(src, dst, g, col, by):
        """one balance link of value sum(g[col]) over the rows where it is positive"""
        g = g[g[col] > 1e-9 / k]
        if len(g) and g[col].sum() > 1e-6 / k:
            extra.append((src, dst, src if src in BALANCE_COLORS else dst, g[col].sum(), _top(g, by, col) if members else ""))

    # losses of the hidden processes, from their carrier
    tp = pd.DataFrame(columns=["process", "p_desc", "p_sector", "node_c", "in", "out", "loss", "gain"])
    if len(t):
        tp = t.pivot_table(index=["process", "p_desc", "p_sector", "node_c"], columns="io", values="value",
                           aggfunc="sum", fill_value=0.0).reset_index()
        tp["loss"] = tp["in"] - tp["out"]
        tp["gain"] = -tp["loss"]
        for (cn, conv), g in tp.groupby(["node_c", tp.p_sector.isin(CONVERSION - {"Storage"})]):
            add(cn, LOSS_CONV if conv else LOSS_GRID, g, "loss", ["process", "p_desc"])
            add(CREATED, cn, g, "gain", ["process", "p_desc"])
    # losses and gains of the drawn processes, at their sector node
    pp = f[~f.node_p.isin(SINK_SECTORS)].pivot_table(index=["process", "p_desc", "p_sector", "node_p"], columns="io",
                                                      values="value", aggfunc="sum", fill_value=0.0)
    pp = pp.reindex(columns=["in", "out"], fill_value=0.0).reset_index()
    pp["loss"] = pp["in"] - pp["out"]
    pp["gain"] = -pp["loss"]
    pp["mat"] = pp.process.isin(set(unmeasured.process))
    for (pn, conv), g in pp.groupby(["node_p", pp.p_sector.isin(CONVERSION)]):
        if conv:
            add(pn, LOSS_CONV, g, "loss", ["process", "p_desc"])
        add(GAIN_MAT, pn, g[g.mat], "gain", ["process", "p_desc"])
        add(CREATED, pn, g[~g.mat], "gain", ["process", "p_desc"])
    # surplus of the commodity balances: thrown away (EQ_Combal), else grid losses (COM_IE); a deficit is an error
    cb["unused"] = 0.0
    if unused is not None and len(unused):
        u = cb.commodity.map(unused).fillna(0.0).clip(lower=0) * cb.c_pj_per_unit / k
        cb["unused"] = u.clip(upper=cb.surplus.clip(lower=0))
    cb["ie"] = cb.surplus - cb.unused
    cb["deficit"] = -cb.ie
    for cn, g in cb.groupby("node_c"):
        add(cn, UNUSED, g, "unused", ["commodity", "c_desc"])
        add(cn, LOSS_GRID, g, "ie", ["commodity", "c_desc"])
        add(DEFICIT, cn, g, "deficit", ["commodity", "c_desc"])
    # nuclear heat comes from primary production (uranium, whose chain in tonnes is not drawn)
    nh = f[f.commodity == "(nuclear heat)"]
    if len(nh):
        for cn, g in nh.groupby("node_c"):
            add(NUC_HEAT, cn, g, "value", ["process", "p_desc"])
    res = pd.concat([res, pd.DataFrame(extra, columns=res.columns)], ignore_index=True)
    res.attrs["checks"] = {"processes": pp, "hidden": tp, "commodities": cb,
                           "dummies": dummies}
    res.attrs["unit"] = unit
    if not members:
        return res
    # what is behind each node, for its hover text: the largest processes of a sector, commodities of a carrier
    nodes = dict(BALANCE_DESC)
    for n, g in f.groupby("node_p"):
        top = g[g.io == "in"].groupby(["process", "p_desc"]).value.sum().sort_values(ascending=False).head(8)
        nodes[n] = f"largest processes (input, {unit}):<br>" + "<br>".join(f"  {p}: {d} ({x:,.0f})" for (p, d), x in top.items())
    for n, g in f.groupby("node_c"):
        top = g[g.io == "out"].groupby(["commodity", "c_desc"]).value.sum().sort_values(ascending=False).head(8)
        nodes[n] = f"main commodities (produced, {unit}):<br>" + "<br>".join(f"  {c}: {d} ({x:,.0f})" for (c, d), x in top.items())
    res.attrs["nodes"] = nodes
    return res


RENEWABLE = {"Solar", "Wind", "Hydro", "Geothermal", "Ambient heat", "Ocean"}
# by-product gases of steel making and coke ovens: thrown away means flared
BYPRODUCT_GASES = {"GASBFG", "GASCOG", "GASIIS", "GASBFT", "GASOXY", "GASBOF"}


def checks(links: pd.DataFrame, forced: set = frozenset(), tol: float = 0.5) -> pd.DataFrame:
    """What the balance of the system view points at, from system_links(...).attrs["checks"]: energy created by a
    process, energy produced and thrown away, energy used and not produced (in the links' unit; above tol PJ).
    forced: commodities with a minimum production bound (COM_BNDPRD LO)."""
    ck = links.attrs.get("checks")
    U = links.attrs.get("unit", "PJ")
    k = units.factor(U)
    tol = tol / k
    cols = ["check", "code", "description", "group", U, "share %", "note"]
    if not ck:
        return pd.DataFrame(columns=cols)
    rows = []
    procs = pd.concat([ck["processes"], ck["hidden"].assign(mat=False).rename(columns={"node_c": "node_p"})],
                      ignore_index=True)
    for r in procs[procs.gain > tol].itertuples(index=False):
        ein = r[procs.columns.get_loc("in")]
        if r.mat:
            rows.append(("Energy in material inputs", r.process, r.p_desc, r.p_sector, r.gain, 100 * r.gain / r.out,
                         f"{r.out:,.1f} {U} out for {ein:,.1f} {U} in: the rest comes with inputs not counted in energy units"))
        else:
            rows.append(("Energy created", r.process, r.p_desc, r.p_sector, r.gain, 100 * r.gain / r.out,
                         f"efficiency {r.out / ein * 100:,.0f} % ({r.out:,.1f} {U} out for {ein:,.1f} {U} in): "
                         "check ACT_EFF, the output shares and the CHP ratio" if ein > 0 else "output without input"))
    cb = ck["commodities"]
    for r in cb[cb.unused > tol].itertuples(index=False):
        note = ("forced by a minimum production bound (COM_BNDPRD LO, zatemp_calibration.dd) above what the end uses "
                "consume" if r.commodity in forced else "by-product gas, flared" if r.commodity in BYPRODUCT_GASES
                else "unused renewable potential, at no cost: with the barrier and no crossover the amount is arbitrary"
                if r.c_carrier in RENEWABLE else "surplus of the balance production >= consumption")
        rows.append(("Produced, not used", r.commodity, r.c_desc, r.c_carrier, r.unused, 100 * r.unused / max(r.out, 1e-9), note))
    dm = ck.get("dummies", pd.Series(dtype=float))
    cost = {"IMPNRGZ": 2222, "IMPMATZ": 2222, "IMPDEMZ": 5555}
    for (com, desc, car, unit, prc), v in dm[dm > 1e-3].items():
        rows.append(("Dummy import", com, desc, car, v / k if unit == "PJ" else float("nan"), float("nan"),
                     f"{v:,.3g} {unit} from {prc} ({cost.get(prc, '')} MEUR per unit): the model's processes cannot "
                     "meet this balance, the data are inconsistent here"))
    for r in cb[cb.deficit > tol].itertuples(index=False):
        rows.append(("Used, not produced", r.commodity, r.c_desc, r.c_carrier, r.deficit,
                     100 * r.deficit / max(r[cb.columns.get_loc("in")], 1e-9), "unit or conversion factor (PJ_PER_KT) error"))
    out = pd.DataFrame(rows, columns=cols)
    out[U] = out[U].round(1)
    out["share %"] = out["share %"].round(1)
    return out.sort_values(["check", U], ascending=[True, False]).reset_index(drop=True)


END_USE = ["Residential", "Commercial", "Industry", "Transport", "Agriculture"]


def final_energy(f: pd.DataFrame, all_regions: bool, unit: str = "PJ") -> pd.DataFrame:
    """Final energy by end-use sector and carrier (in <unit>): the system Sankey's links into the end-use sectors, so
    that distribution steps (RSDELC00: grid electricity -> residential electricity) are not counted twice."""
    links = system_links(f, False, all_regions, members=False, unit=unit)
    links = links[links.target.isin(END_USE) & links.carrier.isin(CARRIER_COLORS) & (links.carrier != "Process heat & services")]
    return links.rename(columns={"target": "sector"})[["sector", "carrier", "value"]]


def commodity_links(f: pd.DataFrame, commodity: str, top: int = 25) -> pd.DataFrame:
    g = f[f.commodity == commodity]
    rows = []
    for io, sub in g.groupby("io"):
        s = sub.groupby(["process", "p_desc"]).value.sum().sort_values(ascending=False)
        if len(s) > top:
            s = pd.concat([s.head(top), pd.Series([s.iloc[top:].sum()], index=pd.MultiIndex.from_tuples([("other", f"{len(s) - top} other processes")]))])
        for (p, d), v in s.items():
            label = f"{p}"
            rows.append((label, commodity, v, d) if io == "out" else (commodity, label, v, d))
    return pd.DataFrame(rows, columns=["source", "target", "value", "members"])


# columns of the system view, left to right: where energy comes from, primary carriers, conversion, final carriers,
# end uses; a node of the detailed view takes the column of its coarse group
SOURCES = {"Primary production", "Imports", "Imports from other regions", GAIN_MAT, CREATED, DEFICIT, DUMMY}
PRIMARY = {"Crude oil", "Coal", "Natural gas", "Bioenergy", "Nuclear", "Wind", "Solar", "Hydro", "Geothermal",
           "Ambient heat", "Ocean"}
CONVERSION = {"Refineries", "Power and heat", "Hydrogen and synfuels", "Fuel blending", "Biofuels and biomass conversion",
              "Other conversion", "Storage", "CO2 capture and storage", "Other"}
COLUMN_X = {"source": 0.01, "primary": 0.22, "conversion": 0.45, "final": 0.7, "end": 0.99}


def column(coarse: str) -> str:
    if coarse in SOURCES:
        return "source"
    if coarse in PRIMARY:
        return "primary"
    if coarse in CONVERSION:
        return "conversion"
    if coarse in CARRIER_COLORS:
        return "final"
    return "end"


def figure(links: pd.DataFrame, node_desc: dict, color_of, title: str, unit: str = "PJ", min_share: float = 0.0,
           coarse_of=None):
    """coarse_of(node) -> its coarse sector or carrier: pins the node to a column (system views)."""
    if links.empty:
        return go.Figure().update_layout(title="No flows for this selection")
    if min_share > 0:
        links = links[links.value >= min_share * links.value.max()]
    nodes = list(dict.fromkeys(list(links.source) + list(links.target)))
    idx = {n: i for i, n in enumerate(nodes)}
    inflow = links.groupby("target").value.sum()
    outflow = links.groupby("source").value.sum()
    ncolor = [color_of(n) for n in nodes]
    ncustom = [f"in {inflow.get(n, 0):,.1f} / out {outflow.get(n, 0):,.1f} {unit}<br>{node_desc.get(n, '')}" for n in nodes]
    lc = {**CARRIER_COLORS, **BALANCE_COLORS}
    lcolor = [_alpha(lc.get(getattr(r, "carrier", ""), "#9e9e9e"), 0.45) for r in links.itertuples()]
    pos = {}
    if coarse_of is not None:
        # x by column; y stacked by size within the column, so that plotly starts from a readable layout
        size = {n: max(inflow.get(n, 0), outflow.get(n, 0)) for n in nodes}
        cols = {}
        for n in nodes:
            cols.setdefault(column(coarse_of(n)), []).append(n)
        for c, members in cols.items():
            members.sort(key=lambda n: -size[n])
            tot = sum(size[n] for n in members) or 1.0
            y = 0.01
            for n in members:
                h = 0.9 * size[n] / tot
                pos[n] = (COLUMN_X[c], min(0.99, y + h / 2))
                y += h + 0.08 / max(1, len(members))
    fig = go.Figure(go.Sankey(
        arrangement="snap",
        node=dict(label=nodes, color=ncolor, pad=14, thickness=16, line=dict(width=0.3, color="#555"),
                  **({"x": [pos[n][0] for n in nodes], "y": [pos[n][1] for n in nodes]} if pos else {}),
                  customdata=ncustom, hovertemplate="<b>%{label}</b><br>%{customdata}<extra></extra>"),
        link=dict(source=[idx[s] for s in links.source], target=[idx[t] for t in links.target], value=links.value,
                  color=lcolor, customdata=links.members,
                  hovertemplate="<b>%{source.label} → %{target.label}</b><br>%{value:,.1f} " + unit +
                                "<br>largest processes:<br>%{customdata}<extra></extra>"),
    ))
    fig.update_layout(title=title, font=dict(size=12), height=720, margin=dict(l=10, r=10, t=50, b=10))
    return fig
