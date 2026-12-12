"""The existing power fleet's early retirement after the calibration years (docs/data/phase1.md section 127).

Scen_Power_from_JRC-IDEES-2015's Retirements (read by BAU and NetZero) lets the existing power and CHP plants retire
early (RCAP_BND puts them in PRC_RCAP) but fixes their retirement at 0 between 2000 and 2020 (interpolation option 1),
the wind and solar ones' until 2030. With the published model's milestones the calibration years were history; with
v5's (decision D12: 2019, 2023, 2025) the fleet retired from 2023 to save its fixed costs and was replaced by new plants:
the fifty-fourth BAU retired 9.6 of Germany's 11.8 GW of gas CHP combined cycles in 2023 and built 19 GW of new
combined cycles (Eurostat: Germany's gas capacity 33 GW in 2019, 38 in 2023). The non-coal plants now keep their
capacity through 2025 (FX 0 over 2000-2025); coal and lignite (ELCCOH, ELCCOL) may retire from 2023, as they did
(Germany's 53 GW in 2019, 36 in 2024; the coal cap UC_AUCOALWITHOUTCCS applies from 2023). (Scen_zscaling's
Retirement_control, with the same rule, is read by neither case.)

    .venv/bin/python -m datapipe.build.retirement [--write]
"""
import argparse
import csv
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
VEDA, V5 = ROOT / "model" / "veda", ROOT / "model" / "v5"
SHEET = Path("SuppXLS") / "Scen_Power_from_JRC-IDEES-2015" / "Retirements.csv"
COAL = ("ELCCOH", "ELCCOL")
UNTIL = "2025"                                           # the last calibration year (D12)


def rows_v5(rows: list[list[str]]) -> tuple[list[list[str]], int]:
    """the sheet with its non-renewable row (FX 0 over "2000,2020") split: the non-coal plants over 2000-UNTIL, the
    coal ones as before; the number of rows written (0 on a rerun)"""
    out, n = [], 0
    head = None
    for r in rows:
        cells = [c.strip() for c in r]
        if "Attribute" in cells and "Year" in cells and "Pset_CI" in cells:
            head = cells
            out.append(r)
            continue
        if head is not None and len(r) > head.index("Pset_CI"):
            get = lambda c: cells[head.index(c)]
            if get("LimType") == "FX" and get("Attribute") == "RCAP_BND" and get("Year") == "2000,2020" \
                    and get("Pset_CI") == "-ELCSOL,-ELCWIN":
                keep, coal = list(r), list(r)
                keep[head.index("Year")] = f"2000,{UNTIL}"
                keep[head.index("Pset_CI")] = ",".join(["-ELCSOL", "-ELCWIN", *[f"-{c}" for c in COAL]])
                coal[head.index("Pset_CI")] = ",".join(COAL)
                out += [keep, coal]
                n += 2
                continue
        out.append(r)
    return out, n


def write_v5() -> int:
    rows, n = rows_v5(list(csv.reader(open(VEDA / SHEET, newline="", encoding="utf-8"))))
    (V5 / SHEET).parent.mkdir(parents=True, exist_ok=True)
    with open(V5 / SHEET, "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh).writerows(rows)
    if not (V5 / SHEET.parent / "_workbook.json").exists():
        shutil.copy2(VEDA / SHEET.parent / "_workbook.json", V5 / SHEET.parent / "_workbook.json")
    return n


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--write", action="store_true")
    a = p.parse_args(argv)
    n = write_v5() if a.write else rows_v5(list(csv.reader(open(VEDA / SHEET, newline="", encoding="utf-8"))))[1]
    print(f"{SHEET.name}: {n} rows: the existing non-coal plants without early retirement until {UNTIL}, coal from 2023")


if __name__ == "__main__":
    sys.exit(main())
