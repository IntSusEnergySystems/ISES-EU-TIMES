"""Veda tables in the CSV sheets of model/veda (one file per sheet, scripts/xlsx2csv.py): read one as a DataFrame,
and write a builder's tables into the updated model (model/v5/, an overlay of model/veda: only the sheets a builder
changes). A builder's table replaces the template's: the template's is switched off (its tag cell emptied, so that
xl2times no longer sees it) and the new one is written in a sheet of its own, "Builder", added to the workbook.

    t = read(Path("model/veda/VT_EUReg_SUP_V2p0/VEDA_Tables.csv"), "~FI_T: INPUT")      # the first such table
    write("VT_EUReg_SUP_V2p0", [("VEDA_Tables.csv", "~FI_T: INPUT", 0)], [("~FI_T: INPUT", new_table)])
"""
import csv
import json
import shutil
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "model" / "veda"
TARGET = ROOT / "model" / "v5"


def _rows(path: Path) -> list[list[str]]:
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.reader(f))


def locate(rows: list[list[str]], tag: str, nth: int = 0) -> tuple[int, int, int, int, int]:
    """(tag row, tag column, first column, last column, last data row) of the nth table whose tag cell is `tag`: its
    header is the row below the tag, extended left and right over adjacent non-empty cells (SUP's coke-oven table
    has TechName and Comm-IN-A left of its tag, as xl2times reads it), its rows run until a row empty across it"""
    found = [(r, c) for r, row in enumerate(rows) for c, v in enumerate(row) if v.strip() == tag]
    if len(found) <= nth:
        raise KeyError(f"{tag} #{nth} not found")
    r, c = found[nth]
    header = rows[r + 1]
    first_col = c
    while first_col > 0 and header[first_col - 1].strip():
        first_col -= 1
    last_col = c
    while last_col + 1 < len(header) and header[last_col + 1].strip():
        last_col += 1
    last = r + 1
    while last + 1 < len(rows) and any(v.strip() for v in rows[last + 1][first_col:last_col + 1]):
        last += 1
    return r, c, first_col, last_col, last


def read(path: Path, tag: str, nth: int = 0) -> pd.DataFrame:
    rows = _rows(path)
    r, _, c, c1, last = locate(rows, tag, nth)
    header = rows[r + 1][c:c1 + 1]
    body = [(row + [""] * (c1 + 1))[c:c1 + 1] for row in rows[r + 2:last + 1]]
    return pd.DataFrame(body, columns=header)


def _layout(tag: str, table: pd.DataFrame) -> list[list[str]]:
    """a table as sheet rows: the tag, the header, the values (numbers in full precision, blanks empty)"""
    def cell(v):
        if v is None or (isinstance(v, float) and pd.isna(v)):
            return ""
        return repr(float(v)) if isinstance(v, float) else str(v)
    return [[tag], [str(c) for c in table.columns]] + [[cell(v) for v in row] for row in table.itertuples(index=False)]


def write(workbook: str, switch_off: list[tuple[str, str, int]], tables: list[tuple[str, pd.DataFrame]],
          source: Path = SOURCE, target: Path = TARGET) -> Path:
    """switch off the template's tables (sheet csv, tag, nth) and add the builder's (tag, table) in a "Builder" sheet
    of the workbook, in target/<workbook>/ (only the changed sheets and _workbook.json)"""
    src, dst = source / workbook, target / workbook
    dst.mkdir(parents=True, exist_ok=True)
    for sheet in sorted({s for s, _, _ in switch_off}):
        rows = _rows(src / sheet)          # from the source each time: a builder's run rewrites its overlay
        # all located first: emptying a tag renumbers the tables that share it
        cells = [locate(rows, tag, nth)[:2] for s, tag, nth in switch_off if s == sheet]
        for r, c in cells:
            rows[r][c] = ""
        with open(dst / sheet, "w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerows(rows)
    out = []
    for tag, table in tables:
        out += _layout(tag, table) + [[]]
    with open(dst / "Builder.csv", "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(out)
    meta = json.loads((src / "_workbook.json").read_text())
    if not any(s["csv"] == "Builder.csv" for s in meta["sheets"]):
        meta["sheets"].append({"title": "Builder", "csv": "Builder.csv"})
    (dst / "_workbook.json").write_text(json.dumps(meta, indent=1))
    return dst


def assemble(target: Path, source: Path = SOURCE, overlay: Path = TARGET) -> Path:
    """the full CSV tree of the updated model: model/veda with the overlay's sheets in place (for csv2xlsx)"""
    if target.exists():
        shutil.rmtree(target)
    shutil.copytree(source, target)
    for f in overlay.rglob("*"):
        if f.is_file():
            dst = target / f.relative_to(overlay)
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, dst)
    return target
