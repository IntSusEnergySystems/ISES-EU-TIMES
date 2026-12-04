"""VT_EUReg_IND (docs/data/phase1.md section 6): the industry template recalculated by its own formulas
(datapipe.build.evaluate) after its 2010 inputs are overwritten with the base year's:

- sheet "EUROSTAT_VBE_IND_2010": the industry part of Eurostat's energy balance (TJ) in the old codes (indic_nrg
  B_1018xx by subsector, products 2121 [Coke Oven Coke]...), from nrg_bal_c (INDIC, PRODUCT: the same balance items
  in the 2019 methodology's codes), for every country nrg_bal_c has in that year;
- sheet "Demands_Sources": the physical output of the subsectors that the template takes from JRC-IDEES 2015 (steel,
  aluminium, other non-ferrous metals, cement, ceramics, glass, paper, pulp, printing; kt), from JRC-IDEES 2023
  (OUTPUT.kt.<country>.<subsector>.<process>), EU-27.

The autoproducers' sheets (EUROSTAT_VBE_AutoP-Input, EUROSTAT_AutoP-ElcHeatProd: inputs and electricity and heat
output, 2010) keep their values: the outputs need Eurostat's nrg_bal_peh, and inputs and outputs change together.

    .venv/bin/python -m datapipe.build.ind [--year 2019] [--write]
"""
import argparse
import sys
from pathlib import Path

import openpyxl
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
BOOK = ROOT / "veda-model" / "VT_EUReg_IND_V2p0.xlsx"
BALANCE, DEMANDS = "EUROSTAT_VBE_IND_2010", "Demands_Sources"
INDIC = {"B_101006": "TI_BF_E", "B_101106": "TO_BF", "B_101315": "NRG_BF_E", "B_101605": "FC_IND_NE",
         "B_101800": "FC_IND_E", "B_101805": "FC_IND_IS_E", "B_101810": "FC_IND_NFM_E", "B_101815": "FC_IND_CPC_E",
         "B_101820": "FC_IND_NMM_E", "B_101825": "FC_IND_MQ_E", "B_101830": "FC_IND_FBT_E", "B_101835": "FC_IND_TL_E",
         "B_101840": "FC_IND_PPP_E", "B_101846": "FC_IND_TE_E", "B_101847": "FC_IND_MAC_E", "B_101851": "FC_IND_WP_E",
         "B_101852": "FC_IND_CON_E", "B_101853": "FC_IND_NSP_E"}
PRODUCT = {"2112": ["C0320"], "2115": ["C0110"], "2116": ["C0121"], "2117": ["C0129"], "2118": ["C0210"],
           "2121": ["C0311"], "2122": ["C0312"], "2130": ["C0340"], "2210": ["C0220"], "2230": ["C0330"],
           "2310": ["P1100"], "2330": ["P1200"], "2410": ["S2000"], "3105": ["O4100_TOT"], "3106": ["O4200"],
           "3214": ["O4610"], "3215": ["O4620"], "3220": ["O4630"], "3234": ["O4652XR5210B"], "3235": ["O4651"],
           "3244": ["O4669"], "3246": ["O4653"], "3247": ["O4661XR5230B"], "3250": ["O4640"],
           "3260": ["O4671XR5220B"], "3270A": ["O4680"], "3281": ["O4691"], "3282": ["O4692"], "3283": ["O4695"],
           "3285": ["O4694"], "3286": ["O4693"], "3295": ["O4699"], "4100": ["G3000"], "4210": ["C0350"],
           "4220": ["C0371"], "4230": ["C0360"], "4240": ["C0379"], "5200": ["H8000"], "5532": ["RA410"],
           "5541": ["R5110-5150_W6000RI"], "5542": ["R5300"], "55431": ["W6210"], "55432": ["W6220"],
           "5544": ["R5160"], "5546": ["R5210P", "R5210B"], "5547": ["R5220P", "R5220B"], "5548": ["R5290"],
           "5549": ["R5230P", "R5230B"], "5550": ["RA300"], "6000": ["E7000"], "7100": ["W6100"]}
# Demands_Sources rows taken from JRC-IDEES 2015 -> the 2023 output codes (summed)
OUTPUT = {7: ["ISI.BF_BOF", "ISI.EAF"], 26: ["NFM.PRIM_ALU", "NFM.SEC_ALU"], 27: ["NFM.OTHER_NFM"],
          55: ["NMM.CEM"], 56: ["NMM.CER"], 57: ["NMM.GLASS"], 108: ["PPA.PAPER"], 109: ["PPA.PRINT"],
          110: ["PPA.PULP"]}


