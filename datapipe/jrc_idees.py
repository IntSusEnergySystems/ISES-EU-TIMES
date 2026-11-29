"""JRC-IDEES 2023 (2000-2023, EU-27; linked by datapipe.pypsa_wal into data/raw/pypsa-wal/jrc_idees/2023-v1/<country>/)
as long tables, one per sector workbook: data/sources/jrc_idees/<sector>.parquet (country, sheet, row, label, code,
year, value) with its provenance, for the builders of phase 1 (docs/data/phase1.md: the residential, tertiary,
agriculture, transport and industry templates were built on JRC-IDEES 2015). Each sheet's year header is its first
row; the values are the workbooks' stored ones (their formulas' results); `code` is JRC-IDEES's own key in the last
column (e.g. FEC.ktoe.ktoe.AT.AGR.AGR.LIGHT.GENERIC.ELEC), empty on subtotal rows.

    .venv/bin/python -m datapipe.jrc_idees Tertiary            # Residential, Tertiary, Transport, Industry, ...
"""
import argparse
import datetime as dt
import json
import sys
from pathlib import Path

import openpyxl
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "pypsa-wal" / "jrc_idees" / "2023-v1"


def read_sheet(ws, country: str) -> list[tuple]:
    rows = ws.iter_rows(values_only=True)
    header = next(rows, None)
    if not header:
        return []
    years = {j: int(v) for j, v in enumerate(header) if isinstance(v, (int, float)) and 1990 <= v <= 2100}
    code_col = next((j for j, v in enumerate(header) if v == "Code"), None)
    out = []
    for i, r in enumerate(rows, start=1):
        if not r or r[0] is None:
            continue
        code = r[code_col] if code_col is not None and code_col < len(r) else None
        for j, y in years.items():
            v = r[j] if j < len(r) else None
            if isinstance(v, (int, float)):
                out.append((country, ws.title, i, str(r[0]).strip(), code or "", y, float(v)))
    return out


def read(sector: str, countries: list | None = None, sheets: list | None = None, raw: Path = RAW) -> pd.DataFrame:
    rows = []
    for d in sorted(p for p in raw.iterdir() if p.is_dir()):
        if countries and d.name not in countries:
            continue
        f = d / f"JRC-IDEES-2023_{sector}_{d.name}.xlsx"
        if not f.exists():
            continue
        wb = openpyxl.load_workbook(f, read_only=True, data_only=True)
        for ws in wb.worksheets:
            if ws.title in ("cover", "index") or (sheets and ws.title not in sheets):
                continue
            rows += read_sheet(ws, d.name)
        wb.close()
    return pd.DataFrame(rows, columns=["country", "sheet", "row", "label", "code", "year", "value"])


def build(sector: str) -> Path:
    df = read(sector)
    out_dir = ROOT / "data" / "sources" / "jrc_idees"
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"{sector.lower()}.parquet"
    df.to_parquet(out, index=False)
    meta = {"source": "JRC-IDEES 2023 (v1)", "sector": sector, "raw": str(RAW.relative_to(ROOT)),
            "countries": sorted(df["country"].unique()), "sheets": sorted(df["sheet"].unique()),
            "years": [int(df["year"].min()), int(df["year"].max())] if len(df) else [], "rows": len(df),
            "retrieved": dt.datetime.now().isoformat(timespec="seconds")}
    (out_dir / f"{sector.lower()}.json").write_text(json.dumps(meta, indent=1))
    print(f"{sector}: {len(df):,} values, {df['country'].nunique()} countries, {df['sheet'].nunique()} sheets -> {out}")
    return out


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("sector")
    a = p.parse_args(argv)
    build(a.sector)


if __name__ == "__main__":
    sys.exit(main())
