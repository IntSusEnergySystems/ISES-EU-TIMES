"""Two models' inputs compared parameter by parameter (the effective value of each key: the last one, as TIMES reads
them), from their tables of scripts/dd2parquet.py: the gate of phase 0 (docs/data/plan.md) — the model regenerated
from the workbooks must be the published one.

    .venv/bin/python -m datapipe.veda.compare <data/reference case> <data/other case> [<out.csv>] [--regions AT,BE]

--regions: only the records of these regions, and those not indexed by a region (e.g. timeslices), for
an xl2times run restricted to a few regions (fast iterations on a small machine).
"""
import sys
from pathlib import Path

import duckdb

KEYS = ", ".join(f"upper(coalesce(CAST(d{i} AS VARCHAR), '')) AS d{i}" for i in range(1, 9))
ALL_REGIONS = {"AL", "AT", "BA", "BE", "BG", "CH", "CY", "CZ", "DE", "DK", "EE", "EL", "ES", "FI", "FR", "HR", "HU", "IE",
               "IS", "IT", "KS", "LT", "LU", "LV", "ME", "MK", "MT", "NL", "NO", "PL", "PT", "RO", "RS", "SE", "SI", "SK",
               "UK", "IMPEXP", "MINRNW"}


def effective(con, path: Path, kind: str, name: str, regions: list | None = None):
    col, val = ("param", "value") if kind == "params" else ("set", "NULL")
    where = ""
    if regions:
        keep = ", ".join(f"'{r}'" for r in regions)
        other = ", ".join(f"'{r}'" for r in ALL_REGIONS - set(regions))
        # a record belongs to another region if one of its first three indices is one (UC_FLO: uc, side, region...)
        where = " AND " + " AND ".join(f"upper(coalesce(d{i}, '')) NOT IN ({other})" for i in (1, 2, 3))
    con.sql(f"""CREATE OR REPLACE TABLE {name} AS SELECT {col} AS item, {KEYS}, last({val} ORDER BY seq) AS value
                FROM read_parquet('{path / f'inputs_{kind}.parquet'}')
                WHERE NOT (d2 = '0' AND {col} != 'COM_PROJ'){where}     -- interpolation options (year 0)
                GROUP BY ALL""")


def compare(ref: Path, other: Path, kind: str = "params", regions: list | None = None):
    con = duckdb.connect()
    effective(con, ref, kind, "a", regions)
    effective(con, other, kind, "b", regions)
    keys = "item, " + ", ".join(f"d{i}" for i in range(1, 9))
    eq = "abs(a.value - b.value) <= 1e-9 * greatest(1, abs(a.value))" if kind == "params" else "true"
    return con.sql(f"""
        SELECT coalesce(a.item, b.item) AS item,
               count(a.item) AS reference, count(b.item) AS other,
               count(*) FILTER (WHERE a.item IS NOT NULL AND b.item IS NOT NULL AND {eq}) AS same,
               count(*) FILTER (WHERE a.item IS NOT NULL AND b.item IS NOT NULL AND NOT ({eq})) AS different,
               count(*) FILTER (WHERE b.item IS NULL) AS only_reference,
               count(*) FILTER (WHERE a.item IS NULL) AS only_other
        FROM a FULL JOIN b USING ({keys}) GROUP BY 1 ORDER BY only_reference + only_other + different DESC""").df()


def main(ref: str, other: str, out: str = "", regions: list | None = None):
    for kind in ("params", "sets"):
        df = compare(Path(ref), Path(other), kind, regions)
        tot = df[["reference", "other", "same", "different", "only_reference", "only_other"]].sum()
        print(f"{kind}: {tot.reference:,} reference, {tot.other:,} other; same {tot.same:,} "
              f"({tot.same / max(tot.reference, 1):.1%} of the reference), different {tot.different:,}, "
              f"only in the reference {tot.only_reference:,}, only in the other {tot.only_other:,}")
        print(df.head(25).to_string(index=False))
        if out:
            df.to_csv(out.replace(".csv", f"_{kind}.csv"), index=False)


if __name__ == "__main__":
    a = sys.argv[1:]
    regs = a[a.index("--regions") + 1].upper().split(",") if "--regions" in a else None
    a = [x for i, x in enumerate(a) if x != "--regions" and (i == 0 or a[i - 1] != "--regions")]
    main(*a[:3], regions=regs)
