"""The blenders' biofuel floors from 2020 (docs/data/phase1.md section 112).

SUP_Blending (SubRES_22_TECHS_BIOREFINERIES) gives the petrol and diesel blenders floor shares of their biofuels in
its year-less column, which goes to the start year and is extrapolated: bio-ETBE at least 7.6 % of the petrol blend's
mass and ethanol 0.4 % (BLDGSLSP95), biodiesel 3 % of the diesel's (BLDDSL), the same in every country. The model
counts the whole ETBE as biofuel, so the 2019 petrol blend was at least 6.4 % bio (energy) everywhere and, with the
E5 wall's cheap ethanol, 9 %: Italy's 29.7 PJ against Eurostat's 1.3, Germany's 66.3 against 30.1, Greece's 9.1
against 1.1; Malta's, Cyprus's and Latvia's 2019 diesel had less biodiesel than the floor. In 2019 the blend is
Eurostat's (Biofuel_Calibration, UC_CAL_BIO and UC_CAL_BIOUP: 0.97-1.03 x each country's share; calibration.py), and
these floors start in 2020: the year-less value becomes 0 and the 2020 column takes it.

    .venv/bin/python -m datapipe.build.blending [--write]
"""
import argparse
import csv
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
VEDA, V5 = ROOT / "model" / "veda", ROOT / "model" / "v5"
SHEET = Path("SubRES_TMPL") / "SubRES_22_TECHS_BIOREFINERIES" / "SUP_Blending.csv"
BLENDERS = ("BLDGSLSP95", "BLDDSL")
BIOFUELS = ("BIOETBE", "BIOETHA", "BIOEMHV")
FROM = "LO~2020"


def floors_from_2020(rows: list[list[str]]) -> tuple[list[list[str]], list[tuple[str, str, str]]]:
    """the blenders' biofuel floor shares (the year-less LO column) moved to the first LO~2020 column, 0 in the start
    year; [(blender, biofuel, floor)] moved. A row already moved (LO 0) is left: the result does not change on a rerun"""
    out, moved = [list(r) for r in rows], []
    head, tech = None, ""
    for r in out:
        cells = [c.strip() for c in r]
        if "TechName" in cells and "LO" in cells and FROM in cells:
            head, tech = cells, ""
            continue
        if head is None:
            continue
        if not any(cells):
            head = None
            continue
        t = cells[head.index("TechName")]
        if t:
            tech = t
        lo, to, com = head.index("LO"), head.index(FROM), head.index("Comm-IN")
        if tech in BLENDERS and len(r) > max(lo, to) and cells[com] in BIOFUELS and cells[lo]:
            if float(cells[lo]) > 0 and not cells[to]:
                moved.append((tech, cells[com], cells[lo]))
                r[to], r[lo] = r[lo], "0"
    return out, moved


def write_v5() -> list[tuple[str, str, str]]:
    src = V5 / SHEET if (V5 / SHEET).exists() else VEDA / SHEET     # on top of legacy.py's overlay, if any
    rows, moved = floors_from_2020(list(csv.reader(open(src, newline="", encoding="utf-8"))))
    (V5 / SHEET).parent.mkdir(parents=True, exist_ok=True)
    with open(V5 / SHEET, "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh).writerows(rows)
    if not (V5 / SHEET.parent / "_workbook.json").exists():
        shutil.copy2(VEDA / SHEET.parent / "_workbook.json", V5 / SHEET.parent / "_workbook.json")
    return moved


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--write", action="store_true")
    a = p.parse_args(argv)
    if a.write:
        moved = write_v5()
        print(f"{SHEET.name}: {len(moved)} biofuel floors from 2020: " + ", ".join(f"{t} {c} {v}" for t, c, v in moved))
        return
    _, moved = floors_from_2020(list(csv.reader(open(VEDA / SHEET, newline="", encoding="utf-8"))))
    print(moved)


if __name__ == "__main__":
    sys.exit(main())
