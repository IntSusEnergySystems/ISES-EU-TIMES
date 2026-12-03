"""The base year's wood supply where no wood can be traded (docs/data/phase1.md section 73).

The BAU and NetZero cases take their biomass potentials from Scen_BIOPOT_BIOM16_ForestBAU (VFE_Ref: ACT_BND UP on the
supply processes MINBIO*, by country, for 2005-2050). A region with too little wood of its own buys it from its
neighbours through the wood trade links (Trades/ScenTrade__Trade_Links, BI: TB_BIOWOO-G*; Finland 268 PJ in the fast
2019 solve, Austria 93). Croatia is not in that matrix (it sits among the non-model Balkan columns, with Albania,
Bosnia, Montenegro, North Macedonia and Serbia), nor is Iceland: Croatia's wood is its own potential, 24 PJ in
2019-2020 (roundwood 10.2, agricultural residues 9.7, forest residues 1.8, wood waste 2.3), against the 62 PJ of solid
biofuels it produced in 2019 (Eurostat nrg_bal_c PPRD R5110-5150_W6000RI; 54 PJ used at home). The fast solve ran out
of wood there (a marginal value of 1,424 against 5-10 elsewhere): Croatia's households burned 0.64 x Eurostat's
biomass, with 9.6 PJ of their space heat from the dummy import.

Here, for each region outside the wood trade, the wood categories' potential (the ten MINBIO* that give BIOWOO) is
raised to `MARGIN` x its largest 2019-2023 production of solid biofuels, in 2010 and 2020 (so that 2019-2020
interpolate to it) and in a 2023 row added for roundwood (MINBIOWOO), from which the potential returns to the
scenario's by 2030. The difference goes to roundwood; the scenario's potentials from 2030 are unchanged. Black liquor
is in Eurostat's total, but the regions this applies to (Croatia, Iceland) make none. The sheet is rebuilt from
model/veda's at each run (rerunning changes nothing).

    .venv/bin/python -m datapipe.build.biomass [--write]
"""
import argparse
import csv
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
SHEET = Path("SuppXLS") / "Scen_BIOPOT_BIOM16_ForestBAU" / "VFE_Ref.csv"
SOURCE, TARGET = ROOT / "model" / "veda" / SHEET, ROOT / "model" / "v5" / SHEET
LINKS = ROOT / "model" / "veda" / "SuppXLS" / "Trades" / "ScenTrade__Trade_Links" / "BI.csv"
EUROSTAT = ROOT / "data" / "sources" / "eurostat" / "nrg_bal_c.parquet"
WOOD = {"MINBIOWOO", "MINBIOWOOA", "MINBIOWOOW1", "MINBIOWOOW1A", "MINBIOAGRW1", "MINBIOFRSR1", "MINBIOFRSR1A",
        "MINBIOCRP31", "MINBIOCRP41", "MINBIOCRP41A"}
REGIONS = "AT BE BG CH CY CZ DE DK EE EL ES FI FR HR HU IE IS IT LT LU LV MT NL NO PL PT RO SE SI SK UK".split()
MARGIN, YEARS, ROUNDWOOD = 1.1, range(2019, 2024), "MINBIOWOO"


def untraded(path: Path = LINKS, commodity: str = "BIOWOO") -> set:
    """the model regions with no trade link of `commodity` (no entry in its row or its column of the BI matrix)"""
    rows = list(csv.reader(open(path, newline="", encoding="utf-8")))
    i = next(k for k, r in enumerate(rows) if len(r) > 2 and r[2].strip() == commodity)
    head, linked = rows[i], set()
    for r in rows[i + 1:]:
        if len(r) < 3 or not r[2].strip():
            break
        for j, x in enumerate(r[3:], start=3):
            if x.strip() and j < len(head):
                linked |= {r[2].strip(), head[j].strip()}
    return set(REGIONS) - linked


def production(years=YEARS, path: Path = EUROSTAT) -> pd.Series:
    """country -> the largest primary production of solid biofuels in `years` (PJ)"""
    d = pd.read_parquet(path, columns=["nrg_bal", "siec", "geo", "time", "value"])
    d = d[(d["nrg_bal"] == "PPRD") & (d["siec"] == "R5110-5150_W6000RI") & d["time"].astype(int).isin(list(years))]
    return d.groupby("geo")["value"].max().dropna() / 1000


def _num(x: str) -> float:
    try:
        return float(x)
    except ValueError:
        return 0.0


def floor(rows: list[list[str]], target: dict, margin: float = MARGIN) -> tuple[list[list[str]], dict]:
    """the sheet with each region's wood potential at least margin x target (PJ) in 2010, 2020 and 2023;
    region -> PJ added to roundwood in 2020"""
    out = [list(r) for r in rows]
    hi = next(k for k, r in enumerate(out) if "Pset_PN" in r and "Attribute" in r)
    head = out[hi]
    col = {c: head.index(c) for c in target if c in head}
    a, y, p = head.index("Attribute"), head.index("Year"), head.index("Pset_PN")
    wood = {}                                             # (year, process) -> row
    for r in out[hi + 1:]:
        if len(r) > p and r[a].strip() == "ACT_BND" and r[p].strip().upper() in WOOD and r[y].strip().isdigit():
            wood[(int(r[y]), r[p].strip().upper())] = r
    added = {}
    for year in (2010, 2020):
        for c, j in col.items():
            need = margin * target[c] - sum(_num(r[j]) for (yr, _), r in wood.items() if yr == year)
            if need > 1e-9:
                r = wood[(year, ROUNDWOOD)]
                r[j] = repr(_num(r[j]) + need)
                if year == 2020:
                    added[c] = need
    if not added:
        return out, added
    # 2023: the other categories interpolated between 2020 and 2030 (as TIMES does), roundwood the rest
    new = list(wood[(2020, ROUNDWOOD)])
    new[0], new[y] = "", "2023"
    for j in range(p + 1, len(new)):
        new[j] = ""
    for c in added:
        j = col[c]
        others = sum(_num(wood[(2020, q)][j]) + 0.3 * (_num(wood[(2030, q)][j]) - _num(wood[(2020, q)][j]))
                     for (yr, q) in list(wood) if yr == 2020 and q != ROUNDWOOD and (2030, q) in wood)
        own = 0.7 * _num(wood[(2020, ROUNDWOOD)][j]) + 0.3 * _num(wood[(2030, ROUNDWOOD)][j])
        new[j] = repr(max(own, margin * target[c] - others))
    out.insert(out.index(wood[(2020, ROUNDWOOD)]) + 1, new)
    return out, added


def write_v5() -> dict:
    prod = production()
    target = {c: float(prod[c]) for c in sorted(untraded()) if c in prod.index and prod[c] > 0}
    out, added = floor(list(csv.reader(open(SOURCE, newline="", encoding="utf-8"))), target)
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    with open(TARGET, "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh).writerows(out)
    print(f"{TARGET.relative_to(ROOT)}: wood potential where no wood is traded: "
          + (", ".join(f"{c} +{v:.1f} PJ" for c, v in added.items()) or "unchanged"))
    return added


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    if a.write:
        write_v5()
    else:
        print("no wood trade:", sorted(untraded()))


if __name__ == "__main__":
    sys.exit(main())
