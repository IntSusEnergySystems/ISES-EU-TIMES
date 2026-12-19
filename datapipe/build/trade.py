"""Electricity trade calibrated on 2019-2025 (docs/data/phase1.md sections 74, 126).

Scen_ZATEMP_Calibration's ELC_Trade_calib bounded each country's yearly electricity imports and exports (UC_IRE on the
links TB*, GI* and the external IMPELC-*/EXPELC-*, commodities ELCHIG and GN1) by 0.95-1.05 x its 2010-2014
statistics, with a 2020 point; v5 dropped those UCs with the 2010 base year (model/v5/uc_rebase.csv). The sheet is
rewritten here on Eurostat's imports and exports of electricity (nrg_bal_c IMP/EXP E7000, TJ -> PJ) in the
calibration years (decision D12: 2019, 2023, and 2025 on 2024's; datapipe.build.settings.CALIBRATION):
UCE_CAL-IMP-MIN/-MAX and UCE_CAL-EXP-MIN/-MAX, LO `LOW` x and UP `HIGH` x the year's flow (+ `PLUS` PJ, for the small
flows), interpolation option 1 (no value after 2025: the scenarios trade freely). Switzerland has no
Eurostat balance and keeps no bound, as in the original sheet.

    .venv/bin/python -m datapipe.build.trade [--write]
"""
import argparse
import csv
import sys
from pathlib import Path

import pandas as pd

from datapipe.build.settings import CALIBRATION

ROOT = Path(__file__).resolve().parents[2]
SHEET = Path("SuppXLS") / "Scen_ZATEMP_Calibration" / "ELC_Trade_calib.csv"
TARGET = ROOT / "model" / "v5" / SHEET
EUROSTAT = ROOT / "data" / "sources" / "eurostat" / "nrg_bal_c.parquet"
REGIONS = "AT BE BG CH CY CZ DE DK EE EL ES FI FR HR HU IE IS IT LT LU LV MT NL NO PL PT RO SE SI SK UK".split()
YEARS, LOW, HIGH, PLUS = tuple(CALIBRATION), 0.85, 1.15, 0.5           # milestones; their statistics' year: CALIBRATION
UCS = {"IMP": ("UC_IRE-I", "TB*,GI*,IMPELC-*"), "EXP": ("UC_IRE-E", "TB*,GI*,EXPELC-*")}
# (section 138) a country whose statistics show a transit its links cannot carry in the model's timeslices: Romania's
# 2024 imports (53.8 PJ) and exports (43.1) both at their floors was 10.1 units of UC slack in 2025 in every solve
# since D12 (the imports reached 35.6 PJ, the exports exactly their floor: both directions take the same links at the
# same time). Their floors at LOW_TRANSIT x the flow; the caps as elsewhere
TRANSIT, LOW_TRANSIT = {"RO"}, 0.5


def flows(years=CALIBRATION, path: Path = EUROSTAT) -> pd.DataFrame:
    """(country, IMP|EXP) x milestone -> PJ of electricity traded in the year it is held to (`years`: milestone ->
    year, or the years themselves)"""
    m = dict(years) if isinstance(years, dict) else {int(y): int(y) for y in years}
    stat = {s: k for k, s in m.items()}
    d = pd.read_parquet(path, columns=["nrg_bal", "siec", "geo", "time", "value"])
    d = d[(d["siec"] == "E7000") & d["nrg_bal"].isin(list(UCS)) & d["time"].astype(int).isin(list(stat))]
    d = d.assign(time=d["time"].astype(int).map(stat))
    t = d.pivot_table(index=["geo", "nrg_bal"], columns="time", values="value") / 1000
    t.columns = [int(c) for c in t.columns]
    return t