BF_OWN_USE_ROWS = {"5200", "5532", "5550", "6000"}       # the template's rows of B_101315 (heat, solar, geothermal, el.)


def balance(year: int, path: Path = ROOT / "data" / "sources" / "eurostat" / "nrg_bal_c.parquet") -> pd.Series:
    """TJ by (old indicator, old product, country) for `year`, in the old balances' blast-furnace convention.

    Since the 2019 methodology, everything a blast furnace takes in (coke, injected coal, oil, gas) is transformation
    input (TI_BF_E) and the gases burnt in the furnace are energy-sector use (NRG_BF_E). The old balances, which the
    template's formulas expect, counted as transformation input only the coke matching the gases produced
    (B_101006 = B_101106) and the rest in iron and steel's final consumption: on 2010 data, iron and steel is
    1,212 PJ in the new convention and 2,205 PJ in the old (EU+). So: B_101006 (coke) = the furnaces' gas output;
    the rest of their input, and their energy-sector use outside B_101315's rows, back into iron and steel
    (B_101805) and the industry total (B_101800)."""
    d = pd.read_parquet(path, columns=["nrg_bal", "siec", "geo", "time", "value"])
    d = d[(d["time"].astype(int) == year) & d["nrg_bal"].isin(INDIC.values())]
    siec = {s: p for p, ss in PRODUCT.items() for s in ss}
    d = d[d["siec"].isin(siec)]
    indic = {v: k for k, v in INDIC.items()}
    d = d.assign(indic=d["nrg_bal"].map(indic), product=d["siec"].map(siec))
    s = d.groupby(["indic", "product", "geo"])["value"].sum(min_count=1).fillna(0.0)
    level = lambda key: s.xs(key, level="indic") if key in s.index.get_level_values("indic") else pd.Series(dtype=float)
    ti, to, own = level("B_101006"), level("B_101106"), level("B_101315")
    gas_out = to.groupby(level="geo").sum()
    coke_in = pd.Series({("2121", g): v for g, v in gas_out.items()}, dtype=float)
    coke_in.index = coke_in.index.set_names(["product", "geo"])
    moved = ti.sub(coke_in, fill_value=0.0)
    moved = moved.add(own[~own.index.get_level_values("product").isin(BF_OWN_USE_ROWS)], fill_value=0.0)
    s = s.to_dict()
    for (p, g), v in moved.items():
        for indic_code in ("B_101805", "B_101800"):
            s[(indic_code, p, g)] = s.get((indic_code, p, g), 0.0) + v
    for (p, g) in ti.index:
        s[("B_101006", p, g)] = 0.0
    for g, v in gas_out.items():
        s[("B_101006", "2121", g)] = v
    out = pd.Series(s)
    out.index = out.index.set_names(["indic", "product", "geo"])
    return out


def outputs(year: int, path: Path = ROOT / "data" / "sources" / "jrc_idees" / "industry.parquet") -> pd.Series:
    """kt by (country, "<subsector>.<process>") for `year` (JRC-IDEES 2023)"""
    d = pd.read_parquet(path, columns=["country", "code", "year", "value"])
    d = d[(d["year"] == year) & d["code"].astype(str).str.startswith("OUTPUT.kt.")].drop_duplicates(["country", "code"])
    key = d["code"].str.split(".").str[3:].str.join(".")
    return pd.Series(d["value"].values, index=pd.MultiIndex.from_arrays([d["country"], key]))


def _code(label) -> str:
    return str(label or "").split(" [")[0].strip()


# IIS's crude-steel routes (rows 35-40: shares of the steel demand, hard-coded 2010 values): the oxygen-converter group
# (blast furnace iron) and the electric group, each set to JRC-IDEES's 2019 output (ISI.BF_BOF, ISI.EAF), split within
# the group as the template does (docs/data/phase1.md section 99)
ROUTE_ROWS = {"AOD": 35, "BOF": 36, "BOFSCR": 37, "DRIEAF": 38, "EAF": 39, "CUPOLA": 40}
ROUTE_GROUPS = {"ISI.BF_BOF": ("BOF", "BOFSCR"), "ISI.EAF": ("EAF", "DRIEAF", "AOD", "CUPOLA")}
IIS_HEADER = 53                                           # the process table's header: the regions' columns


