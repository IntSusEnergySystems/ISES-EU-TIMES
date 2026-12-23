"""Road transport's electricity held to Eurostat's in the calibration years after 2019 (docs/data/phase1.md 127).

The model's electric cars and vans took off from 2020 at the template's costs: road electricity 74 TWh in the
fifty-fourth BAU's 2023 and 117 in 2025 against Eurostat's 19 (2023) and 25 (2024) (Germany 13.3 against 4.5, Italy 8.3
against 0.8), the gate's transport electricity at twice Eurostat's. Each country's road vehicles' electricity (UC_FLO 1
on the inputs TRAELC and TRAELC_EV of TRA_CAR/LCV/BUS/MOP/MOT/HDT_*: the charging stations' output and the stock's
direct supply; rail outside) is now between `LOW` and `HIGH` x Eurostat's (nrg_bal_c FC_TRA_ROAD_E, E7000, TJ -> PJ;
UP + `PLUS` PJ for the small values) in the calibration years after 2019 (decision D12: 2023, and 2025 on 2024's;
datapipe.build.settings.CALIBRATION), as UC_CAL_ROADELC (LO) and UC_CAL_ROADELCUP (UP), interpolation option 1
(nothing after 2025). Countries without Eurostat (Switzerland; the UK after 2019) have no bound. Sheet
RoadElectricity_Calibration of Scen_ZATEMP_Calibration (BAU and NetZero), in the layout of the effort-sharing sheet
(Scen_CO2target_NONETS_2030/ESRnonETS: coefficient column, right-hand sides in the region columns).

    .venv/bin/python -m datapipe.build.roadelc [--write]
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
SHEET, TITLE = "RoadElectricity_Calibration.csv", "Road Electricity Calibration"
EUROSTAT = ROOT / "data" / "sources" / "eurostat" / "nrg_bal_c.parquet"
VEHICLES = "TRA_CAR_*,TRA_LCV_*,TRA_BUS_*,TRA_MOP_*,TRA_MOT_*,TRA_HDT_*"
CARRIERS = "TRAELC,TRAELC_EV"
YEARS = {m: s for m, s in CALIBRATION.items() if m > START}          # milestone -> the statistics' year
LOW, HIGH, PLUS = 0.97, 1.03, 0.05            # inside the gate's tolerance (section 138: 0.95-1.05 left the cells on the edges)
REGIONS = "AT BE BG CH CY CZ DE DK EE EL ES FI FR HR HU IE IS IT LT LU LV MT NL NO PL PT RO SE SI SK UK".split()


def road_electricity(years: dict = YEARS, path: Path = EUROSTAT) -> pd.DataFrame:
    """country x milestone -> PJ of road transport's electricity in the milestone's statistics year"""
    stat = {s: m for m, s in years.items()}
    d = pd.read_parquet(path, columns=["nrg_bal", "siec", "geo", "time", "value", "unit"])
    d = d[(d["nrg_bal"] == "FC_TRA_ROAD_E") & (d["siec"] == "E7000") & (d["unit"] == "TJ")
          & d["time"].astype(int).isin(stat)]
    t = d.assign(year=d["time"].astype(int).map(stat)).pivot_table(index="geo", columns="year", values="value",
                                                                   aggfunc="sum") / 1000
    t.columns = [int(c) for c in t.columns]
    return t


def sheet(e: pd.DataFrame, regions=REGIONS) -> list[list[str]]:
    """a LO and an UP table: a row per year, the flows' coefficient 1, the right-hand sides in the region columns, the
    interpolation option on the first row"""
    rows = [["", "~UC_Sets: R_E: AllRegions"], []]
    for lim, k, plus, name in (("LO", LOW, 0.0, "UC_CAL_ROADELC"), ("UP", HIGH, PLUS, "UC_CAL_ROADELCUP")):
        rows += [["", "", "", "", "", f"~UC_T: UC_RHSRT~{lim}"],
                 ["UC_N", "Pset_PN", "Cset_CN", "Year", "UC_FLO", f"UC_RHSRT~{lim}~0", *regions]]
        for i, y in enumerate(sorted(YEARS)):
            vals = []
            for g in regions:
                v = e.at[g, y] if g in e.index and y in e.columns else float("nan")
                vals.append(repr(round(float(k * v + plus), 6)) if pd.notna(v) and v > 0 else "")
            rows.append([name, VEHICLES, CARRIERS, str(y), "1", "1" if i == 0 else "", *vals])
        rows.append([])
    return rows


def write_v5() -> pd.DataFrame:
    e = road_electricity()
    src, dst = VEDA / BOOK, V5 / BOOK
    dst.mkdir(parents=True, exist_ok=True)
    with open(dst / SHEET, "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh, lineterminator="\n").writerows(sheet(e))
    book = json.loads(((dst if (dst / "_workbook.json").exists() else src) / "_workbook.json").read_text())
    if not any(s["csv"] == SHEET for s in book["sheets"]):
        book["sheets"].append({"title": TITLE, "csv": SHEET})
    (dst / "_workbook.json").write_text(json.dumps(book, indent=1) + "\n")   # (the overlay takes sheets one by one)
    return e


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--write", action="store_true")
    args = a.parse_args(argv)
    e = write_v5() if args.write else road_electricity()
    print(f"{SHEET}: road electricity in {', '.join(map(str, YEARS))} within {LOW}-{HIGH} x Eurostat "
          f"(TWh, the countries together: {(e.sum() / 3.6).round(1).to_dict()})")


if __name__ == "__main__":
    sys.exit(main())
