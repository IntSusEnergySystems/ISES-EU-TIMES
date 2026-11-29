"""Anatomy of the base-year templates (phase 1 of docs/data/plan.md): for each Veda table (~FI_T, ~TFM_*, ~UC_T...)
of the VT_EUReg_* workbooks and BY_Trans, its sheet and range, how many of its value cells are formulas, constants or
empty, and which sheets and external workbooks the formulas read. The CSV copies in model/veda/ keep the values
only; this says where each table's values come from, i.e. what a 2019 builder has to recompute.

    .venv/bin/python scripts/template_anatomy.py [veda-model] [docs/data/phase1_templates.csv]
"""
import csv
import re
import sys
from collections import Counter
from pathlib import Path

import openpyxl

REF = re.compile(r"(?:\[(\d+)\])?(?:'([^']+)'|([A-Za-z_][\w.]*))!")


def tables(ws):
    """(tag, header row, first col, last row, last col) of each Veda table: the tag cell, its header below, the
    rows until an empty row"""
    cells = {(c.row, c.column): c.value for row in ws.iter_rows() for c in row if c.value is not None}
    for (r, c), v in sorted(cells.items()):
        if isinstance(v, str) and v.strip().startswith("~"):
            header = r + 1
            ncol = c
            while (header, ncol + 1) in cells:
                ncol += 1
            last = header
            while any((last + 1, k) in cells for k in range(c, ncol + 1)):
                last += 1
            yield v.strip(), header, c, last, ncol


def anatomy(path: Path):
    wb = openpyxl.load_workbook(path, data_only=False)
    links = {}
    for i, link in enumerate(getattr(wb, "_external_links", []), 1):
        target = getattr(getattr(link, "file_link", None), "Target", None)
        links[str(i)] = Path(target).name if target else f"external {i}"
    for ws in wb.worksheets:
        for tag, header, c0, last, c1 in tables(ws):
            kinds, sources = Counter(), Counter()
            for row in ws.iter_rows(min_row=header + 1, max_row=last, min_col=c0, max_col=c1):
                for cell in row:
                    v = cell.value
                    if v is None:
                        kinds["empty"] += 1
                    elif isinstance(v, str) and v.startswith("="):
                        kinds["formula"] += 1
                        for ext, quoted, plain in REF.findall(v):
                            sheet = quoted or plain
                            sources[f"[{links.get(ext, ext)}]{sheet}" if ext else sheet] += 1
                    else:
                        kinds["value"] += 1
            yield {
                "workbook": path.name, "sheet": ws.title, "tag": tag,
                "range": f"{openpyxl.utils.get_column_letter(c0)}{header}:{openpyxl.utils.get_column_letter(c1)}{last}",
                "rows": last - header, "formulas": kinds["formula"], "values": kinds["value"],
                "sources": "; ".join(f"{s} ({n})" for s, n in sources.most_common(6)),
            }


def main(root="veda-model", out="docs/data/phase1_templates.csv"):
    books = sorted(Path(root).glob("VT_EUReg_*.xls*")) + [Path(root) / "BY_Trans.xlsx"]
    rows = [r for b in books for r in anatomy(b)]
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    by_book = Counter()
    for r in rows:
        by_book[r["workbook"]] += r["formulas"]
    print(f"{len(rows)} tables -> {out}; formula cells by workbook: {dict(by_book)}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
