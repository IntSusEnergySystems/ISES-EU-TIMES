"""Excel workbooks to CSV, one file per sheet, so that they can be versioned and diffed with git.

    .venv/bin/python scripts/xlsx2csv.py <workbook.xlsx | folder> ... --out <folder> [--formulas]

Each workbook becomes <out>/<workbook name>/<sheet>.csv, with _workbook.json (its file name, its sheets in order): the values the workbook shows (the cached results of its
formulas), trailing empty rows and columns removed, cells written as text exactly as Excel stores them (numbers in
full precision, dates in ISO form). With --formulas, a cell that holds a formula is written as the formula instead
(=SUM(...)), which keeps how the workbook computes its values, but not their result.
A folder is searched for *.xlsx, *.xlsm and *.xls (the latter needs xlrd).
"""
import csv
import datetime as dt
import json
import re
import sys
from pathlib import Path

import openpyxl


def cell_text(v) -> str:
    if v is None:
        return ""
    if isinstance(v, float):
        return repr(v) if v != int(v) or abs(v) >= 1e16 else str(int(v))
    if isinstance(v, (dt.datetime, dt.date, dt.time)):
        return v.isoformat()
    return str(v)


def sheet_file(title: str) -> str:
    return re.sub(r"[^\w.+-]+", "_", title).strip("_.") or "sheet"


def convert(book: Path, out: Path, formulas: bool = False) -> list[Path]:
    wb = openpyxl.load_workbook(book, read_only=True, data_only=not formulas)
    target = out / book.stem
    target.mkdir(parents=True, exist_ok=True)
    written, manifest = [], {"file": book.name, "sheets": []}
    for ws in wb.worksheets:
        rows = [[cell_text(v) for v in r] for r in ws.iter_rows(values_only=True)]
        while rows and not any(rows[-1]):
            rows.pop()
        width = max((max((i + 1 for i, v in enumerate(r) if v), default=0) for r in rows), default=0)
        path = target / f"{sheet_file(ws.title)}.csv"
        with path.open("w", newline="", encoding="utf-8") as f:
            csv.writer(f, lineterminator="\n").writerows(r[:width] + [""] * (width - len(r[:width])) for r in rows)
        written.append(path)
        manifest["sheets"].append({"title": ws.title, "csv": path.name})
    wb.close()
    # what datapipe/veda/csv2xlsx.py needs to rebuild the workbook: its name and its sheets in their order
    (target / "_workbook.json").write_text(json.dumps(manifest, indent=1, ensure_ascii=False))
    return written


def main(argv: list[str]) -> int:
    if "--out" not in argv:
        print(__doc__)
        return 2
    out = Path(argv[argv.index("--out") + 1])
    formulas = "--formulas" in argv
    srcs = [Path(a) for i, a in enumerate(argv) if not a.startswith("--") and (i == 0 or argv[i - 1] != "--out")]
    books = []
    for s in srcs:
        books += sorted(p for p in s.rglob("*") if p.suffix.lower() in (".xlsx", ".xlsm", ".xls")) if s.is_dir() else [s]
    for b in books:
        files = convert(b, out, formulas)
        print(f"{b.name}: {len(files)} sheets -> {out / b.stem}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
