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
import pandas as pd
import plotly.graph_objects as go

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


def system_links(f: pd.DataFrame, detail: bool, all_regions: bool, members: bool = True) -> pd.DataFrame:
    """Links (source, target, carrier, value, members) of the system Sankey from annotated flows."""
    # nuclear fuel is counted in tonnes of uranium: draw it as the heat of the reactor, electricity output / 0.33
    # (the physical energy content method of Eurostat), and leave out the fuel chain (mining, enrichment) in tU
    nuc_in = f[(f.io == "in") & (f.c_carrier == "Nuclear")].process.unique()
    nuc_out = f[f.process.isin(nuc_in) & (f.io == "out") & (f.c_carrier.isin(["Electricity", "Heat"]))]
    nuc = nuc_out.groupby(["process", "p_desc", "p_sector", "p_subsector"], dropna=False).value.sum().reset_index()
    nuc = nuc.assign(commodity="(nuclear heat)", io="in", value=nuc.value / 0.33, c_desc="Nuclear heat (electricity / 0.33)",
                     c_carrier="Nuclear", c_carrier_detail="Nuclear heat", c_unit="PJ")
    f = f[~f.c_carrier.isin(NON_ENERGY) & f.pj.notna()].assign(value=lambda x: x.pj)
    nuc["pj"] = nuc["value"]
    f = pd.concat([f, nuc[[c for c in f.columns if c in nuc.columns]]], ignore_index=True)
    if all_regions:
        f = f[f.p_sector != "Trade"]
    ccol = "c_carrier_detail" if detail else "c_carrier"
    pcol = "p_subsector" if detail else "p_sector"
    # transparent processes: one carrier (coarse) on both sides
    sides = f.groupby(["process", "io"])["c_carrier"].agg(lambda s: frozenset(s)).unstack()
    if {"in", "out"} <= set(sides.columns):
        through = sides[(sides["in"].notna()) & (sides["out"].notna())]
        through = through[[a == b and len(a) == 1 for a, b in zip(through["in"], through["out"])]].index
        f = f[~f.process.isin(through)]
    # trade: imports and exports are separate nodes
    trade = f.p_sector == "Trade"
    f.loc[trade & (f.io == "out"), pcol] = "Imports from other regions"
    f.loc[trade & (f.io == "in"), pcol] = "Exports to other regions"
    f["node_c"] = f[ccol]
    f["node_p"] = f[pcol]
    rows = []
    if members:
        for (io, pn, cn, car), g in f.groupby(["io", "node_p", "node_c", "c_carrier"]):
            top = g.groupby(["process", "p_desc"]).value.sum().sort_values(ascending=False).head(6)
            txt = "<br>".join(f"  {p}: {d} ({x:,.1f})" for (p, d), x in top.items())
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
        if net > 1e-6:
            out.append(r._replace(value=net))
    res = pd.DataFrame(out, columns=links.columns)
    if not members:
        return res
    # what is behind each node, for its hover text: the largest processes of a sector, commodities of a carrier
    nodes = {}
    for n, g in f.groupby("node_p"):
        top = g[g.io == "in"].groupby(["process", "p_desc"]).value.sum().sort_values(ascending=False).head(8)
        nodes[n] = "largest processes (input, PJ):<br>" + "<br>".join(f"  {p}: {d} ({x:,.0f})" for (p, d), x in top.items())
    for n, g in f.groupby("node_c"):
        top = g[g.io == "out"].groupby(["commodity", "c_desc"]).value.sum().sort_values(ascending=False).head(8)
        nodes[n] = "main commodities (produced, PJ):<br>" + "<br>".join(f"  {c}: {d} ({x:,.0f})" for (c, d), x in top.items())
    res.attrs["nodes"] = nodes
    return res


END_USE = ["Residential", "Commercial", "Industry", "Transport", "Agriculture"]


def final_energy(f: pd.DataFrame, all_regions: bool) -> pd.DataFrame:
    """Final energy by end-use sector and carrier (PJ): the system Sankey's links into the end-use sectors, so that
    distribution steps (RSDELC00: grid electricity -> residential electricity) are not counted twice."""
    links = system_links(f, False, all_regions, members=False)
    links = links[links.target.isin(END_USE) & (links.carrier != "Process heat & services")]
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
SOURCES = {"Primary production", "Imports", "Imports from other regions"}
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
    lcolor = [_alpha(CARRIER_COLORS.get(getattr(r, "carrier", ""), "#9e9e9e"), 0.45) for r in links.itertuples()]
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
