"""The buildings' heat pumps held to Eurostat's ambient heat in the calibration years after 2019 (phase1.md 132).

The gate counts the buildings' ambient heat as Eurostat does (RA600 in FC_OTH_HH_E and FC_OTH_CP_E): what their
electric space heaters deliver beyond their electricity (datapipe.validate.ambient_heat). The model's heat-pump fleet
did not follow history after 2019: the households' ambient heat 92 TWh in 2023 against Eurostat's 126 (France 34
against 46, Italy 3.6 against 9.6, Poland 2.4 against 6.8), 93 in 2025 against 2024's 136; the services' 44 against 63
(the fifty-sixth fast case). Each country's ambient heat of the heat-pump families (the households' R_ES-SH-*_ELC-HP*,
air and ground, COP 2.6-3.2; the services' C_ES-SH-*_ELC, _ELC02, _ELC03, the existing mixed stock and the new heat
pumps, 1.1-3.7: the families with an efficiency above 1 in the fifty-sixth BAU) is held within `LOW`-`HIGH` x Eurostat's
in 2023 and 2025 (on 2024's; D12, datapipe.build.settings.CALIBRATION): a UC per sector, UC_FLO +1 on their space-heat
output and -1 on their electricity, and +1 on the ambient heat the new heat pumps take as an input (RSDAHT,
RSDGHT, COMAHT, COMGHT: R_ES-SH-*_ELC02, _ELC04-_ELC11, the services' _ELC04-_ELC08; the stock families have none, so
nothing is counted twice; without them the fifty-seventh fast case's floor could only be met by the stock and took 450
units of slack, section 134) (UC_CAL_AMB<RSD|COM> LO and UC_CAL_AMB<RSD|COM>UP), interpolation option 1. On the
fifty-sixth BAU's 2023 the sum is the gate's ambient heat within 1.5 TWh a country (households 106.7 against 105.2;
the services 30.8 against 36.9). The band
is wider than the others': Eurostat's ambient heat is the member states' estimate (Sweden reports none), and the heat
the pumps deliver displaces the households' gas. No bound below `MIN_PJ` or without Eurostat (Switzerland, the UK).

    .venv/bin/python -m datapipe.build.heatpumps [--write]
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
SHEET, TITLE = "AmbientHeat_Calibration.csv", "Ambient Heat Calibration"
EUROSTAT = ROOT / "data" / "sources" / "eurostat" / "nrg_bal_c.parquet"
SECTORS = {"RSD": ("FC_OTH_HH_E", "R_ES-SH-*_ELC-HP*", "R_ES-*-SPHEAT", "RSDELC"),
           "COM": ("FC_OTH_CP_E", "C_ES-SH-*_ELC,C_ES-SH-*_ELC02,C_ES-SH-*_ELC03", "NR_ES-*-SPHEAT", "COMELC")}
# the new heat pumps take their ambient heat as an explicit input (section 134): every process of the sector
EXPLICIT = {"RSD": ("R_ES-*", "RSDAHT,RSDGHT"), "COM": ("C_ES-*", "COMAHT,COMGHT")}
YEARS = {m: s for m, s in CALIBRATION.items() if m > START}          # milestone -> the statistics' year
# inside the gate's tolerance since the sixty-fourth cycle: at 0.85 every household sat on the floor (0.85-0.88 x
# Eurostat on the sixty-second BAU, 1 of 16 cells within 5 %); 0.96 leaves the gate's margin (phase1.md section 138)
LOW, HIGH, MIN_PJ = 0.96, 1.10, 0.5
REGIONS = "AT BE BG CH CY CZ DE DK EE EL ES FI FR HR HU IE IS IT LT LU LV MT NL NO PL PT RO SE SI SK UK".split()


def ambient(years: dict = YEARS, path: Path = EUROSTAT) -> pd.DataFrame:
    """(sector, country) x milestone -> PJ of Eurostat's ambient heat (RA600) in the milestone's statistics year"""
    stat = {s: m for m, s in years.items()}
    d = pd.read_parquet(path, columns=["nrg_bal", "siec", "geo", "time", "value", "unit"])
    bal = {b: s for s, (b, _, _, _) in SECTORS.items()}
    d = d[(d["siec"] == "RA600") & d["nrg_bal"].isin(bal) & (d["unit"] == "TJ") & d["time"].astype(int).isin(stat)]
    d = d.assign(sector=d["nrg_bal"].map(bal), year=d["time"].astype(int).map(stat))
    t = d.pivot_table(index=["sector", "geo"], columns="year", values="value", aggfunc="sum") / 1000
    t.columns = [int(c) for c in t.columns]
    return t


def sheet(e: pd.DataFrame, regions=REGIONS) -> list[list[str]]:
    """per sector a LO and an UP table: for each year a row of the heat output (UC_FLO 1, the right-hand sides in the
    region columns, the interpolation option on the first year) and a row of the electricity (UC_FLO -1)"""
    rows = [["", "~UC_Sets: R_E: AllRegions"], []]
    for lim, k, suffix in (("LO", LOW, ""), ("UP", HIGH, "UP")):
        for s, (_, procs, heat, elc) in SECTORS.items():
            name = f"UC_CAL_AMB{s}{suffix}"
            rows += [["", "", "", "", "", f"~UC_T: UC_RHSRT~{lim}"],
                     ["UC_N", "Pset_PN", "Cset_CN", "Year", "UC_FLO", f"UC_RHSRT~{lim}~0", *regions]]
            for i, y in enumerate(sorted(YEARS)):
                vals = []
                for g in regions:
                    v = e.at[(s, g), y] if (s, g) in e.index and y in e.columns else float("nan")
                    vals.append(repr(round(float(k * v), 6)) if pd.notna(v) and v >= MIN_PJ else "")
                rows.append([name, procs, heat, str(y), "1", "1" if i == 0 else "", *vals])
                rows.append([name, procs, elc, str(y), "-1", "", *[""] * len(regions)])
                rows.append([name, *EXPLICIT[s], str(y), "1", "", *[""] * len(regions)])
            rows.append([])
    return rows


def write_v5() -> pd.DataFrame:
    e = ambient()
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
    e = write_v5() if args.write else ambient()
    print(f"{SHEET}: the buildings' ambient heat in {', '.join(map(str, YEARS))} within {LOW}-{HIGH} x Eurostat "
          f"(TWh, the countries together: {(e.groupby(level='sector').sum() / 3.6).round(1).to_dict()})")


if __name__ == "__main__":
    sys.exit(main())
