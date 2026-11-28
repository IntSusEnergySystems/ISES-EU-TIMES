"""Eurostat datasets through the dissemination API (JSON-stat 2.0, no key; /sylvain/llm/skill-eurostat.md), as tidy
parquet tables in data/sources/eurostat/<dataset>.parquet, one request per country (the API answers an empty
value map, not an error, for codes it does not know: checked here), the raw answers cached under data/raw/.

    .venv/bin/python -m datapipe.eurostat nrg_bal_c --unit TJ --years 2010-2024     # by country and year (large)
    .venv/bin/python -m datapipe.eurostat nrg_chdd_a --filter indic_nrg=HDD,CDD
"""
import argparse
import datetime as dt
import gzip
import hashlib
import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
API = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/"
# the 31 regions of JRC-EU-TIMES, in Eurostat's codes (Greece EL, the United Kingdom UK)
REGIONS = ["AT", "BE", "BG", "CH", "CY", "CZ", "DE", "DK", "EE", "EL", "ES", "FI", "FR", "HR", "HU", "IE", "IS", "IT",
           "LT", "LU", "LV", "MT", "NL", "NO", "PL", "PT", "RO", "SE", "SI", "SK", "UK"]


def decode(d: dict) -> pd.DataFrame:
    """JSON-stat 2.0 -> long table (one column per dimension, value); the value map is sparse, keyed by the
    row-major linear index"""
    order, size, val = d["id"], d["size"], d.get("value", {})
    if not val:
        return pd.DataFrame(columns=order + ["value"])
    codes = [sorted(d["dimension"][k]["category"]["index"].items(), key=lambda kv: kv[1]) for k in order]
    codes = [[c for c, _ in cs] for cs in codes]
    rows = []
    for key, v in (val.items() if isinstance(val, dict) else enumerate(val)):
        lin, pos = int(key), []
        for s in reversed(size):
            pos.append(lin % s)
            lin //= s
        rows.append([codes[i][p] for i, p in enumerate(reversed(pos))] + [v])
    return pd.DataFrame(rows, columns=order + ["value"])


def get(dataset: str, filters: dict, cache: Path, refresh: bool = False) -> dict:
    q = urllib.parse.urlencode([("format", "JSON"), ("lang", "EN")] +
                               [(k, x) for k, v in sorted(filters.items()) for x in (v if isinstance(v, list) else [v])])
    url = API + dataset + "?" + q
    f = cache / f"{hashlib.sha1(url.encode()).hexdigest()[:16]}.json.gz"
    if f.exists() and not refresh:
        return json.loads(gzip.decompress(f.read_bytes()))
    for attempt in range(4):
        try:
            with urllib.request.urlopen(url, timeout=300) as r:
                raw = r.read()
            break
        except Exception:
            if attempt == 3:
                raise
            time.sleep(5 * (attempt + 1))
    cache.mkdir(parents=True, exist_ok=True)
    f.write_bytes(gzip.compress(raw))
    return json.loads(raw)


def fetch(dataset: str, filters: dict | None = None, regions: list | None = None, refresh: bool = False,
          years: list | None = None) -> Path:
    """years: one request per (country, year), for the datasets the API finds too large per country (HTTP 413)"""
    filters = dict(filters or {})
    out_dir = ROOT / "data" / "sources" / "eurostat"
    cache = ROOT / "data" / "raw" / "eurostat" / dataset
    frames, updated, empty = [], set(), []
    for g in regions or REGIONS:
        got = 0
        for y in years or [None]:
            d = get(dataset, {**filters, "geo": g, **({"time": str(y)} if y else {})}, cache, refresh)
            df = decode(d)
            got += len(df)
            frames.append(df)
            updated.add(d.get("updated", ""))
        if not got:
            empty.append(g)
    df = pd.concat(frames, ignore_index=True)
    if "time" in df:
        df["time"] = df["time"].astype(str)
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"{dataset}.parquet"
    df.to_parquet(out, index=False)
    meta = {"dataset": dataset, "filters": filters, "regions": regions or REGIONS, "years": years, "no_data_for": empty,
            "eurostat_updated": sorted(updated), "retrieved": dt.datetime.now().isoformat(timespec="seconds"),
            "rows": len(df), "api": API}
    (out_dir / f"{dataset}.json").write_text(json.dumps(meta, indent=1))
    print(f"{dataset}: {len(df):,} values, {df['geo'].nunique() if len(df) else 0} countries"
          + (f", years {df['time'].min()}-{df['time'].max()}" if len(df) else "")
          + (f"; no data for {', '.join(empty)}" if empty else "") + f" -> {out}")
    return out


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("dataset")
    p.add_argument("--unit")
    p.add_argument("--filter", action="append", default=[], help="dim=code[,code...] (repeat)")
    p.add_argument("--regions", help="comma-separated (default: the model's 31)")
    p.add_argument("--refresh", action="store_true")
    p.add_argument("--years", help="first-last: one request per country and year (large datasets)")
    a = p.parse_args(argv)
    f = {k: v.split(",") for k, v in (x.split("=", 1) for x in a.filter)}
    if a.unit:
        f["unit"] = a.unit
    yrs = None
    if a.years:
        y0, y1 = (int(x) for x in a.years.split("-"))
        yrs = list(range(y0, y1 + 1))
    fetch(a.dataset, f, a.regions.split(",") if a.regions else None, a.refresh, yrs)


if __name__ == "__main__":
    sys.exit(main())