def route_shares(template: dict, bf_bof: float, eaf: float) -> dict:
    """{route: share} of the crude steel: each group's share JRC-IDEES's, split within the group as `template` (route ->
    template share); a group the template leaves empty goes to its first route (BOF, EAF)"""
    total = bf_bof + eaf
    if total <= 0:
        return dict(template)
    out = {}
    for code, group in ROUTE_GROUPS.items():
        share = (bf_bof if code == "ISI.BF_BOF" else eaf) / total
        within = sum(template.get(r, 0.0) for r in group)
        for r in group:
            out[r] = share * (template.get(r, 0.0) / within if within > 0 else float(r == group[0]))
    return out


def route_overrides(out_kt: pd.Series, wb) -> dict:
    """{("IIS", cell): share} of the crude-steel routes for the countries JRC-IDEES has"""
    ws = wb["IIS"]
    import csv
    # the header's cells are formulas (=G$46...): the regions from the published sheet's values (CSV column k = sheet
    # column k + 1)
    rows = list(csv.reader(open(ROOT / "model" / "veda" / "VT_EUReg_IND_V2p0" / "IIS.csv", newline="", encoding="utf-8")))
    cols = {c: k + 1 for k, c in enumerate(rows[IIS_HEADER - 1]) if k >= 6 and len(c) == 2 and c.isupper()}
    out = {}
    for c, j in cols.items():
        bf, ea = out_kt.get((c, "ISI.BF_BOF")), out_kt.get((c, "ISI.EAF"))
        if bf is None or ea is None:
            continue
        # the template's shares as computed (some cells are formulas: EAF = 1 - the others)
        template = {r: float(rows[row - 1][j - 1] or 0.0) for r, row in ROUTE_ROWS.items()}
        for r, v in route_shares(template, float(bf), float(ea)).items():
            out[("IIS", ws.cell(ROUTE_ROWS[r], j).coordinate)] = v
    return out


# the blast furnaces' coke and coal per tonne of iron (IIS rows 146 and 145, hard-coded 2010-era numbers: the
# Netherlands' 18.8 GJ/t against Eurostat's 15.1) from Eurostat's transformation input of the blast furnaces (TI_BF_E,
# 2019 methodology: everything the furnace burns) over the furnaces' iron (docs/data/phase1.md section 101)
BF_ROWS = {"INDCOK": 146, "INDCOA": 145}
COKE = ["C0311", "C0312"]                                 # coke-oven and gas coke; the other solid fuels are coal
SOLIDS = "C0000X0350-0370"


def blast_furnace_inputs(year: int, path: Path = ROOT / "data" / "sources" / "eurostat" / "nrg_bal_c.parquet") -> pd.DataFrame:
    """country x {INDCOK, INDCOA}: PJ of coke and of the other solid fuels into the blast furnaces (TI_BF_E)"""
    d = pd.read_parquet(path, columns=["nrg_bal", "siec", "geo", "time", "value"])
    d = d[(d["nrg_bal"] == "TI_BF_E") & (d["time"].astype(int) == year)]
    v = d.pivot_table(index="geo", columns="siec", values="value", aggfunc="sum").fillna(0.0) / 1000
    coke = v.reindex(columns=COKE, fill_value=0.0).sum(axis=1)
    solid = v[SOLIDS] if SOLIDS in v else 0.0
    return pd.DataFrame({"INDCOK": coke, "INDCOA": (solid - coke).clip(lower=0.0)})


def blast_furnace_overrides(year: int) -> dict:
    """{("IIS", cell): GJ per t of iron} of the blast furnaces' coke and coal, for the countries with a furnace (the
    recalculated IIS's IISBLAFUR00 STOCK, Mt: it follows the routes, not these coefficients) and a TI_BF_E"""
    import csv
    from openpyxl.utils import get_column_letter
    src = ROOT / "model" / "v5" / "VT_EUReg_IND_V2p0" / "IIS.csv"
    rows = list(csv.reader(open(src if src.exists() else ROOT / "model" / "veda" / "VT_EUReg_IND_V2p0" / "IIS.csv",
                                newline="", encoding="utf-8")))
    head = rows[IIS_HEADER - 1]
    stock = next(r for r in rows if len(r) > 4 and r[2] == "IISBLAFUR00" and r[3] == "STOCK")
    inputs = blast_furnace_inputs(year)
    out = {}
    for k, c in enumerate(head):
        if k < 6 or len(c) != 2 or not c.isupper() or c not in inputs.index:
            continue
        try:
            iron = float(stock[k])
        except (ValueError, IndexError):
            continue
        if iron <= 0.01 or inputs.loc[c].sum() <= 0:
            continue
        for com, row in BF_ROWS.items():
            out[("IIS", f"{get_column_letter(k + 1)}{row}")] = float(inputs.at[c, com]) / iron
    return out


