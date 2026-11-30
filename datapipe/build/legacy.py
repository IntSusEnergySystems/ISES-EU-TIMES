"""Bounds that never applied in the published model must not start applying with the base year 2019 (docs/data/
phase1.md section 20).

A value without a year in a SubRES or scenario table goes to the start year. Where the same row also gives the
published base year (an attribute column "X" and "X~2010"), the 2010 value overrode it in the published model and the
year-less one never applied; with the start year 2019 it becomes the 2019 value. For a bound that is new data: the
E85 blender's activity floor (SUP_Blending: BNDACT~LO 0.12, ~2010 0, ~2030 0) forced 0.12 PJ of E85 in 2019 in every
region, which no base-year vehicle burns, and the first v5 model with no new technology in the base year was
infeasible. Here, for bound attributes, the year-less value takes the row's 2010 value in the overlay. Other
attributes keep Veda's meaning (the nuclear plants' long-run availability, AFA, from 2019 instead of 2010's actual).

    .venv/bin/python -m datapipe.build.legacy [--write]
"""
import argparse
import csv
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
VEDA, V5 = ROOT / "model" / "veda", ROOT / "model" / "v5"
OLD_BASE = "2010"
BOUND = re.compile(r"^(BND|ACT_BND|CAP_BND|NCAP_BND|COM_BND|FLO_BND|IRE_BND|SHARE|FLO_SHAR)", re.I)


def pairs(head: list[str]) -> list[tuple[int, int]]:
    """(year-less column, 2010 column) of the bound attributes in a header row"""
    h = [x.strip() for x in head]
    out = []
    for j, x in enumerate(h):
        m = re.fullmatch(rf"(.+?)~{OLD_BASE}", x, flags=re.I)
        if m and m.group(1) in h and BOUND.match(m.group(1)):
            out.append((h.index(m.group(1)), j))
    return out


def rewrite(rows: list[list[str]]) -> tuple[list[list[str]], int]:
    out, n = [list(r) for r in rows], 0
    for i, head in enumerate(out):
        ps = pairs(head)
        if not ps:
            continue
        for r in out[i + 1:]:
            if not any(c.strip() for c in r):
                break
            for a, b in ps:
                if len(r) > max(a, b) and r[a].strip() and r[b].strip() and r[a].strip() != r[b].strip():
                    r[a] = r[b]
                    n += 1
    return out, n


def write_v5() -> list[tuple[str, int]]:
    done = []
    for f in sorted(VEDA.rglob("*.csv")):
        rel = f.relative_to(VEDA)
        if str(rel).startswith(("VT_", "BY_", "SysSettings")):
            continue
        src = V5 / rel if (V5 / rel).exists() else f          # on top of another builder's overlay, if any
        rows, n = rewrite(list(csv.reader(open(src, newline="", encoding="utf-8"))))
        if n:
            (V5 / rel).parent.mkdir(parents=True, exist_ok=True)
            with open(V5 / rel, "w", newline="", encoding="utf-8") as fh:
                csv.writer(fh).writerows(rows)
            if not (V5 / rel.parent / "_workbook.json").exists():
                shutil.copy2(f.parent / "_workbook.json", V5 / rel.parent / "_workbook.json")
            done.append((str(rel), n))
    return done


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--write", action="store_true")
    a = p.parse_args(argv)
    if a.write:
        for rel, n in write_v5():
            print(f"{rel}: {n}")
        return
    for f in sorted(VEDA.rglob("*.csv")):
        rel = f.relative_to(VEDA)
        if not str(rel).startswith(("VT_", "BY_", "SysSettings")):
            n = rewrite(list(csv.reader(open(f, newline="", encoding="utf-8"))))[1]
            if n:
                print(f"{rel}: {n}")


if __name__ == "__main__":
    sys.exit(main())
