"""The formula-heavy templates (VT_EUReg_RSD, VT_EUReg_COM: ~28,000 formula cells reading JRC-IDEES 2015, stocks and
degree days) recomputed with their own formulas: the workbook in `veda-model/` evaluated by pycel (a Python Excel
engine), after its input cells are overwritten with new data, and the Veda tables' cells written into the updated
model's sheets (model/v5/, the same positions as model/veda's CSV). The engine is checked first: without overrides,
every formula cell of the Veda tables must give the workbook's stored value (`check`). Cells whose formulas use what
pycel cannot evaluate (the custom VBA name functions of the .xlsm templates) keep their stored value, listed.

    .venv/bin/python -m datapipe.build.evaluate check VT_EUReg_RSD_V2p0.xlsx
"""
import argparse
import csv
import math
import sys
from pathlib import Path

import openpyxl
from pycel import ExcelCompiler

ROOT = Path(__file__).resolve().parents[2]
BOOKS = ROOT / "veda-model"


def table_cells(path: Path) -> dict[str, list[str]]:
    """sheet -> the formula cells inside its Veda tables (rows below a tag down to the first empty row, the tag's
    header extended over adjacent cells, as datapipe.build.vedatable.locate)"""
    wb = openpyxl.load_workbook(path, data_only=False)
    out = {}
    for ws in wb.worksheets:
        cells = {(c.row, c.column): c.value for row in ws.iter_rows() for c in row if c.value is not None}
        found = []
        for (r, c), v in sorted(cells.items()):
            if not (isinstance(v, str) and v.strip().startswith("~")):
                continue
            first, last = c, c
            while (r + 1, first - 1) in cells:
                first -= 1
            while (r + 1, last + 1) in cells:
                last += 1
            end = r + 1
            while any((end + 1, k) in cells for k in range(first, last + 1)):
                end += 1
            for rr in range(r + 1, end + 1):
                for cc in range(first, last + 1):
                    v2 = cells.get((rr, cc))
                    if isinstance(v2, str) and v2.startswith("="):
                        found.append(f"{openpyxl.utils.get_column_letter(cc)}{rr}")
        if found:
            out[ws.title] = found
    return out


def recompute(path: Path, overrides: dict | None = None) -> tuple[dict, list]:
    """{(sheet, cell): value} of the Veda tables' formula cells, after `overrides` {(sheet, cell): value}; and the
    cells pycel could not evaluate (their stored values kept)"""
    targets = table_cells(path)
    source = path
    if overrides:
        # the new inputs written into a copy of the workbook (formulas kept) and that copy evaluated from scratch:
        # pycel's set_value propagates only to formulas already loaded and its recalculation trips on OFFSET and
        # on SUMIFS over IFERROR's "" (the RSD template)
        wb = openpyxl.load_workbook(path, data_only=False, keep_vba=path.suffix == ".xlsm")
        for (sheet, cell), v in overrides.items():
            wb[sheet][cell].value = float(v) if isinstance(v, (int, float)) else v
        source = ROOT / "tmp" / f"evaluate_{path.name}"
        source.parent.mkdir(parents=True, exist_ok=True)
        wb.save(source)
    xl = ExcelCompiler(filename=str(source))
    stored = openpyxl.load_workbook(path, data_only=True, read_only=False)
    values, failed = {}, []
    for sheet, cells in targets.items():
        for cell in cells:
            try:
                v = xl.evaluate(f"{sheet}!{cell}")
                if isinstance(v, str) and v.startswith("#"):
                    raise ValueError(v)
            except Exception:
                v = stored[sheet][cell].value
                failed.append((sheet, cell))
            values[(sheet, cell)] = v
    return values, failed


def _same(a, b) -> bool:
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-12)
    norm = lambda x: "" if x is None else str(x)
    return norm(a) == norm(b)


def check(book: str) -> int:
    path = BOOKS / book
    values, failed = recompute(path)
    stored = openpyxl.load_workbook(path, data_only=True, read_only=False)
    diff = [(s, c, v, stored[s][c].value) for (s, c), v in values.items()
            if (s, c) not in set(failed) and not _same(v, stored[s][c].value)]
    print(f"{book}: {len(values):,} formula cells in Veda tables; {len(failed)} not evaluated (stored kept); "
          f"{len(diff)} different from the stored values")
    for d in diff[:10]:
        print("  ", d)
    return len(diff)


def write_sheets(book: str, values: dict, source: Path = ROOT / "model" / "veda", target: Path = ROOT / "model" / "v5"):
    """the recomputed cells into the overlay's copies of the template's sheet CSVs (same positions)"""
    import json
    folder = Path(book).stem
    meta = json.loads((source / folder / "_workbook.json").read_text())
    csv_of = {s["title"]: s["csv"] for s in meta["sheets"]}
    (target / folder).mkdir(parents=True, exist_ok=True)
    for sheet in sorted({s for s, _ in values}):
        name = csv_of[sheet]
        rows = list(csv.reader(open(source / folder / name, newline="", encoding="utf-8")))
        for (s, cell), v in values.items():
            if s != sheet:
                continue
            col, row = openpyxl.utils.cell.coordinate_from_string(cell)
            r, c = row - 1, openpyxl.utils.column_index_from_string(col) - 1
            while len(rows) <= r:
                rows.append([])
            rows[r] += [""] * (c + 1 - len(rows[r]))
            rows[r][c] = "" if v is None else (repr(float(v)) if isinstance(v, float) else str(v))
        with open(target / folder / name, "w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerows(rows)
    if not (target / folder / "_workbook.json").exists():
        (target / folder / "_workbook.json").write_text(json.dumps(meta, indent=1))


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("action", choices=["check"])
    p.add_argument("book")
    a = p.parse_args(argv)
    return 1 if check(a.book) else 0


if __name__ == "__main__":
    sys.exit(main())
