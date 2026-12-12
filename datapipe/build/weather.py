"""The households' space heat in the calibration years on their weather (docs/data/phase1.md sections 125, 126).

TechHeat-RES's adjustment processes (Adj_<dwelling>-SpHeat: the heaters' output R_ES-*-SpHeat into the dwellings'
need R_ES-*-SpHeat-I) carry each country's weather as their efficiency: 2019's, 1.077 in Germany (a year milder than
the mean: the heaters give less than the need), and the model kept it in every later year, so 2020 and 2023 heated as
2019 did: the households' final energy 0.95 x Eurostat's in both (median). Their efficiency in the calibration years after
2019 (decision D12: 2023, and 2025 on 2024's weather, as its statistics) is 2019's times HDD 2019 / HDD of the year
(Eurostat's heating degree days, nrg_chdd_a), back to 2019's in 2030, through an insert sheet of
Scen_ZATEMP_Calibration (BAU and NetZero). Not in the build's order yet (section 125).

    .venv/bin/python -m datapipe.build.weather [--write]
"""
import argparse
import csv
import json
import re
import sys
from pathlib import Path

import pandas as pd

from datapipe.build.settings import CALIBRATION

ROOT = Path(__file__).resolve().parents[2]
VEDA, V5 = ROOT / "model" / "veda", ROOT / "model" / "v5"
BOOK = Path("SuppXLS") / "Scen_ZATEMP_Calibration"
SHEET, TITLE = "Weather_Milestones.csv", "Weather milestones"
HEAT = Path("VT_EUReg_RSD_V2p0") / "TechHeat-RES.csv"
HDD = ROOT / "data" / "sources" / "eurostat" / "nrg_chdd_a.parquet"
ADJ = re.compile(r"^Adj_[\w-]+-SpHeat$")
BASE, BACK = 2019, 2030
YEARS = {m: s for m, s in CALIBRATION.items() if m > BASE}            # milestone -> the year whose weather it takes


def base_efficiency(rows: list[list[str]]) -> dict:
    """country -> the adjustment processes' efficiency (the EFF table of TechHeat-RES; the same for every dwelling)"""
    head, out = None, {}
    for r in rows:
        if "TechName" in r and "Comm-OUT" in r:
            head = r
            continue
        if head is None or len(r) <= head.index("TechName") or not ADJ.match(r[head.index("TechName")].strip()):
            continue
        for j, c in enumerate(head):
            if len(c) == 2 and c.isupper() and j < len(r) and r[j].strip():
                try:
                    out.setdefault(c, float(r[j]))
                except ValueError:
                    pass
    return out


def hdd(path: Path = HDD) -> pd.DataFrame:
    """country x year: Eurostat's heating degree days"""
    d = pd.read_parquet(path)
    d = d[d["indic_nrg"] == "HDD"]
    return d.pivot_table(index="geo", columns=d["time"].astype(int), values="value", aggfunc="sum")


def sheet(eff: dict, degree: pd.DataFrame) -> tuple[list[list[str]], dict]:
    """the insert table: EFF of Adj_*-SpHeat in the milestones of YEARS (2019's x HDD 2019 / HDD of the milestone's
    year) and BACK (2019's), by country; (country, milestone) -> efficiency"""
    regions = sorted(c for c in eff if c in degree.index and pd.notna(degree.at[c, BASE]) and degree.at[c, BASE] > 0)
    vals = {}
    for c in regions:
        for y, s in YEARS.items():
            h = degree.at[c, s] if s in degree.columns else None
            if h is not None and pd.notna(h) and h > 0:
                vals[(c, y)] = eff[c] * float(degree.at[c, BASE]) / float(h)
        vals[(c, BACK)] = eff[c]
    rows = [["", "~TFM_INS"], ["", "TimeSlice", "LimType", "Attribute", "Year", "Pset_PN", *regions]]
    for y in (*YEARS, BACK):
        rows.append(["", "", "", "EFF", str(y), "Adj_*-SpHeat",
                     *[repr(round(vals[(c, y)], 6)) if (c, y) in vals else "" for c in regions]])
    return rows, vals


def write_v5() -> dict:
    heat = V5 / HEAT if (V5 / HEAT).exists() else VEDA / HEAT
    rows, vals = sheet(base_efficiency(list(csv.reader(open(heat, newline="", encoding="utf-8")))), hdd())
    src, dst = VEDA / BOOK, V5 / BOOK
    dst.mkdir(parents=True, exist_ok=True)               # (the overlay takes sheets one by one: the others stay model/veda's)
    with open(dst / SHEET, "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh, lineterminator="\n").writerows(rows)
    book = json.loads(((dst if (dst / "_workbook.json").exists() else src) / "_workbook.json").read_text())
    if not any(s["csv"] == SHEET for s in book["sheets"]):
        book["sheets"].append({"title": TITLE, "csv": SHEET})
    (dst / "_workbook.json").write_text(json.dumps(book, indent=1) + "\n")
    return vals


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--write", action="store_true")
    a = p.parse_args(argv)
    heat = V5 / HEAT if (V5 / HEAT).exists() else VEDA / HEAT
    vals = write_v5() if a.write else sheet(base_efficiency(list(csv.reader(open(heat, newline="", encoding="utf-8")))), hdd())[1]
    print(f"{SHEET}: the households' weather adjustment in {tuple(YEARS)} for {len({c for c, _ in vals})} countries")


if __name__ == "__main__":
    sys.exit(main())
