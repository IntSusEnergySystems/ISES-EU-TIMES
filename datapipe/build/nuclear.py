"""The new nuclear units of the updated model on their actual or current dates (docs/data/phase1.md section 36).

SubRES_00_Nuc-EU gives the units under construction or committed in 2013 a fixed investment (NCAP_BND FX) in a
year, with START and END that year, and SubRes_00_Nuc-EU_Trans repeats the year among the "plants with firm
commitment" (NCAP_BND N, the year before). With the base year 2019 the units dated before it became past capacity
(run_folder's past investments): Olkiluoto 3, Flamanville 3 and Mochovce 3-4, 4 GW, generated from 2019; Temelin 3-4,
cancelled in 2014, were built in 2023-2024, and Hinkley Point C and Sizewell C, 6 GW, in 2023. The dates come from
model/v5/nuclear_plans.csv (operators' statements, each with its note); a unit without a year is cancelled (no fixed
investment, START 2100 as the template's own Scen_ENUC_PlannedKilled does for Olkiluoto 4). The other planned units
(capacity options with an upper bound) keep their values.

    .venv/bin/python -m datapipe.build.nuclear [--write]
"""
import argparse
import csv
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
VEDA, V5 = ROOT / "model" / "veda", ROOT / "model" / "v5"
STOCK = Path("SubRES_TMPL") / "SubRES_00_Nuc-EU"
TRANS = Path("SubRES_TMPL") / "SubRes_00_Nuc-EU_Trans" / "Updates.csv"
PLANS = V5 / "nuclear_plans.csv"
NEVER = "2100"


def plans(path: Path = PLANS) -> dict:
    """process -> its year (None: cancelled)"""
    return {r["process"].upper(): (r["year"].strip() or None) for r in csv.DictReader(open(path, newline="", encoding="utf-8"))}


def rewrite_stock(rows: list[list[str]], dates: dict) -> tuple[list[list[str]], int]:
    """the ~FI_T rows of the units in `dates`: Year, START and END (where given) at the new year; cancelled units without
    their fixed investment and with START 2100"""
    out, n = [list(r) for r in rows], 0
    head = next((r for r in out if "TechName" in r and "START" in r), None)
    if head is None:
        return out, 0
    h = [c.strip() for c in head]
    for r in out[out.index(head) + 1:]:
        if len(r) <= h.index("END") or r[h.index("TechName")].strip().upper() not in dates:
            continue
        year = dates[r[h.index("TechName")].strip().upper()]
        if year:
            r[h.index("Year")] = r[h.index("START")] = year
            if r[h.index("END")].strip():
                r[h.index("END")] = year
        else:
            if "NCAP_BND~FX" in h:
                r[h.index("NCAP_BND~FX")] = ""
            r[h.index("START")] = NEVER
        n += 1
    return out, n


def rewrite_trans(rows: list[list[str]], dates: dict) -> tuple[list[list[str]], int]:
    """the "firm commitment" rows (TFM_DINS-AT: NCAP_BND N at the year, the year before) at the new year"""
    out, n, head = [list(r) for r in rows], 0, None
    for r in out:
        if "PSET_PN" in r and "NCAP_BND" in r and "Year" in r:
            head = r
            continue
        if head is None or len(r) <= head.index("NCAP_BND"):
            continue
        year = dates.get(r[head.index("PSET_PN")].strip().upper(), False)
        if year:
            r[head.index("Year")], r[head.index("NCAP_BND")] = year, str(int(year) - 1)
            n += 1
    return out, n


def _write(rel: Path, rows: list[list[str]]) -> None:
    (V5 / rel).parent.mkdir(parents=True, exist_ok=True)
    with open(V5 / rel, "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh).writerows(rows)
    shutil.copy2(VEDA / rel.parent / "_workbook.json", V5 / rel.parent / "_workbook.json")


def write_v5() -> int:
    dates, total = plans(), 0
    for f in sorted((VEDA / STOCK).glob("ELC_*.csv")):
        out, n = rewrite_stock(list(csv.reader(open(f, newline="", encoding="utf-8"))), dates)
        if n:
            _write(STOCK / f.name, out)
            print(f"{f.name}: {n} units")
            total += n
    out, n = rewrite_trans(list(csv.reader(open(VEDA / TRANS, newline="", encoding="utf-8"))), dates)
    _write(TRANS, out)
    print(f"{TRANS.name}: {n} commitment rows")
    return total


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--write", action="store_true")
    a = p.parse_args(argv)
    if a.write:
        write_v5()
        return
    for k, v in plans().items():
        print(f"{k:24s} {v or 'cancelled'}")


if __name__ == "__main__":
    sys.exit(main())
