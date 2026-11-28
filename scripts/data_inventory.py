"""Inventory of a case's input data, file by file: the parameters each DD file sets (records, regions, years),
for the data-update plan (docs/data/). Reads data/<case>/inputs_params.parquet (scripts/dd2parquet.py).

    .venv/bin/python scripts/data_inventory.py <case> <out.csv>
"""
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]


def main(case: str, out: str):
    P = f"read_parquet('{ROOT / 'data' / case / 'inputs_params.parquet'}')"
    df = duckdb.sql(f"""
        SELECT file, param, count(*) AS records, count(DISTINCT d1) AS regions,
               min(CASE WHEN d2 SIMILAR TO '[0-9]{{4}}' AND d2::INT > 1900 THEN d2::INT END) AS first_year,
               max(CASE WHEN d2 SIMILAR TO '[0-9]{{4}}' AND d2::INT > 1900 THEN d2::INT END) AS last_year
        FROM {P} GROUP BY ALL ORDER BY file, records DESC""").df()
    df.to_csv(out, index=False)
    by_file = df.groupby("file").agg(records=("records", "sum"), params=("param", lambda s: " ".join(s[:8])))
    print(by_file.sort_values("records", ascending=False).to_string())


if __name__ == "__main__":
    main(*sys.argv[1:3])
