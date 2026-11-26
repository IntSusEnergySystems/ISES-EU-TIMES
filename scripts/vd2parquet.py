"""Convert the Veda result files of a TIMES-OS run (<run>.vd, .vde, .vds) to parquet for the dashboard.

    python scripts/vd2parquet.py <result folder of the case> <out folder>

Writes
  results.parquet      attribute, commodity, process, period, region, vintage, timeslice, uc, value
  vd_elements.parquet  dimension, region, element, text     (element descriptions, the .vde file)
  vd_sets.parquet      dimension, region, set, element      (set membership, the .vds file: ELE, CHP, DMD, ...)
"""
import sys
from pathlib import Path

import pandas as pd

COLS = ["attribute", "commodity", "process", "period", "region", "vintage", "timeslice", "uc", "value"]


def header_lines(path: Path) -> int:
    n = 0
    with path.open(errors="replace") as f:
        for line in f:
            if not line.startswith("*"):
                break
            n += 1
    return n


def read_csv(path: Path, names, dtypes=None):
    return pd.read_csv(path, skiprows=header_lines(path), header=None, names=names, quotechar='"',
                       dtype=dtypes or str, keep_default_na=False, encoding_errors="replace")


def main(result_folder: str, out: str):
    rf, of = Path(result_folder), Path(out)
    of.mkdir(parents=True, exist_ok=True)
    vd = sorted(rf.glob("*.vd"))
    if not vd:
        sys.exit(f"no .vd file in {rf}")
    vd = vd[0]
    df = read_csv(vd, COLS, {c: "category" for c in COLS[:-1]} | {"value": "float64"})
    df.to_parquet(of / "results.parquet", index=False)
    print(f"{vd.name}: {len(df):,} records, {df.attribute.nunique()} attributes")
    # annual flows: inputs and outputs of each process, summed over timeslices and vintages (Sankey, KPIs)
    import duckdb
    duckdb.sql(f"""COPY (SELECT region, CAST(period AS INTEGER) AS period, process, commodity,
                       CASE attribute WHEN 'VAR_FIn' THEN 'in' ELSE 'out' END AS io, sum(value) AS value
                     FROM read_parquet('{of / 'results.parquet'}')
                     WHERE attribute IN ('VAR_FIn', 'VAR_FOut') AND process <> '-' AND regexp_matches(period, '^[0-9]+$')
                     GROUP BY ALL HAVING abs(sum(value)) > 1e-9) TO '{of / 'flows.parquet'}' (FORMAT parquet)""")
    for ext, cols, name in ((".vde", ["dimension", "region", "element", "text"], "vd_elements"),
                            (".vds", ["dimension", "region", "set", "element"], "vd_sets")):
        f = vd.with_suffix(ext)
        if f.exists():
            t = read_csv(f, cols)
            t.astype("category").to_parquet(of / f"{name}.parquet", index=False)
            print(f"{f.name}: {len(t):,} rows")


if __name__ == "__main__":
    main(*sys.argv[1:3])
