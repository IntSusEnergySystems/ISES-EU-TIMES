"""The services' heat per floor area in the calibration years after 2019 (docs/data/phase1.md section 135).

The services' heat follows their buildings: each building type (NRbldg-Offic, -Hosp, -HoRest, -ShopL, -ShopS,
-SpoRecr; AF FX 1 on the stock) takes its space and water heat per floor area (VDA_FLOP of NR_ES-<b>-SpHeat and
-WatHeat, 2019 and 2050, Building_stock's INPUT) and its floor area follows the 2016 projection (ServBldg_Projection).
History did not: Eurostat's services' fuels and heat (FC_OTH_CP_E, all products but electricity) fell from 2019 to 2023
(Germany 0.83, France 0.85, Italy 0.81, the Netherlands 0.82: the energy crisis's savings and milder winters), and the
model's services stayed at 2019's intensity (their oil 1.31 x Eurostat in the fifty-seventh BAU's 2023, the
sector 1.05 x). Their space and water heat per floor area in 2023 and 2025 (on 2024's; D12) is now 2019's times
Eurostat's change since 2019 over the floor area's growth on the projection (clipped to CLIP), through an insert sheet
of Scen_ZATEMP_Calibration (INPUT at 2023 and 2025; the 2050 value and the interpolation option stay). The 2019
values are read from the last regenerated case's DD (as datapipe.build.demand's milestones); countries without
Eurostat (Switzerland, the UK after 2019) keep the template's path.

    .venv/bin/python -m datapipe.build.services_heat [--dd tmp/v5/JRC_BAU/case/output.dd] [--write]
"""
import argparse
import csv
import json
import re
import sys
from pathlib import Path

import pandas as pd

from datapipe.build.settings import CALIBRATION, START

ROOT = Path(__file__).resolve().parents[2]
VEDA, V5 = ROOT / "model" / "veda", ROOT / "model" / "v5"
BOOK = Path("SuppXLS") / "Scen_ZATEMP_Calibration"
SHEET, TITLE = "ServicesHeat_Calibration.csv", "Services Heat Calibration"
SERV = Path("SuppXLS") / "Scen_NewHouses_and_retrofits" / "ServBldg_Projection.csv"
EUROSTAT = ROOT / "data" / "sources" / "eurostat" / "nrg_bal_c.parquet"
BASE_DD = ROOT / "tmp" / "v5" / "JRC_BAU" / "case" / "output.dd"
BUILDINGS = {"NRbldg-HoRest": ("NR_HoRest", "HR"), "NRbldg-Hosp": ("NR_Hosp", "HO"), "NRbldg-Offic": ("NR_Offic", "OF"),
             "NRbldg-ShopL": ("NR_ShopL", "SL"), "NRbldg-ShopS": ("NR_ShopS", "SS"), "NRbldg-SpoRecr": ("NR_SpoRecr", "SR")}
USES = ("SpHeat", "WatHeat")
YEARS = {m: s for m, s in CALIBRATION.items() if m > START}          # milestone -> the statistics' year
CLIP = (0.6, 1.3)


def thermal_index(years: dict = YEARS, path: Path = EUROSTAT) -> dict:
    """(country, milestone) -> Eurostat's services' final energy without electricity in the milestone's statistics
    year over 2019's"""
    want = {START, *years.values()}
    d = pd.read_parquet(path, columns=["nrg_bal", "siec", "geo", "time", "value", "unit"])
    d = d[(d["nrg_bal"] == "FC_OTH_CP_E") & (d["unit"] == "TJ") & d["siec"].isin(["TOTAL", "E7000"])
          & d["time"].astype(int).isin(want)]
    t = d.assign(time=d["time"].astype(int)).pivot_table(index="geo", columns=["time", "siec"], values="value")
    out = {}
    for g in t.index:
        base = t.at[g, (START, "TOTAL")] - t.at[g, (START, "E7000")] if (START, "TOTAL") in t.columns else None
        for m, s in years.items():
            if base is None or pd.isna(base) or base <= 0 or (s, "TOTAL") not in t.columns:
                continue
            v = t.at[g, (s, "TOTAL")] - t.at[g, (s, "E7000")]
            if pd.notna(v) and v > 0:
                out[(g, m)] = float(v / base)
    return out


