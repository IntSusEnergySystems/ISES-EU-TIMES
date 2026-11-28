"""scripts/xlsx2csv.py: one CSV per sheet, values as Excel stores them, trailing empty cells dropped, formulas on demand."""
import csv
import datetime as dt
import importlib.util
from pathlib import Path

import openpyxl

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("xlsx2csv", ROOT / "scripts" / "xlsx2csv.py")
x2c = importlib.util.module_from_spec(spec)
spec.loader.exec_module(x2c)


def make_book(path: Path):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Data 2030+50 (€)"
    ws.append(["region", "value", "when"])
    ws.append(["AT", 1.25, dt.date(2030, 1, 1)])
    ws.append(["BE", 3, None])
    ws["B4"] = "=B2+B3"
    ws.cell(row=10, column=10, value=None)
    wb.create_sheet("Notes").append(["only text"])
    wb.save(path)


def read(p: Path):
    with p.open(newline="", encoding="utf-8") as f:
        return list(csv.reader(f))


def test_sheets_values_and_formulas(tmp_path):
    book = tmp_path / "Book.xlsx"
    make_book(book)
    files = x2c.convert(book, tmp_path / "out")
    assert sorted(f.name for f in files) == ["Data_2030+50.csv", "Notes.csv"]
    rows = read(tmp_path / "out" / "Book" / "Data_2030+50.csv")
    assert rows[0] == ["region", "value", "when"]
    assert rows[1] == ["AT", "1.25", "2030-01-01T00:00:00"]
    assert rows[2] == ["BE", "3", ""]
    # openpyxl stores no result for a formula it writes itself: in values mode B4 is empty, so its row is a trailing
    # empty row and is dropped, as is the empty cell J10; all rows have the width of the widest one
    assert len(rows) == 3 and all(len(r) == 3 for r in rows)
    # with --formulas, the formula is written instead
    x2c.convert(book, tmp_path / "f", formulas=True)
    assert read(tmp_path / "f" / "Book" / "Data_2030+50.csv")[3][1] == "=B2+B3"


def test_the_reference_workbooks_are_converted():
    out = ROOT / "reference" / "veda" / "SysSettings" / "Interpolation_etc.csv"
    assert out.exists()
    assert any("IMPNRGZ" in ",".join(r) and "2222" in r for r in read(out))
