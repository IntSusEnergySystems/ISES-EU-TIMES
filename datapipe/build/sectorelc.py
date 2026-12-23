"""The households' and the services' electricity held to Eurostat's in the calibration years after 2019 (docs/data/
phase1.md section 138).

Every carrier of the buildings has its band in 2023 and 2025 but electricity: the heat pumps' ambient heat, road
electricity, the fuels' caps and the milestone corridor. The fifty-ninth fast case's households stood at 0.80 x
Eurostat in Austria, 0.85 in Slovakia and Slovenia, 1.26 x in Cyprus, 1.12 x in Denmark (10 of 27 cells within 5 % in
2023, 8 in 2025), with their appliance demands on Eurostat's change since 2019: the rest is the electric heating and
cooling, free to follow the prices. Each country's electricity consumed by the sector (UC_FLO 1 on the inputs RSDELC
and COMELC of every process of the sector: only the sector's processes take them, so the constraint is exactly the
gate's figure) is now within `LOW`-`HIGH` x Eurostat's (nrg_bal_c FC_OTH_HH_E and FC_OTH_CP_E, E7000, TJ -> PJ; UP +
`PLUS` PJ for the small values) in the calibration years after 2019 (decision D12: 2023, and 2025 on 2024's;
datapipe.build.settings.CALIBRATION), as UC_CAL_SELC<RSD|COM> (LO) and UC_CAL_SELC<RSD|COM>UP (UP), interpolation
option 1 (nothing after 2025). Countries without Eurostat (Switzerland; the UK after 2019) have no bound. One sheet,
SectorElectricity_Calibration of Scen_ZATEMP_Calibration (BAU and NetZero), in the layout of the road electricity sheet
(datapipe.build.roadelc), a pair of tables per sector.

    .venv/bin/python -m datapipe.build.sectorelc [--write]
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
SHEET, TITLE = "SectorElectricity_Calibration.csv", "Sector Electricity Calibration"
EUROSTAT = ROOT / "data" / "sources" / "eurostat" / "nrg_bal_c.parquet"
# sector -> (Eurostat's balance, the processes taking the electricity: every one of the sector's), the commodity
SECTORS = {"RSD": ("FC_OTH_HH_E", "R_ES-*,RCDRELC*,RCWAELC*,RDWAELC*,RLIGELC*,ROELELC*,RREFELC*", "RSDELC"),
           "COM": ("FC_OTH_CP_E", "C_ES-*,NRBLDG_*", "COMELC")}
YEARS = {m: s for m, s in CALIBRATION.items() if m > START}          # milestone -> the statistics' year
# inside the gate's tolerance: the constraint's quantity and the gate's figure differ by a fraction of a per cent, and
# on the sixty-second BAU nearly every cell sat on a band edge (0.949-0.951, 1.050-1.054): 8 of 27 households' cells
# within 5 %, 9 of 29 services' (phase1.md section 138)
LOW, HIGH, PLUS = 0.97, 1.03, 0.05
REGIONS = "AT BE BG CH CY CZ DE DK EE EL ES FI FR HR HU IE IS IT LT LU LV MT NL NO PL PT RO SE SI SK UK".split()


def electricity(years: dict = YEARS, path: Path = EUROSTAT) -> pd.DataFrame:
    """(sector, country) x milestone -> PJ of the sector's electricity in the milestone's statistics year"""
    stat = {s: m for m, s in years.items()}
    d = pd.read_parquet(path, columns=["nrg_bal", "siec", "geo", "time", "value", "unit"])
    d = d[(d["siec"] == "E7000") & (d["unit"] == "TJ") & d["nrg_bal"].isin([b for b, _, _ in SECTORS.values()])
          & d["time"].astype(int).isin(stat)]
    sector = {b: s for s, (b, _, _) in SECTORS.items()}
    t = d.assign(sector=d["nrg_bal"].map(sector), year=d["time"].astype(int).map(stat)).pivot_table(
        index=["sector", "geo"], columns="year", values="value", aggfunc="sum") / 1000
    t.columns = [int(c) for c in t.columns]
    return t


def sheet(e: pd.DataFrame, sector: str, regions=REGIONS) -> list[list[str]]:
    """for one sector a LO and an UP table (RoadElectricity_Calibration's layout): a row per year, the flow's coefficient
    1, the right-hand sides in the region columns, the interpolation option on the first row"""
    _, procs, com = SECTORS[sector]
    rows = []
    for lim, k, plus, suffix in (("LO", LOW, 0.0, ""), ("UP", HIGH, PLUS, "UP")):
        rows += [["", "", "", "", "", f"~UC_T: UC_RHSRT~{lim}"],
                 ["UC_N", "Pset_PN", "Cset_CN", "Year", "UC_FLO", f"UC_RHSRT~{lim}~0", *regions]]
        for i, y in enumerate(sorted(YEARS)):
            vals = []
            for g in regions:
                v = e.at[(sector, g), y] if (sector, g) in e.index and y in e.columns else float("nan")
                vals.append(repr(round(float(k * v + plus), 6)) if pd.notna(v) and v > 0 else "")
            rows.append([f"UC_CAL_SELC{sector}{suffix}", procs, com, str(y), "1", "1" if i == 0 else "", *vals])
        rows.append([])
    return rows


def write_v5() -> pd.DataFrame:
    e = electricity()
    src, dst = VEDA / BOOK, V5 / BOOK
    dst.mkdir(parents=True, exist_ok=True)
    with open(dst / SHEET, "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh, lineterminator="\n").writerows([["", "~UC_Sets: R_E: AllRegions"], []] + [r for s in SECTORS for r in sheet(e, s)])
    book = json.loads(((dst if (dst / "_workbook.json").exists() else src) / "_workbook.json").read_text())
    if not any(s["csv"] == SHEET for s in book["sheets"]):
        book["sheets"].append({"title": TITLE, "csv": SHEET})
    (dst / "_workbook.json").write_text(json.dumps(book, indent=1) + "\n")   # (the overlay takes sheets one by one)
    return e


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--write", action="store_true")
    args = a.parse_args(argv)
    e = write_v5() if args.write else electricity()
    tot = e.groupby(level="sector").sum() / 3.6
    print(f"{SHEET}: the households' and the services' electricity in {', '.join(map(str, YEARS))} within "
          f"{LOW}-{HIGH} x Eurostat (TWh, the countries together: {tot.round(0).to_dict()})")


if __name__ == "__main__":
    sys.exit(main())
