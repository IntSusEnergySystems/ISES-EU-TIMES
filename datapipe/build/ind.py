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
    ws = wb[DEMANDS]
    for r, codes in OUTPUT.items():
        header = next(k for k in range(r, 0, -1) if ws.cell(k, 4).value == "Region")
        for j in range(5, ws.max_column + 1):
            c = ws.cell(header, j).value
            vals = [out_kt.get((c, x)) for x in codes]
            if c and all(v is not None for v in vals):
                put(ws, r, j, sum(vals))
    return out


def write_v5(year: int = 2019) -> Path:
    from datapipe.build import evaluate
    values, failed = evaluate.recompute(BOOK, overrides(year))
    evaluate.write_sheets(BOOK.name, values)
    print(f"{len(values):,} cells recomputed, {len(failed)} kept as stored")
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