def floor_growth(rows: list[list[str]], years=tuple(YEARS)) -> dict:
    """(country, demand, milestone) -> the floor area's projection in the milestone over 2019's (linear between the
    sheet's years)"""
    head = next(r for r in rows if "Attribute" in r and "CSET_CN" in r and "Year" in r)
    pts = {}
    for r in rows[rows.index(head) + 1:]:
        if len(r) < len(head) or r[head.index("Attribute")] != "COM_PROJ" or not r[head.index("Year")].strip():
            continue
        for j, c in enumerate(head):
            if len(c) == 2 and c.isupper() and r[j].strip():
                pts.setdefault((c, r[head.index("CSET_CN")]), []).append((int(r[head.index("Year")]), float(r[j])))
    out = {}
    for (c, dem), p in pts.items():
        p = sorted(p)
        at = lambda y: next((va + (vb - va) * (y - a) / (b - a) for (a, va), (b, vb) in zip(p, p[1:]) if a <= y <= b), None)
        v0 = at(START)
        for y in years:
            v = at(y)
            if v0 and v:
                out[(c, dem, y)] = v / v0
    return out


def base_inputs(dd: Path = BASE_DD) -> dict:
    """(country, process, commodity) -> VDA_FLOP of the services' buildings' heat in 2019 (the DD's upper case)"""
    text = dd.read_text(errors="replace")
    m = re.search(r"\nVDA_FLOP ' '/\n(.*?)\n/;", text, flags=re.S)
    out = {}
    for r, y, p, c, v in re.findall(r"'([^']+)'\.'(\d+)'\.'(NRBLDG-[^']+)'\.'([^']+)'\.'ANNUAL' (\S+)", m.group(1) if m else ""):
        if y == str(START):
            out[(r, p, c)] = float(v)
    return out


def sheet(base: dict, index: dict, growth: dict) -> tuple[list[list[str]], int]:
    """the insert table: INPUT of each building type's space and water heat in the milestones; values set"""
    regions = sorted({r for r, _, _ in base})
    rows = [["", "~TFM_INS"], ["", "TimeSlice", "LimType", "Attribute", "Year", "Pset_PN", "Cset_CN", *regions]]
    n = 0
    for b, (dem, code) in BUILDINGS.items():
        for use in USES:
            com = f"NR_ES-{code}-{use}"
            for y in YEARS:
                vals = []
                for g in regions:
                    v0, ix, fg = base.get((g, b.upper(), com.upper())), index.get((g, y)), growth.get((g, dem, y))
                    if v0 is None or ix is None or not fg:
                        vals.append("")
                        continue
                    k = min(max(ix / fg, CLIP[0]), CLIP[1])
                    vals.append(repr(round(v0 * k, 8)))
                    n += 1
                rows.append(["", "", "", "INPUT", str(y), b, com, *vals])
    return rows, n


def write_v5(dd: Path = BASE_DD) -> int:
    serv = list(csv.reader(open(V5 / SERV if (V5 / SERV).exists() else VEDA / SERV, newline="", encoding="utf-8")))
    rows, n = sheet(base_inputs(dd), thermal_index(), floor_growth(serv))
    src, dst = VEDA / BOOK, V5 / BOOK
    dst.mkdir(parents=True, exist_ok=True)
    with open(dst / SHEET, "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh, lineterminator="\n").writerows(rows)
    book = json.loads(((dst if (dst / "_workbook.json").exists() else src) / "_workbook.json").read_text())
    if not any(s["csv"] == SHEET for s in book["sheets"]):
        book["sheets"].append({"title": TITLE, "csv": SHEET})
    (dst / "_workbook.json").write_text(json.dumps(book, indent=1) + "\n")   # (the overlay takes sheets one by one)
    return n


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--dd", type=Path, default=BASE_DD)
    a.add_argument("--write", action="store_true")
    args = a.parse_args(argv)
    if args.write:
        n = write_v5(args.dd)
    else:
        serv = list(csv.reader(open(V5 / SERV, newline="", encoding="utf-8")))
        n = sheet(base_inputs(args.dd), thermal_index(), floor_growth(serv))[1]
    print(f"{SHEET}: {n} heat inputs of the services' buildings in {', '.join(map(str, YEARS))} on Eurostat's change")


if __name__ == "__main__":
    sys.exit(main())