# the other iron and steel processes' solid fuels (sinter, pellets, ferro-chrome, AOD converters, finishing) on
# Eurostat's final consumption of the iron and steel industry (FC_IND_IS_E, 2019 methodology: the blast furnaces' coke
# and coal are TI_BF_E, section 101). The finishing mills' coke and coal (IIS rows 57 and 59) are the template's
# residual of the old balance, in which part of the furnaces' coke was final consumption: Austria's 17.2 PJ of coke
# and France's 33.4 of coal against FC_IND_IS_E solids of 6.8 and 4.2 PJ; with the corridor's industry solids at
# FC_IND_E + TI_BF_E they held the furnaces at 0.85-0.97 of their iron (dummy iron in Austria, Finland, France,
# Spain). The finishing mills take what Eurostat leaves after the other processes (0 where nothing is left), and the
# other processes are scaled down where they alone exceed it (docs/data/phase1.md section 111). The same for their
# coke-oven gas (INDCOG: the finishing mills' and the sinter's, Austria's 9.1 PJ against FC_IND_IS_E's 3.2, beyond what
# its coke ovens make: dummy gas), in the countries where Eurostat has coke-oven gas (France's is confidential)
FINISHING = "IISFINPRO00"
SOLID_COMS = ("INDCOK", "INDCOA", "INDCOB", "INDCOL")
COG = "C0350"


def steel_final_solids(year: int, path: Path = ROOT / "data" / "sources" / "eurostat" / "nrg_bal_c.parquet") -> pd.DataFrame:
    """country x {INDCOK, INDCOA}: PJ of coke and of the other solid fuels in the iron and steel industry's final
    consumption (FC_IND_IS_E)"""
    d = pd.read_parquet(path, columns=["nrg_bal", "siec", "geo", "time", "value"])
    d = d[(d["nrg_bal"] == "FC_IND_IS_E") & (d["time"].astype(int) == year)]
    v = d.pivot_table(index="geo", columns="siec", values="value", aggfunc="sum").fillna(0.0) / 1000
    coke = v.reindex(columns=COKE, fill_value=0.0).sum(axis=1)
    solid = v[SOLIDS] if SOLIDS in v else 0.0
    return pd.DataFrame({"INDCOK": coke, "INDCOA": (solid - coke).clip(lower=0.0)})


def steel_final_cog(year: int, path: Path = ROOT / "data" / "sources" / "eurostat" / "nrg_bal_c.parquet") -> pd.DataFrame:
    """country x {INDCOG}: PJ of coke-oven gas in the iron and steel industry's final consumption (FC_IND_IS_E), for
    the countries whose balance has coke-oven gas (their coke ovens' output TO_CO; none: confidential, France)"""
    d = pd.read_parquet(path, columns=["nrg_bal", "siec", "geo", "time", "value"])
    d = d[(d["siec"] == COG) & (d["time"].astype(int) == year) & d["nrg_bal"].isin(["FC_IND_IS_E", "TO_CO"])]
    v = d.pivot_table(index="geo", columns="nrg_bal", values="value", aggfunc="sum").fillna(0.0) / 1000
    v = v[v.get("TO_CO", 0.0) > 0]
    return pd.DataFrame({"INDCOG": v.get("FC_IND_IS_E", 0.0)})


def steel_solid_overrides(year: int) -> dict:
    """{("IIS", cell): GJ per t} of the solid fuels and the coke-oven gas of the iron and steel processes other than the
    blast furnaces, for the countries with a FC_IND_IS_E"""
    out = _steel_overrides(SOLID_COMS, steel_final_solids(year))
    out.update(_steel_overrides(("INDCOG",), steel_final_cog(year)))
    return out


