"""Data access for the dashboard: DuckDB queries over the parquet files written by the scripts/ converters.

data/<case>/inputs_params.parquet  inputs_sets.parquet   (DD files)
data/<case>/results.parquet        vd_elements.parquet   vd_sets.parquet   (Veda result files)
data/<case>/flows.parquet          annual flows, summed over timeslices and vintages (prepare_results.py)
data/<case>/names.parquet          one row per process / commodity code, with description and groups
data/glossary.json                 meanings of TIMES names (build_glossary.py)
"""
import json
import threading
from functools import lru_cache
from pathlib import Path

import duckdb
import pandas as pd

DATA = Path(__file__).resolve().parents[1] / "data"
_lock = threading.Lock()
_con = duckdb.connect()
_con.execute("SET threads=4")
_con.execute(f"SET temp_directory='{DATA.parent / 'tmp' / 'duckdb'}'")


def q(sql: str, params=None) -> pd.DataFrame:
    with _lock:
        return _con.execute(sql, params or []).df()


def pq(case: str, name: str) -> str:
    return f"read_parquet('{DATA / case / name}.parquet')"


def has(case: str, name: str) -> bool:
    return (DATA / case / f"{name}.parquet").exists()


@lru_cache
def cases() -> list[str]:
    return sorted(p.name for p in DATA.iterdir() if (p / "inputs_params.parquet").exists())


@lru_cache
def result_cases() -> list[str]:
    return [c for c in cases() if has(c, "results")]


@lru_cache
def glossary() -> dict:
    return json.loads((DATA / "glossary.json").read_text())


@lru_cache
def names(case: str) -> pd.DataFrame:
    """code, kind (process/commodity/uc), desc, type, sector, carrier... (index: kind, code)."""
    if has(case, "names"):
        return pd.read_parquet(DATA / case / "names.parquet").set_index(["kind", "code"])
    return pd.DataFrame(columns=["kind", "code", "desc"]).set_index(["kind", "code"])


@lru_cache
def desc_map(case: str, kind: str) -> dict:
    n = names(case)
    if kind not in n.index.get_level_values(0):
        return {}
    return n.loc[kind]["desc"].to_dict()


def describe(case: str, code, kind=None) -> str:
    """Text for one code, looking in processes, commodities, user constraints, then the glossary."""
    code = str(code)
    for k in ([kind] if kind else ["process", "commodity", "uc"]):
        d = desc_map(case, k).get(code)
        if d:
            return d
    g = glossary()
    if code in g["names"]:
        return g["names"][code].get("long") or g["names"][code].get("desc", "")
    if code in g["vd_attributes"]:
        return g["vd_attributes"][code]["desc"]
    return ""


def param_info(name: str) -> dict:
    g = glossary()["names"].get(name, {})
    dims = glossary()["dims"]
    return {"name": name, "desc": g.get("desc", ""), "long": g.get("long", ""), "domain": g.get("domain", []),
            "dim_desc": [dims.get(d, d) for d in g.get("domain", [])]}


@lru_cache
def param_list(case: str) -> pd.DataFrame:
    return q(f"SELECT param, count(*) AS n, max(ndim) AS ndim FROM {pq(case, 'inputs_params')} GROUP BY 1 ORDER BY 1")


@lru_cache
def set_list(case: str) -> pd.DataFrame:
    return q(f"SELECT \"set\", count(*) AS n, max(ndim) AS ndim FROM {pq(case, 'inputs_sets')} GROUP BY 1 ORDER BY 1")


@lru_cache
def regions(case: str) -> list[str]:
    return q(f"SELECT DISTINCT d1 FROM {pq(case, 'inputs_sets')} WHERE \"set\"='REG' ORDER BY 1").d1.tolist()


def param_records(case: str, param: str, effective: bool = True, where: str = "", limit: int = 200000) -> pd.DataFrame:
    """Records of one input parameter. effective=True keeps, for each index, the value of the last DD file that
    sets it (as TIMES reads them); otherwise every record with its file."""
    n = int(param_list(case).set_index("param").loc[param, "ndim"])
    d = [f"d{i}" for i in range(1, n + 1)]
    base = f"SELECT {', '.join(d) + ',' if d else ''} value, file, seq FROM {pq(case, 'inputs_params')} WHERE param = ?"
    if where:
        base += f" AND ({where})"
    if effective and d:
        sql = f"SELECT * EXCLUDE (rn) FROM (SELECT *, row_number() OVER (PARTITION BY {', '.join(d)} ORDER BY seq DESC) rn FROM ({base})) WHERE rn = 1"
    else:
        sql = base
    df = q(sql + f" ORDER BY seq LIMIT {limit}", [param])
    return df


@lru_cache
def periods(case: str) -> list[int]:
    df = q(f"SELECT DISTINCT period FROM {pq(case, 'flows')} ORDER BY 1")
    return [int(p) for p in df.period if str(p).isdigit()]


@lru_cache
def attributes(case: str) -> pd.DataFrame:
    return q(f"SELECT attribute, count(*) AS n FROM {pq(case, 'results')} GROUP BY 1 ORDER BY 1")
