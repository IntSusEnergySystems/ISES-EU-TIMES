"""The reverse of scripts/xlsx2csv.py: workbooks rebuilt from their CSV folders (values only), so that the model kept
as CSV in git can be read by xl2times, which reads Excel. A cell that reads as a number is written as one (the CSV
holds numbers as Excel stored them: integers without a decimal point, floats in full precision), anything else as
text — including text starting with "=" (Veda's Val_Cond "=2006"), which openpyxl would otherwise write as a
formula; empty cells stay empty.

    .venv/bin/python -m datapipe.veda.csv2xlsx <csv root> <xlsx root>      (every folder with a _workbook.json)
"""
import csv
import json
import re
import sys
from pathlib import Path

import openpyxl
from openpyxl.cell import WriteOnlyCell

NUM = re.compile(r"^-?(\d+\.?\d*([eE][-+]?\d+)?|\.\d+([eE][-+]?\d+)?|inf)$")


def cell(v: str):
    if v == "":
        return None
    if NUM.match(v):
        try:
            f = float(v)
        except ValueError:
            return v
        if re.fullmatch(r"-?\d+", v) and not (len(v.lstrip("-")) > 1 and v.lstrip("-").startswith("0")):
            return int(v)
        return f
    return v


def text_cell(ws, v: str) -> WriteOnlyCell:
    c = WriteOnlyCell(ws, value=v)
    c.data_type = "s"
    return c


def build(folder: Path, out_dir: Path) -> Path:
    m = json.loads((folder / "_workbook.json").read_text())
    wb = openpyxl.Workbook(write_only=True)
    for sh in m["sheets"]:
        ws = wb.create_sheet(sh["title"])
        with (folder / sh["csv"]).open(newline="", encoding="utf-8") as f:
            for row in csv.reader(f):
                ws.append([text_cell(ws, v) if v.startswith("=") else cell(v) for v in row])
    out = out_dir / m["file"]
    out.parent.mkdir(parents=True, exist_ok=True)
    wb.save(out)
    return out


def main(src: str, dst: str) -> int:
    src_p, dst_p = Path(src), Path(dst)
    n = 0
    for man in sorted(src_p.rglob("_workbook.json")):
        rel = man.parent.parent.relative_to(src_p)
        build(man.parent, dst_p / rel)
        n += 1
    print(f"{n} workbooks rebuilt in {dst_p}")
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:3]))