def _steel_overrides(coms: tuple, target: pd.DataFrame) -> dict:
    """{("IIS", cell): GJ per t} of the commodities `coms` into the iron and steel processes other than the blast
    furnaces, so that at their stock they burn `target` (country x commodity, PJ): the coefficients the template's
    constants (the published sheet: a region's cell, or the 2010 default where it is empty), the stocks the
    recalculated sheet's (they follow the routes), so the result does not depend on a previous build's overrides"""
    import csv
    from openpyxl.utils import get_column_letter
    veda = list(csv.reader(open(ROOT / "model" / "veda" / "VT_EUReg_IND_V2p0" / "IIS.csv", newline="", encoding="utf-8")))
    src = ROOT / "model" / "v5" / "VT_EUReg_IND_V2p0" / "IIS.csv"
    built = list(csv.reader(open(src, newline="", encoding="utf-8"))) if src.exists() else veda
    head = veda[IIS_HEADER - 1]
    end = next(i for i in range(IIS_HEADER, len(veda)) if any(x.strip().startswith("~") for x in veda[i]))
    stock = {r[2]: r for r in built[IIS_HEADER:end] if len(r) > 4 and r[3] == "STOCK"}
    uses = [(i, r[2], r[4]) for i, r in enumerate(veda[IIS_HEADER:end], start=IIS_HEADER)
            if len(r) > 5 and r[3] == "INPUT" and r[4] in coms and r[2].startswith("IIS")
            and not r[2].startswith("IISBLAFUR")]
    num = lambda row, k: float(row[k]) if row is not None and k < len(row) and row[k].strip() else None
    out = {}
    for k, c in enumerate(head):
        if k < 6 or len(c) != 2 or not c.isupper() or c not in target.index:
            continue
        coef = {}                                       # row -> (process, commodity, GJ/t, stock)
        for i, p, com in uses:
            a = num(veda[i], k)
            a = num(veda[i], 5) if a is None else a
            s = num(stock.get(p), k) or 0.0
            if a and s > 1e-6:
                coef[i] = (p, com, a, s)
        if not coef:
            continue
        others = sum(a * s for p, _, a, s in coef.values() if p != FINISHING)
        e = float(target.loc[c].sum())
        k_other = min(1.0, e / others) if others > 0 else 1.0
        left = max(0.0, e - others * k_other)
        for i, (p, com, a, s) in coef.items():
            if p != FINISHING and k_other < 1.0:
                out[("IIS", f"{get_column_letter(k + 1)}{i + 1}")] = a * k_other
        # the finishing mills' rows (coke and coal) get the rest, split as Eurostat's (coke and other solids)
        rows = {com: i for i, p, com in uses if p == FINISHING}
        s = num(stock.get(FINISHING), k) or 0.0
        if s > 1e-6:
            for com, i in rows.items():
                part = float(target.at[c, com]) / e if com in target.columns and e > 0 else 0.0
                out[("IIS", f"{get_column_letter(k + 1)}{i + 1}")] = left * part / s
    return out


def overrides(year: int = 2019) -> dict:
    """{(sheet, cell): value} of the template's balance and IDEES output cells (numbers, not formulas)"""
    wb = openpyxl.load_workbook(BOOK, data_only=False)
    out = {}

    def put(ws, r, j, v):
        cell = ws.cell(r, j)
        if v is None or (isinstance(cell.value, str) and cell.value.startswith("=")):
            return
        out[(ws.title, cell.coordinate)] = float(v)

    bal = balance(year)
    have = set(bal.index.get_level_values("geo"))
    ws = wb[BALANCE]
    cols = {ws.cell(6, j).value: j for j in range(5, ws.max_column + 1) if ws.cell(6, j).value in have}
    for r in range(7, ws.max_row + 1):
        indic, product = _code(ws.cell(r, 3).value), _code(ws.cell(r, 4).value)
        if indic not in INDIC or product not in PRODUCT:
            continue
        for c, j in cols.items():
            put(ws, r, j, bal.get((indic, product, c), 0.0))
    out_kt = outputs(year)
    out.update(route_overrides(out_kt, wb))
    out.update(aluminium_overrides(out_kt))
    out.update(blast_furnace_overrides(year))
    out.update(steel_solid_overrides(year))
    ws = wb[DEMANDS]
    for r, codes in OUTPUT.items():
        header = next(k for k in range(r, 0, -1) if ws.cell(k, 4).value == "Region")
        for j in range(5, ws.max_column + 1):
            c = ws.cell(header, j).value
            vals = [out_kt.get((c, x)) for x in codes]
            if c and all(v is not None for v in vals):
                put(ws, r, j, sum(vals))
    return out


