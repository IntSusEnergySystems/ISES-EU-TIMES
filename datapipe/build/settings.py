"""SysSettings of the updated model (decisions D1, D10 of docs/data/plan.md): start year 2019 and the milestone years
2019, 2020, 2023, 2025, 2030, 2035, 2040, 2045, 2050, 2060, as a ~Milestoneyears list ("msy10_2019") made active
(the xl2times fork reads such lists; TIMES puts the period boundaries halfway between milestones). Written into the
overlay's copy of SysSettings/TimePeriods.csv.

    .venv/bin/python -m datapipe.build.settings
"""
import csv
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "model" / "veda" / "SysSettings"
TARGET = ROOT / "model" / "v5" / "SysSettings"
START = 2019
MILESTONES = [2019, 2020, 2023, 2025, 2030, 2035, 2040, 2045, 2050, 2060]
NAME = "msy10_2019"


def time_periods(rows: list[list[str]]) -> list[list[str]]:
    """the TimePeriods sheet with the start year, the new milestone list and ActivePDef set"""
    rows = [list(r) for r in rows]
    find = lambda tag: next((i, j) for i, r in enumerate(rows) for j, v in enumerate(r) if v.strip().lower() == tag)
    i, j = find("~startyear")
    rows[i + 1][j] = str(START)
    i, j = find("~activepdef")
    rows[i + 1][j] = NAME
    i, j = find("~milestoneyears")
    header = rows[i + 1]
    col = max(k for k, v in enumerate(header) if v.strip()) + 1
    width = col + 1
    for r in rows:
        r += [""] * (width - len(r))
    header[col] = NAME
    kinds = {k: rows[k][j].strip().lower() for k in range(i + 2, len(rows))}
    slots = [k for k, v in kinds.items() if v == "milestoneyear"]
    if len(slots) < len(MILESTONES):
        raise ValueError(f"~Milestoneyears has {len(slots)} rows, {len(MILESTONES)} needed")
    for k, y in zip(slots, MILESTONES):
        rows[k][col] = str(y)
    return rows


def write_v5() -> Path:
    TARGET.mkdir(parents=True, exist_ok=True)
    rows = list(csv.reader(open(SOURCE / "TimePeriods.csv", newline="", encoding="utf-8")))
    with open(TARGET / "TimePeriods.csv", "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(time_periods(rows))
    if not (TARGET / "_workbook.json").exists():
        shutil.copy2(SOURCE / "_workbook.json", TARGET / "_workbook.json")
    return TARGET


def main(argv=None):
    print(f"-> {write_v5()}")


if __name__ == "__main__":
    sys.exit(main())
