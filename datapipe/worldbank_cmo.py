"""World Bank Commodity Markets ("Pink Sheet") annual prices, real (constant 2010 US$), as a tidy parquet table
data/sources/worldbank/cmo_real.parquet (commodity, unit, year, value); the workbook cached under
data/raw/worldbank/cmo/ (docs/data/plan.md G1, decision D5: the price history). The download link changes with each
release: it is read from the Commodity Markets page.

    .venv/bin/python -m datapipe.worldbank_cmo
"""
import re
import sys
import urllib.request
from pathlib import Path

import openpyxl
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PAGE = "https://www.worldbank.org/en/research/commodity-markets"
RAW = ROOT / "data" / "raw" / "worldbank" / "cmo"
OUT = ROOT / "data" / "sources" / "worldbank" / "cmo_real.parquet"
AGENT = {"User-Agent": "Mozilla/5.0 (ISES-EU-TIMES data pipeline)"}


def link() -> str:
    html = urllib.request.urlopen(urllib.request.Request(PAGE, headers=AGENT), timeout=60).read().decode("utf-8", "ignore")
    m = re.search(r"https://thedocs\.worldbank\.org[^\"']*CMO-Historical-Data-Annual\.xlsx", html)
    if not m:
        raise RuntimeError(f"no CMO-Historical-Data-Annual.xlsx link on {PAGE}")
    return m.group(0)


def fetch() -> Path:
    RAW.mkdir(parents=True, exist_ok=True)
    path = RAW / "CMO-Historical-Data-Annual.xlsx"
    data = urllib.request.urlopen(urllib.request.Request(link(), headers=AGENT), timeout=120).read()
    path.write_bytes(data)
    return path


def parse(path: Path) -> pd.DataFrame:
    """the sheet "Annual Prices (Real)": commodities in row 7, units in row 8, years from row 9"""
    ws = openpyxl.load_workbook(path, read_only=True, data_only=True)["Annual Prices (Real)"]
    rows = list(ws.iter_rows(values_only=True))
    head = next(i for i, r in enumerate(rows) if r and r[1] and str(r[1]).startswith("Crude oil"))
    names, units = rows[head], rows[head + 1]
    out = []
    for r in rows[head + 2:]:
        if not r or r[0] is None or not re.fullmatch(r"\d{4}", str(r[0]).strip()):
            continue
        for j in range(1, len(r)):
            v = r[j]
            if names[j] and isinstance(v, (int, float)):
                out.append({"commodity": str(names[j]).strip(), "unit": str(units[j] or "").strip("() "),
                            "year": int(str(r[0]).strip()), "value": float(v)})
    return pd.DataFrame(out)


def main(argv=None):
    path = RAW / "CMO-Historical-Data-Annual.xlsx"
    if not path.exists():
        path = fetch()
    d = parse(path)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    d.to_parquet(OUT, index=False)
    print(f"{OUT}: {len(d)} values, {d['commodity'].nunique()} commodities, {d['year'].min()}-{d['year'].max()}")


if __name__ == "__main__":
    sys.exit(main())
