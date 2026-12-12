"""A base-year case for debugging: a built run folder cut to its first periods (docs/data/phase1.md section 71).

Most of phase 1's problems are in the base year (2019): dummy imports where a stock falls short, a floor above a cap,
a calibration bound that binds. A full solve (31 regions, ten periods to 2060) takes about an hour of a 40-core job
after its queue; the same model cut to 2019 and the next milestone (2020 until decision D12, 2023 since) is a tenth
of the LP, solves in four minutes on 16 cores, and shows the base year's dummies and slack as the full solve does. The years after the cut do not exist for it: what
binds only later (the 2030 targets, the policies, the investments) is out of its sight, so a fast case is for the
base year only, and a full solve stays the measure of a change.

The cut:
- the run file's SET MILESTONYR is the given years;
- the UC periods (UC_T_EACH, UC_T_SUM, UC_T_SUCC) of years outside them are dropped;
- a (region, UC) left without any period is dropped too (its regional right-hand sides UC_RHSR* removed): TIMES
  gives a UC without a period in the horizon every period, so the run folder's UCs that start in 2023
  (`model/v5/uc_rebase.csv` skip_start_year: coal without CCS, the gasoline cars' share) would bind in 2019 and 2020
  (the first fast solve: 51 units of car-share slack and 29 of coal slack that the full solve does not have);
- the other DD files are linked unchanged (output.dd is copied without those rows when there are any).

    .venv/bin/python datapipe/veda/fast_case.py <case folder> <new folder> [--years 2019,2023]
"""
import argparse
import re
import shutil
import sys
from collections import defaultdict
from pathlib import Path

PERIOD_SETS = ("UC_T_EACH", "UC_T_SUM", "UC_T_SUCC")
SECTION = re.compile(r"^(?:SET\s+)?([A-Z_]+)(?: ' '/)?\s*$")
KEY = re.compile(r"'([^']*)'")


def cut_run(text: str, years: list[int]) -> str:
    """the run file with its SET MILESTONYR cut to `years`"""
    new, n = re.subn(r"(?im)^(\s*SET\s+MILESTONYR\s*/)[^/]*(/\s*;?)", lambda m: m.group(1) + ",".join(map(str, years)) + m.group(2),
                     text, count=1)
    if not n:
        raise ValueError("no SET MILESTONYR in the run file")
    return new


def _sections(lines):
    """(section name or None, line) for each line of a DD file"""
    name = None
    for line in lines:
        if name and line.startswith("/;"):
            yield name, line
            name = None
            continue
        m = SECTION.match(line.rstrip("\r\n")) if not line.startswith("'") else None
        if m and m.group(1) not in ("PARAMETER", "SET"):
            name = m.group(1)
        yield name, line


def uc_periods(lines) -> dict:
    """{(region, UC): {years}} of the UC period sets"""
    out = defaultdict(set)
    for name, line in _sections(lines):
        if name in PERIOD_SETS and line.startswith("'"):
            k = KEY.findall(line)
            if len(k) == 3 and k[2].isdigit():
                out[(k[0], k[1])].add(int(k[2]))
    return out


def without_periods(periods: dict, years: list[int]) -> set:
    """the (region, UC) whose periods all fall outside the years kept"""
    lo, hi = min(years), max(years)
    return {k for k, ys in periods.items() if not any(lo <= y <= hi for y in ys)}


def cut_lines(lines, years: list[int], dropped: set):
    """the DD lines without the UC periods outside `years` and without the regional RHS of the `dropped` UCs"""
    keep = {str(y) for y in years}
    for name, line in _sections(lines):
        if name and line.startswith("'"):
            k = KEY.findall(line)
            if name in PERIOD_SETS and k and k[-1] not in keep:
                continue
            if name and name.startswith("UC_RHSR") and len(k) >= 2 and (k[0], k[1]) in dropped:
                continue
        yield line


def make(case: Path, dst: Path, years: list[int]) -> Path:
    if dst.exists():
        shutil.rmtree(dst)
    dst.mkdir(parents=True)
    dds = sorted(f for f in case.iterdir() if f.suffix == ".dd")
    periods = defaultdict(set)
    for f in dds:
        if f.name != "ts.dd":
            with f.open(errors="replace") as h:
                for k, v in uc_periods(h).items():
                    periods[k] |= v
    dropped = without_periods(periods, years)
    for f in case.iterdir():
        if f.suffix == ".run":
            (dst / f.name).write_text(cut_run(f.read_text(), years))
        elif f.suffix == ".dd" and f.name != "ts.dd":
            with f.open(errors="replace") as h:
                touched = any((n in PERIOD_SETS or (n or "").startswith("UC_RHSR")) for n, _ in _sections(h))
            if not touched:
                (dst / f.name).symlink_to(f.resolve())
                continue
            with f.open(errors="replace", newline="") as h, (dst / f.name).open("w", newline="") as o:
                o.writelines(cut_lines(h, years, dropped))
        elif f.name == "ts.dd":
            (dst / f.name).symlink_to(f.resolve())
        elif f.is_file():
            shutil.copy2(f, dst / f.name)
    (dst / "fast_case.log").write_text(
        f"milestones {','.join(map(str, years))}; (region, UC) without a period in them, dropped: {len(dropped)}\n"
        + "".join(f"{r},{u}\n" for r, u in sorted(dropped)))
    return dst


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("case")
    p.add_argument("dst")
    p.add_argument("--years", default="2019,2023")
    a = p.parse_args(argv)
    d = make(Path(a.case), Path(a.dst), [int(y) for y in a.years.split(",")])
    print(f"{d}: {a.years}; {(d / 'fast_case.log').read_text().splitlines()[0]}")


if __name__ == "__main__":
    sys.exit(main())
