"""The formula-heavy templates (VT_EUReg_RSD, VT_EUReg_COM: ~28,000 formula cells reading JRC-IDEES 2015, stocks and
degree days) recomputed with their own formulas: the workbook in `veda-model/` copied with its input cells overwritten
by new data, the copy recalculated by LibreOffice (headless, every formula on load), and the Veda tables' cells written
into the updated model's sheets (model/v5/, the same positions as model/veda's CSV). The engine is checked first:
without overrides, every formula cell of the Veda tables must give the workbook's stored value (`check`; the copy
has no stored results, so this is a full recalculation). Cells LibreOffice cannot evaluate (the custom VBA name
functions of the .xlsm templates) keep their stored value, listed.

pycel (a Python Excel engine) was used first and dropped: it does not follow OFFSET's target as a dependency (on a
copy without stored results, the RSD template's dwelling stocks came out empty, and OFFSET(...)*x as #VALUE!), and
its check passed only because it read Excel's stored results.

    .venv/bin/python -m datapipe.build.evaluate check VT_EUReg_RSD_V2p0.xlsx
"""
import argparse
import csv
import math
import os
import subprocess
import sys
from pathlib import Path

import openpyxl

ROOT = Path(__file__).resolve().parents[2]
BOOKS = ROOT / "veda-model"
WORK = ROOT / "tmp" / "evaluate"
PROFILE = ROOT / "tmp" / "lo_profile"            # LibreOffice's user profile: on the large disk, recalculate on load
RECALC = """<?xml version="1.0" encoding="UTF-8"?>
<oor:items xmlns:oor="http://openoffice.org/2001/registry" xmlns:xs="http://www.w3.org/2001/XMLSchema"
 xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
<item oor:path="/org.openoffice.Office.Calc/Formula/Load"><prop oor:name="OOXMLRecalcMode" oor:op="fuse"><value>0</value></prop></item>
<item oor:path="/org.openoffice.Office.Calc/Formula/Load"><prop oor:name="ODFRecalcMode" oor:op="fuse"><value>0</value></prop></item>
</oor:items>
"""


def table_cells(path: Path, also: set | None = None) -> dict[str, list[str]]:
    """sheet -> the formula cells inside its Veda tables (rows below a tag down to the first empty row, the tag's
    header extended over adjacent cells, as datapipe.build.vedatable.locate), and the cells of `also` {(sheet, cell)}
    inside them whatever they hold (overridden constants or empty cells: without them an override of a table's
    constant, IIS's hard-coded blast-furnace coefficients, never reached the CSV; docs/data/phase1.md section 101)"""
    also = also or set()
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
                    name = f"{openpyxl.utils.get_column_letter(cc)}{rr}"
                    if (isinstance(v2, str) and v2.startswith("=")) or (ws.title, name) in also:
                        found.append(name)
        if found:
            out[ws.title] = found
    return out


NON_EU = {"CH", "IS", "NO", "UK", "AL", "BA", "ME", "MK", "RS", "KS", "TR", "UA"}


def table_headers(path: Path) -> dict[tuple[str, str], str]:
    """(sheet, cell) -> the header of its column in its Veda table (the row below the tag; stored values, as some
    headers are formulas), for the formula cells of table_cells"""
    stored = openpyxl.load_workbook(path, data_only=True)
    formulas = openpyxl.load_workbook(path, data_only=False)
    out = {}
    for sheet, cells in table_cells(path).items():
        ws, wv = formulas[sheet], stored[sheet]
        tags = sorted((c.row, c.column) for row in ws.iter_rows() for c in row
                      if isinstance(c.value, str) and c.value.strip().startswith("~"))
        for cell in cells:
            col, row = openpyxl.utils.cell.coordinate_from_string(cell)
            j = openpyxl.utils.column_index_from_string(col)
            tag_row = max((r for r, _ in tags if r < row), default=None)
            if tag_row is not None:
                out[(sheet, cell)] = str(wv.cell(tag_row + 1, j).value or "").strip()
    return out


def eu_only(path: Path, values: dict) -> dict:
    """the recomputed values of the EU countries' columns only: a template fed with JRC-IDEES (EU-27) also derives the
    other countries from EU averages, which the new data move (Iceland's tertiary cooking came out with a negative
    PRC_CAPACT, the full v5 model infeasible); those keep their published values until their own sources are in"""
    heads = table_headers(path)
    return {k: v for k, v in values.items() if heads.get(k, "") not in NON_EU}


