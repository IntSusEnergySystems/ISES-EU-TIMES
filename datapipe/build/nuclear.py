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


EXTENSION = Path("SuppXLS") / "Scen_ZIETASSUMPTIONS" / "INS.csv"
EXTENSION_UC = "AU_NUC_CAPLIFEEXT"


def extension_steps(rows: list[list[str]]) -> tuple[list[list[str]], int]:
    """AU_NUC_CAPLifeExt (the existing reactors and their life-extension retrofits within the fleet's retirement path,
    UC_RHSRT UP by region and year) with each fall held until the year before it: France's path gives the year before
    and the year of each fall, Bulgaria's, Romania's and Slovenia's a single point per level (Bulgaria 1.91 GW in 2015,
    0.95 in 2048), which the interpolation made a ramp under the running units (Kozloduy 5-6's 1.91 GW against 1.79 in
    2019: UC slack in 2019-2035; docs/data/phase1.md section 102)"""
    out = [list(r) for r in rows]
    head_i = next(i for i, r in enumerate(out) if "UC_N" in r and "Region" in r and "Year" in r
                  and any(EXTENSION_UC == c.strip().upper() for x in out[i + 1:i + 2] for c in x))
    head = out[head_i]
    reg, year, rhs = head.index("Region"), head.index("Year"), head.index("UC_RHSRT~UP")
    end = head_i + 1
    while end < len(out) and any(c.strip() for c in out[end]):
        end += 1
    body, n, new = out[head_i + 1:end], 0, []
    for k, r in enumerate(body):
        new.append(r)
        nxt = body[k + 1] if k + 1 < len(body) else None
        if not nxt or r[reg].strip() != nxt[reg].strip() or not r[reg].strip():
            continue
        try:
            y1, v1, y2, v2 = int(r[year]), float(r[rhs]), int(nxt[year]), float(nxt[rhs])
        except ValueError:
            continue
        if y2 - y1 > 1 and v2 < v1 - 1e-9:
            step = list(r)
            step[year] = str(y2 - 1)
            new.append(step)
            n += 1
    return out[:head_i + 1] + new + out[end:], n


# the life-extension retrofits may retire early (section 116): with their 20 years, those bought in the 2040s outlived
# the fleet's licence path (AU_NUC_CAPLifeExt at 0 from 2052 in Bulgaria, falling in France): UC slack in 2050-2060
# (BAU: BG, FR, SK; NetZero: six countries). Any RCAP_BND puts a process in PRC_RCAP (TIMES prepret: OPTION PRC_RCAP <
# RCAP_BND), as Scen_zscaling's Retirement_control does for the existing power plants; LO 0 bounds nothing
RETIRABLE = "EUNUCLIFEEXT,LOWAF_EUNUCLIFEEXT"


def retirable(rows: list[list[str]]) -> list[list[str]]:
    """INS with an insert table, after its title rows, giving the life-extension retrofits an RCAP_BND (LO 0 in 2019):
    early retirement allowed; once, a rerun leaves it"""
    if any(RETIRABLE in r for r in rows):
        return [list(r) for r in rows]
    w = max(len(r) for r in rows)
    pad = lambda r: r + [""] * (w - len(r))
    table = [pad(["", "~TFM_INS"]), pad(["", "TimeSlice", "LimType", "Attribute", "Year", "AllRegions", "Pset_PN"]),
             pad(["", "", "LO", "RCAP_BND", "2019", "0", RETIRABLE]), pad([])]
    return [list(r) for r in rows[:2]] + table + [list(r) for r in rows[2:]]


def write_v5() -> int:
    out, n = extension_steps(list(csv.reader(open(VEDA / EXTENSION, newline="", encoding="utf-8"))))
    out = retirable(out)
    _write(EXTENSION, out)
    print(f"{EXTENSION.name}: {n} steps in the reactors' life-extension path")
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
