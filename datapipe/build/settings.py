"""SysSettings of the updated model (decisions D1, D10 and D12 of docs/data/plan.md): start year 2019 and the
milestone years 2019, 2023, 2025, 2030, 2035, 2040, 2045, 2050, 2060, as a ~Milestoneyears list ("msy9_2019") made
active (the xl2times fork reads such lists; TIMES puts the period boundaries halfway between milestones: 2019 covers
2019-2021, 2023 2022-2024, 2025 2025-2027). Written into the overlay's copy of SysSettings/TimePeriods.csv.

CALIBRATION (D12) is the one place that says which milestones are held to statistics and to which year's: 2019 and
2023 to their own (JRC-IDEES and Eurostat), 2025 to Eurostat's 2024 until its 2025 balance is published (then 2025:
2025 here, and a rebuild). The builders keyed on years (demand, calibration, trade, extratrade, weather) read it.

The UC slack: Veda gives every user constraint a dummy import, IMPDUCZ, whose flows enter the UC with -1/+1; the
settings price the other dummies (ACTCOST of IMPNRGZ, IMPMATZ 2222, IMPDEMZ 5555) but not this one, so every UC could
be violated at no cost (README section 4.1: the published cases' `_ucfix` variants add the price in a DD file).
Interpolation_etc gets the row ACTCOST 2222 for IMPDUCZ, so that the model's own data carry it.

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
MILESTONES = [2019, 2023, 2025, 2030, 2035, 2040, 2045, 2050, 2060]
NAME = "msy9_2019"
CALIBRATION = {2019: 2019, 2023: 2023, 2025: 2024}       # milestone -> the statistics' year it is held to (D12)
UC_SLACK_COST = 2222                     # MEUR per unit of violation, as the energy dummy IMPNRGZ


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


def dummy_costs(rows: list[list[str]]) -> list[list[str]]:
    """Interpolation_etc with ACTCOST of IMPDUCZ after the other dummies' rows"""
    rows = [list(r) for r in rows]
    if any(len(r) > 5 and r[2] == "ACTCOST" and r[5] == "IMPDUCZ" for r in rows):
        return rows
    k = max(i for i, r in enumerate(rows) if len(r) > 5 and r[2] == "ACTCOST")
    new = [""] * len(rows[k])
    new[2], new[4], new[5] = "ACTCOST", str(UC_SLACK_COST), "IMPDUCZ"
    return rows[:k + 1] + [new] + rows[k + 1:]


def write_v5() -> Path:
    TARGET.mkdir(parents=True, exist_ok=True)
    rows = list(csv.reader(open(SOURCE / "TimePeriods.csv", newline="", encoding="utf-8")))
    with open(TARGET / "TimePeriods.csv", "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(time_periods(rows))
    rows = list(csv.reader(open(SOURCE / "Interpolation_etc.csv", newline="", encoding="utf-8")))
    with open(TARGET / "Interpolation_etc.csv", "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(dummy_costs(rows))
    if not (TARGET / "_workbook.json").exists():
        shutil.copy2(SOURCE / "_workbook.json", TARGET / "_workbook.json")
    return TARGET


def main(argv=None):
    print(f"-> {write_v5()}")


if __name__ == "__main__":
    sys.exit(main())
