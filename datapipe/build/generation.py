"""Solar and wind generation held to Eurostat's in the calibration years after 2019 (docs/data/phase1.md section 127).

The model built almost no PV or wind before 2030 (the fifty-fourth BAU: 148 GW of PV in 2023 against Eurostat's 247,
onshore wind 160 against 202): new plants were not the cheapest choice for 2020-2024 at the template's costs, and
nothing held the fleet to history. Each country's generation from solar PV (EEPP_PV, ECHP_PV, EUPVSOL*) and wind
(EEPP_WIND*, EUWINON*, EUWINOF*; their activity is their electricity output, PJ) is now within BANDS x Eurostat's
gross production (PV 0.95-1.05; wind 0.85-1.15: a year's wind is weather, +-10 %, and the existing fleet cannot follow
it: Romania's, Belgium's and Bulgaria's ran above 1.05 x 2024's in the fifty-sixth fast case; section 130) (nrg_bal_peh GEP, RA420 and RA300, GWh -> PJ) in the calibration years after 2019
(decision D12: 2023, and 2025 on 2024's; datapipe.build.settings.CALIBRATION), as UC_CAL_GEN<PV|WIN> (LO) and
UC_CAL_GEN<PV|WIN>UP (UP), interpolation option 1 (nothing after 2025: the scenarios build freely). Generation, not
capacity: Eurostat's capacities are year-end (Germany's 91 GW of PV in 2024 made 75 TWh, 9.5 % of the hours) and the
energy balance is what the calibration holds; the capacity follows with the model's own load factors. 2019 is the
stock's (no new plant in the base year). Countries without Eurostat's production (Switzerland; the UK after 2019) or
with less than MIN_PJ (Iceland's wind) have no bound. The template's potentials for new wind (AU_ELC_WONCAP_*,
AU_ELC_WOFCAP_*: 2010s projections, below what Norway, France and Finland built by 2023) apply from 2030
(model/v5/uc_rebase.csv). Sheet Generation_Calibration of Scen_ZATEMP_Calibration (BAU and NetZero).

    .venv/bin/python -m datapipe.build.generation [--write]
"""
import argparse
import csv
import json
import sys
from pathlib import Path

import pandas as pd

from datapipe.build.settings import CALIBRATION, START

ROOT = Path(__file__).resolve().parents[2]
VEDA, V5 = ROOT / "model" / "veda", ROOT / "model" / "v5"
BOOK = Path("SuppXLS") / "Scen_ZATEMP_Calibration"
SHEET, TITLE = "Generation_Calibration.csv", "Generation Calibration"
PEH = ROOT / "data" / "sources" / "eurostat" / "nrg_bal_peh.parquet"
TYPES = {"PV": ("RA420", "EEPP_PV,ECHP_PV,EUPVSOL*"), "WIN": ("RA300", "EEPP_WIND*,EUWINON*,EUWINOF*")}
YEARS = {m: s for m, s in CALIBRATION.items() if m > START}          # milestone -> the statistics' year
BANDS = {"PV": (0.98, 1.02), "WIN": (0.90, 1.10)}     # inside the gate's tolerance (0.95-1.05 left the cells on the edges; section 138)
MIN_PJ = 0.5
PJ_PER_GWH = 0.0036
REGIONS = "AT BE BG CH CY CZ DE DK EE EL ES FI FR HR HU IE IS IT LT LU LV MT NL NO PL PT RO SE SI SK UK".split()


def production(years: dict = YEARS, path: Path = PEH) -> pd.DataFrame:
    """(type, country) x milestone -> PJ of gross electricity production in the milestone's statistics year"""
    e = pd.read_parquet(path)
    stat = {s: m for m, s in years.items()}
    e = e[(e["nrg_bal"] == "GEP") & (e["unit"] == "GWH") & e["time"].astype(int).isin(stat)
          & e["siec"].isin([s for s, _ in TYPES.values()])]
    e = e.assign(year=e["time"].astype(int).map(stat), type=e["siec"].map({s: t for t, (s, _) in TYPES.items()}))
    t = e.pivot_table(index=["type", "geo"], columns="year", values="value", aggfunc="sum") * PJ_PER_GWH
    t.columns = [int(c) for c in t.columns]
    return t


def sheet(p: pd.DataFrame, regions=REGIONS) -> list[list[str]]:
    """the UC tables: for each type, a LO and an UP table (Wind.csv's layout of Scen_UC_ElcPot: a row per year, the
    activity's coefficient 1, the right-hand sides in the region columns, the interpolation option on the first row)"""
    rows = [["", "~UC_Sets: R_E: AllRegions"], []]
    for lim, side, suffix in (("LO", 0, ""), ("UP", 1, "UP")):
        for t, (_, procs) in TYPES.items():
            k = BANDS[t][side]
            rows += [["", "", f"~UC_T: UC_RHSRT~{lim}"],
                     ["UC_N", "Pset_PN", "Year", "UC_ACT", f"UC_RHSRT~{lim}~0", *regions]]
            for i, y in enumerate(sorted(YEARS)):
                vals = []
                for g in regions:
                    v = p.at[(t, g), y] if (t, g) in p.index and y in p.columns else float("nan")
                    vals.append(repr(round(float(k * v), 6)) if pd.notna(v) and v >= MIN_PJ else "")
                rows.append([f"UC_CAL_GEN{t}{suffix}", procs, str(y), "1", "1" if i == 0 else "", *vals])
            rows.append([])
    return rows


def write_v5() -> pd.DataFrame:
    p = production()
    src, dst = VEDA / BOOK, V5 / BOOK
    dst.mkdir(parents=True, exist_ok=True)
    with open(dst / SHEET, "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh, lineterminator="\n").writerows(sheet(p))
    book = json.loads(((dst if (dst / "_workbook.json").exists() else src) / "_workbook.json").read_text())
    if not any(s["csv"] == SHEET for s in book["sheets"]):
        book["sheets"].append({"title": TITLE, "csv": SHEET})
    (dst / "_workbook.json").write_text(json.dumps(book, indent=1) + "\n")   # (the overlay takes sheets one by one)
    return p


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--write", action="store_true")
    args = a.parse_args(argv)
    p = write_v5() if args.write else production()
    tot = p.groupby(level="type").sum() / 3.6
    print(f"{SHEET}: solar and wind generation in {', '.join(map(str, YEARS))} within {BANDS} x Eurostat "
          f"(TWh, the countries together: {tot.round(0).to_dict()})")


if __name__ == "__main__":
    sys.exit(main())