def recalculate(src: Path) -> Path:
    """`src` recalculated by LibreOffice (headless): every formula evaluated on load, saved as .xlsx in WORK/out"""
    xcu = PROFILE / "user" / "registrymodifications.xcu"
    if not xcu.exists():
        xcu.parent.mkdir(parents=True, exist_ok=True)
        xcu.write_text(RECALC)
    out = WORK / "out"
    out.mkdir(parents=True, exist_ok=True)
    target = out / (src.stem + ".xlsx")
    target.unlink(missing_ok=True)
    subprocess.run(["soffice", "--headless", "--norestore", f"-env:UserInstallation=file://{PROFILE}", "--calc",
                    "--convert-to", "xlsx:Calc MS Excel 2007 XML", "--outdir", str(out), str(src)],
                   check=True, capture_output=True, timeout=3600, env={**os.environ, "TMPDIR": str(ROOT / "tmp")})
    if not target.exists():
        raise RuntimeError(f"LibreOffice wrote no {target}")
    return target


def recompute(path: Path, overrides: dict | None = None, cells: dict | None = None) -> tuple[dict, list]:
    """{(sheet, cell): value} of the Veda tables' formula cells (or of `cells` {sheet: [cell]}), after `overrides`
    {(sheet, cell): value}; and the cells LibreOffice could not evaluate (their stored values kept)"""
    targets = table_cells(path, set(overrides or {})) if cells is None else cells
    # the new inputs written into a copy (openpyxl: formulas kept, no stored results; an override may also replace a
    # formula by a constant); a circular reference (the RSD template's dwelling stocks) is resolved by the caller,
    # which fixes one link as constants and iterates (rsd.py)
    wb = openpyxl.load_workbook(path, data_only=False, keep_vba=path.suffix == ".xlsm")
    for (sheet, cell), v in (overrides or {}).items():
        wb[sheet][cell].value = float(v) if isinstance(v, (int, float)) else v
    WORK.mkdir(parents=True, exist_ok=True)
    source = WORK / path.name
    wb.save(source)
    new = openpyxl.load_workbook(recalculate(source), data_only=True)
    stored = openpyxl.load_workbook(path, data_only=True)
    values, failed = {}, []
    for sheet, cells in targets.items():
        for cell in cells:
            v = new[sheet][cell].value
            if isinstance(v, str) and (v.startswith("#") or v.startswith("Err:")):
                v = stored[sheet][cell].value
                failed.append((sheet, cell))
            values[(sheet, cell)] = v
    return values, failed


def patch_values(src: Path, dst: Path, overrides: dict) -> int:
    """a copy of the workbook with the values of `overrides` {(sheet, cell): number} written into its sheets' XML
    (the cells must hold numbers already: inputs, not formulas), the rest of the file untouched"""
    import re
    import zipfile
    with zipfile.ZipFile(src) as z:
        names = z.namelist()
        files = {n: z.read(n) for n in names}
    wbxml = files["xl/workbook.xml"].decode()
    rels = files["xl/_rels/workbook.xml.rels"].decode()
    rid = {m.group(1): m.group(2) for m in re.finditer(r'<sheet [^>]*name="([^"]+)"[^>]*r:id="(rId\d+)"', wbxml)}
    target = {}
    for m in re.finditer(r"<Relationship [^>]*>", rels):
        tag = m.group(0)
        i, t = re.search(r'Id="([^"]+)"', tag), re.search(r'Target="([^"]+)"', tag)
        if i and t:
            target[i.group(1)] = "xl/" + t.group(1).lstrip("/").removeprefix("xl/")
    by_sheet = {}
    for (sheet, cell), v in overrides.items():
        by_sheet.setdefault(target[rid[sheet]], {})[cell] = v
    done = 0
    for name, cells in by_sheet.items():
        xml = files[name].decode()
        for cell, v in cells.items():
            pat = re.compile(r'(<c r="' + cell + r'"(?: [^>]*)?>)(.*?)(</c>)', re.S)
            m = pat.search(xml)
            if not m or "<f" in m.group(2) or 't="s"' in m.group(1):
                raise ValueError(f"{name} {cell}: not a numeric input cell")
            head = re.sub(r' t="\w+"', "", m.group(1))
            xml = xml[:m.start()] + head + f"<v>{float(v)!r}</v>" + m.group(3) + xml[m.end():]
            done += 1
        files[name] = xml.encode()
    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as z:
        for n in names:
            z.writestr(n, files[n])
    return done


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