def sheet(f: pd.DataFrame, regions=REGIONS, transit=TRANSIT) -> list[list[str]]:
    """the ELC_Trade_calib sheet: the original's layout (a definition row, an option row, a row per year)"""
    cols = [g for g in regions if g in f.index.get_level_values(0)]
    head = ["UC_N", "PSET_Set", "PSET_PN", "Pset_CO", "Attribute", "CSET_CN", "Year", str(YEARS[0]), "AllRegions", *cols]
    blank = lambda: [""] * len(head)
    rows = [["~UC_Sets: R_E: AllRegions"], []]
    for lim, kind in (("LO", "MIN"), ("UP", "MAX")):
        rows += [["", "", "", "", "", "", f"~UC_T: UC_RHSRT~{lim}"], head]
        for side, (attr, procs) in UCS.items():
            r = blank()
            r[:8] = [f"UCE_CAL-{side}-{kind}", "IRE", procs, "", attr, "ELCHIG,GN1", "", "1"]
            rows.append(r)
            r = blank()
            r[6], r[8] = "0", "1"
            rows.append(r)
            for y in YEARS:
                r = blank()
                r[6] = str(y)
                for j, g in enumerate(cols, start=9):
                    v = f.at[(g, side), y] if (g, side) in f.index and y in f.columns else float("nan")
                    if pd.notna(v):
                        low = LOW_TRANSIT if (lim == "LO" and g in transit and int(y) > YEARS[0]) else LOW
                        r[j] = repr(round(float((low if lim == "LO" else HIGH) * v + (PLUS if lim == "UP" else 0.0)), 6))
                rows.append(r)
        rows.append([])
    return rows


INTERCONNECTION = Path("SuppXLS") / "Scen_X-YesGrid_MaxINV" / "MS_15_by_2030_regulation.csv"


# the regions the sheet's own note leaves out of the target ("without CY, MT, IE, IS, CH, NO": islands and non-EU),
# of which Ireland was nevertheless in its ~UC_SETS list: NetZero's Irish wind took the target past its two links'
# potential (FR-IE 1.66, IE-UK 2.82 GW from 2045): UC slack in 2050-2060 (section 122)
OUTSIDE_TARGET = ("IE",)


def interconnection_target(rows: list[list[str]]) -> tuple[list[list[str]], list[str]]:
    """UC_Interconn_INV_MS_15pct (each country's interconnectors, weighted, at least 0.1 x its generating capacity from
    2030, 0.15 from 2050) with the region columns that sat past an empty header cell moved into the table: Ireland's
    (0.53) followed UK's after an empty column, outside the table for Veda as for xl2times, so Ireland's side had no
    interconnector and its whole requirement was UC slack (5.8 over 2030-2060; docs/data/phase1.md section 102)"""
    out = [list(r) for r in rows]
    tag = next(i for i, r in enumerate(out) if any(c.strip().startswith("~UC_T") for c in r))
    head = out[tag + 1]
    end = tag + 2
    while end < len(out) and any(c.strip() for c in out[end]):
        end += 1
    moved = []
    for j in range(1, len(head)):
        if head[j - 1].strip() or not (len(head[j].strip()) == 2 and head[j].strip().isupper()):
            continue
        k = j - 1
        while k > 0 and not head[k - 1].strip():
            k -= 1
        if k == 0 or not (len(head[k - 1].strip()) == 2 and head[k - 1].strip().isupper()):
            continue
        for r in out[tag + 1:end]:
            if len(r) > j:
                r[k], r[j] = r[j], ""
        moved.append(head[k])
    for r in out[:tag]:
        for j, cell in enumerate(r):
            if cell.strip().startswith("~UC_SETS:") and "R_E:" in cell:
                pre, regs = cell.split("R_E:", 1)
                keep = [g.strip() for g in regs.split(",") if g.strip() and g.strip() not in OUTSIDE_TARGET]
                r[j] = f"{pre}R_E: {','.join(keep)}"
    return out, moved


def write_v5() -> Path:
    rows, moved = interconnection_target(list(csv.reader(open(ROOT / "model" / "veda" / INTERCONNECTION, newline="",
                                                                encoding="utf-8"))))
    target = ROOT / "model" / "v5" / INTERCONNECTION
    target.parent.mkdir(parents=True, exist_ok=True)
    with open(target, "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh, lineterminator="\n").writerows(rows)
    print(f"{INTERCONNECTION.name}: region columns moved into the table: {', '.join(moved) or 'none'}")
    rows = sheet(flows())
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    with open(TARGET, "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh).writerows(rows)
    print(f"{TARGET.relative_to(ROOT)}: electricity trade bounded on {', '.join(map(str, YEARS))} "
          f"({LOW}-{HIGH} x Eurostat)")
    return TARGET


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    if a.write:
        write_v5()
    else:
        print(flows().round(1).to_string())


if __name__ == "__main__":
    sys.exit(main())
