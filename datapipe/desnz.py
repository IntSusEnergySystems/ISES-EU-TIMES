"""DESNZ's Digest of UK Energy Statistics (DUKES): the aggregate energy balance of the United Kingdom (DUKES 1.1, one
sheet per year, ktoe at gross calorific values), which Eurostat stops in 2019 (docs/data/plan.md A1, B1). The
spreadsheet is found on its chapter page by its file name (the asset address changes with each edition), kept under
data/raw/desnz/, and written as a tidy table data/sources/desnz/dukes_1_1.parquet (year, flow, fuel, ktoe, TJ) with
its provenance.

    .venv/bin/python -m datapipe.desnz DUKES_1.1 [--page <chapter page URL>]
"""
import argparse
import datetime as dt
import hashlib
import json
import re
import sys
import urllib.request
from pathlib import Path

import openpyxl
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PAGE = "https://www.gov.uk/government/statistics/energy-chapter-1-digest-of-united-kingdom-energy-statistics-dukes"
TJ_PER_KTOE = 41.868


def link(html: str, name: str) -> str:
    """The address of <name>.xlsx on the chapter page"""
    found = re.findall(r'href="([^"]*/' + re.escape(name) + r'\.xlsx)"', html)
    if not found:
        sys.exit(f"{name}.xlsx not found on the page")
    return found[0]


def clean(label) -> str:
    """'Natural gas [note 2]' -> 'Natural gas'"""
    return re.sub(r"\s*\[note[^\]]*\]", "", str(label)).strip()


def parse_balance(path: Path) -> pd.DataFrame:
    """DUKES 1.1: the sheets named by a year, a table whose header row starts with the fuels (Coal...)"""
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    rows = []
    for ws in wb.worksheets:
        if not re.fullmatch(r"\d{4}", ws.title.strip()):
            continue
        fuels = None
        for r in ws.iter_rows(values_only=True):
            if fuels is None:
                if len(r) > 1 and isinstance(r[1], str) and r[1].strip().lower().startswith("coal"):
                    fuels = [clean(c) if c is not None else None for c in r]
                continue
            if r[0] is None or not any(isinstance(v, (int, float)) for v in r[1:]):
                continue
            for fuel, v in zip(fuels[1:], r[1:]):
                if fuel and isinstance(v, (int, float)):
                    rows.append((int(ws.title.strip()), clean(r[0]), fuel, float(v)))
    df = pd.DataFrame(rows, columns=["year", "flow", "fuel", "ktoe"])
    df["TJ"] = df["ktoe"] * TJ_PER_KTOE
    return df


def fetch(name: str = "DUKES_1.1", page: str = PAGE) -> Path:
    with urllib.request.urlopen(page, timeout=120) as r:
        url = link(r.read().decode("utf-8", "replace"), name)
    with urllib.request.urlopen(url, timeout=300) as r:
        raw = r.read()
    digest = hashlib.sha256(raw).hexdigest()
    raw_file = ROOT / "data" / "raw" / "desnz" / f"{name}_{digest[:12]}.xlsx"
    raw_file.parent.mkdir(parents=True, exist_ok=True)
    raw_file.write_bytes(raw)
    df = parse_balance(raw_file)
    out_dir = ROOT / "data" / "sources" / "desnz"
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = name.lower().replace(".", "_")
    out = out_dir / f"{stem}.parquet"
    df.to_parquet(out, index=False)
    meta = {"table": name, "page": page, "url": url, "sha256": digest, "raw": str(raw_file.relative_to(ROOT)),
            "years": [int(df["year"].min()), int(df["year"].max())] if len(df) else [],
            "retrieved": dt.datetime.now().isoformat(timespec="seconds"), "rows": len(df), "unit": "ktoe (GCV); TJ"}
    (out_dir / f"{stem}.json").write_text(json.dumps(meta, indent=1))
    print(f"{name}: {len(df):,} values, years {meta['years']} -> {out}")
    return out


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("table", nargs="?", default="DUKES_1.1")
    p.add_argument("--page", default=PAGE)
    a = p.parse_args(argv)
    fetch(a.table, a.page)


if __name__ == "__main__":
    sys.exit(main())