FLOORS = Path("SuppXLS") / "Scen_UC-IND" / "UC-IIS.csv"
FLOOR_ROUTE = {"TUC_ISTRUC_CST-BFU": "BOF", "TUC_ISTRUC_CST-SCR": "BOFSCR", "TUC_ISTRUC_CST-CUP": "CUPOLA",
               "TUC_ISTRUC_CST-DRI": "DRIEAF"}


def route_ratios(out_kt: pd.Series) -> dict:
    """{(country, route): new share / template share} of the crude-steel routes (route_shares on JRC-IDEES)"""
    import csv
    rows = list(csv.reader(open(ROOT / "model" / "veda" / "VT_EUReg_IND_V2p0" / "IIS.csv", newline="", encoding="utf-8")))
    out = {}
    for k, c in enumerate(rows[IIS_HEADER - 1]):
        if k < 6 or len(c) != 2 or not c.isupper():
            continue
        bf, ea = out_kt.get((c, "ISI.BF_BOF")), out_kt.get((c, "ISI.EAF"))
        if bf is None or ea is None:
            continue
        template = {r: float(rows[row - 1][k] or 0.0) for r, row in ROUTE_ROWS.items()}
        for r, v in route_shares(template, float(bf), float(ea)).items():
            if template[r] > 0:
                out[(c, r)] = v / template[r]
    return out


def route_floors(rows: list[list[str]], ratios: dict) -> tuple[list[list[str]], int]:
    """Scen_UC-IND's crude-steel share floors (TUC_Istruc_CST-*: a route's output at least a share of the crude steel,
    0.97 x the template's base share in 2011, 0.4 x in 2025, 0.2 x in 2050) lowered with the route's share (`ratios`):
    with the routes on JRC-IDEES Italy's converters fell from 38 to 18 % of its steel and their floors were UC slack
    (docs/data/phase1.md section 103)"""
    out, n, head, route = [list(r) for r in rows], 0, None, None
    for r in out:
        if r and r[0] == "UC_N":
            head = r
            continue
        if head is None or not r or len(r) < len(head):
            continue
        if r[0].strip():
            route = FLOOR_ROUTE.get(r[0].strip().upper())
        if route is None or not r[head.index("Year")].strip():
            continue
        for k, c in enumerate(head):
            f = ratios.get((c, route))
            # only lowered: a floor's basis is not exactly the route's share (Germany's converters 0.306 against a
            # share of 0.30), and a route that grew keeps its old floor within reach
            if f is None or f >= 1 - 1e-12:
                continue
            try:
                v = float(r[k])
            except ValueError:
                continue
            if v:
                r[k] = repr(v * f)
                n += 1
    return out, n


# IAL's aluminium routes (sheet "IAL ICU INF", rows 126-129: Hall-Heroult regular, with point feeders, inert anodes,
# recycling; hard-coded 2010 shares of the aluminium demand): the primary routes take JRC-IDEES's primary share
# (NFM.PRIM_ALU), recycling its secondary one (NFM.SEC_ALU); inert anodes, not commercial in 2019, none in the base year
# (docs/data/phase1.md section 106)
AL_SHEET, AL_CSV, AL_HEADER = "IAL ICU INF", "IAL_ICU_INF.csv", 125
AL_ROWS = {"HHREG": 126, "HHPF": 127, "INERT": 128, "RCY": 129}
AL_GROUPS = {"NFM.PRIM_ALU": ("HHREG", "HHPF"), "NFM.SEC_ALU": ("RCY",)}
AL_FLOORS = Path("SuppXLS") / "Scen_UC-IND" / "UC-IALICU.csv"
AL_FLOOR_ROUTES = {"TUC_ISTRUC_ALU-HHE": ("HHREG", "HHPF"), "TUC_ISTRUC_ALU-ANO": ("INERT",),
                   "TUC_ISTRUC_ALU-RCY": ("RCY",)}


def group_shares(template: dict, outputs: dict, groups: dict) -> dict:
    """{route: share}: each group's share its output's in the total, split within the group as `template`; a group the
    template leaves empty goes to its first route; a route in no group gets 0; `template` itself if nothing is made"""
    total = sum(outputs.values())
    if total <= 0:
        return dict(template)
    out = {r: 0.0 for r in template}
    for code, group in groups.items():
        share = outputs.get(code, 0.0) / total
        within = sum(template.get(r, 0.0) for r in group)
        for r in group:
            out[r] = share * (template.get(r, 0.0) / within if within > 0 else float(r == group[0]))
    return out


