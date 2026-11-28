"""The Veda workbooks a case is built from: the DD files its run file includes, each traced back to the workbook(s)
Veda wrote it from (scenario files Scen_*, technology files SubRES_* with their _Trans companions, the base-year
templates VT_* with BY_Trans for base.dd, SysSettings for syssettings.dd, the trade files for the trade DD files).

    .venv/bin/python -m datapipe.veda.case_files <run file> <veda model folder>     (prints the list, one per line)
"""
import re
import sys
from pathlib import Path


def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", s.lower())


def case_files(run: Path, veda: Path) -> tuple[list[Path], list[str]]:
    dds = re.findall(r"^\$BATINCLUDE\s+(\S+)\.dd", run.read_text(errors="replace"), flags=re.M | re.I)
    books = [p for p in veda.rglob("*") if p.suffix.lower() in (".xlsx", ".xlsm") and "~$" not in p.name
             and "__README" not in str(p) and "known issues" not in str(p)]
    by = {}
    for b in books:
        stem = norm(re.sub(r"^(scentrade_*|scen_?|subres_?)", "", b.stem, flags=re.I))
        by.setdefault(stem, []).append(b)
    out, missing = [], []
    always = [veda / "SysSettings.xlsx", veda / "BY_Trans.xlsx"] + sorted(veda.glob("VT_*.xls*")) + sorted(veda.glob("Sets_*.xlsx")) + sorted(veda.glob("SuppXLS/Trades/ScenTrade__Trade_Links.xls*"))
    for dd in dds:
        k = norm(dd)
        if k in ("base", "syssettings") or dd.lower().endswith("_ts"):  # base-year templates, settings, timeslices
            continue
        hit = by.get(k, []) + by.get(k + "trans", [])
        if not hit:
            missing.append(dd)
        out += hit
    seen, res = set(), []
    for p in always + out:
        if p.exists() and p not in seen:
            seen.add(p)
            res.append(p)
    return res, missing


if __name__ == "__main__":
    files, missing = case_files(Path(sys.argv[1]), Path(sys.argv[2]))
    print("\n".join(str(f) for f in files))
    if missing:
        print("not found:", " ".join(missing), file=sys.stderr)