def aluminium_table(out_kt: pd.Series) -> dict:
    """{country: (template shares, new shares)} of the aluminium routes, for the countries JRC-IDEES has (columns of
    the published sheet's values)"""
    import csv
    rows = list(csv.reader(open(ROOT / "model" / "veda" / "VT_EUReg_IND_V2p0" / AL_CSV, newline="", encoding="utf-8")))
    out = {}
    for k, c in enumerate(rows[AL_HEADER - 1]):
        if k < 6 or len(c) != 2 or not c.isupper():
            continue
        made = {code: out_kt.get((c, code)) for code in AL_GROUPS}
        if any(v is None for v in made.values()):
            continue
        template = {r: float(rows[row - 1][k] or 0.0) for r, row in AL_ROWS.items()}
        out[c] = (k + 1, template, group_shares(template, {kk: float(v) for kk, v in made.items()}, AL_GROUPS))
    return out


def aluminium_overrides(out_kt: pd.Series) -> dict:
    """{("IAL ICU INF", cell): share} of the aluminium routes"""
    from openpyxl.utils import get_column_letter
    out = {}
    for c, (col, _, new) in aluminium_table(out_kt).items():
        for r, v in new.items():
            out[(AL_SHEET, f"{get_column_letter(col)}{AL_ROWS[r]}")] = v
    return out


def aluminium_floors(rows: list[list[str]], out_kt: pd.Series) -> tuple[list[list[str]], int]:
    """Scen_UC-IND's aluminium route floors (TUC_Istruc_ALU-HHE/-ANO/-RCY) lowered, never raised, with the routes' new
    shares (Poland's Hall-Heroult floor with no primary smelter since 2009: UC slack from 2019; the inert anodes' 0)"""
    table = aluminium_table(out_kt)
    out, n, head, routes = [list(r) for r in rows], 0, None, None
    for r in out:
        if r and r[0] == "UC_N":
            head = r
            continue
        if head is None or not r or len(r) < len(head):
            continue
        if r[0].strip():
            routes = AL_FLOOR_ROUTES.get(r[0].strip().upper())
        if routes is None or not r[head.index("Year")].strip():
            continue
        for k, c in enumerate(head):
            if c not in table:
                continue
            _, old, new = table[c]
            before = sum(old[x] for x in routes)
            if before <= 0:
                continue
            f = sum(new[x] for x in routes) / before
            try:
                v = float(r[k])
            except ValueError:
                continue
            if v and f < 1 - 1e-12:
                r[k] = repr(v * f)
                n += 1
    return out, n


def write_v5(year: int = 2019) -> Path:
    from datapipe.build import evaluate
    import csv
    values, failed = evaluate.recompute(BOOK, overrides(year))
    evaluate.write_sheets(BOOK.name, values)
    print(f"{len(values):,} cells recomputed, {len(failed)} kept as stored")
    rows, n = route_floors(list(csv.reader(open(ROOT / "model" / "veda" / FLOORS, newline="", encoding="utf-8"))),
                           route_ratios(outputs(year)))
    (ROOT / "model" / "v5" / FLOORS).parent.mkdir(parents=True, exist_ok=True)
    with open(ROOT / "model" / "v5" / FLOORS, "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh, lineterminator="\n").writerows(rows)
    print(f"{FLOORS.name}: {n} crude-steel share floors scaled with the routes")
    rows, n = aluminium_floors(list(csv.reader(open(ROOT / "model" / "veda" / AL_FLOORS, newline="", encoding="utf-8"))),
                               outputs(year))
    with open(ROOT / "model" / "v5" / AL_FLOORS, "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh, lineterminator="\n").writerows(rows)
    print(f"{AL_FLOORS.name}: {n} aluminium route floors scaled with the routes")
    return ROOT / "model" / "v5" / BOOK.stem


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--year", type=int, default=2019)
    p.add_argument("--write", action="store_true")
    a = p.parse_args(argv)
    if a.write:
        print(f"-> {write_v5(a.year)}")
        return
    o = overrides(a.year)
    print(f"{len(o)} input cells ({a.year}): {pd.Series([s for s, _ in o]).value_counts().to_dict()}")


if __name__ == "__main__":
    sys.exit(main())
