"""World Bank indicators through its API (v2, JSON, no key), as tidy parquet tables in
data/sources/worldbank/<indicator>.parquet, by the model's region codes (Greece EL, the United Kingdom UK, Kosovo
KS), the raw answers cached under data/raw/worldbank/ (docs/data/plan.md C1: GDP of the non-EU regions).

    .venv/bin/python -m datapipe.worldbank NY.GDP.MKTP.KD                 # GDP, constant 2015 US$, 1990-2024
    .venv/bin/python -m datapipe.worldbank SP.POP.TOTL --years 2000-2024
"""
import argparse
import datetime as dt
import gzip
import json
import sys
import time
import urllib.request
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
API = "https://api.worldbank.org/v2/country/{countries}/indicator/{indicator}?format=json&per_page=20000&date={years}"
# the model's regions (the 31 active ones and the six Balkan ones) in ISO3 codes
REGIONS = {"AUT": "AT", "BEL": "BE", "BGR": "BG", "CHE": "CH", "CYP": "CY", "CZE": "CZ", "DEU": "DE", "DNK": "DK",
           "EST": "EE", "GRC": "EL", "ESP": "ES", "FIN": "FI", "FRA": "FR", "HRV": "HR", "HUN": "HU", "IRL": "IE",
           "ISL": "IS", "ITA": "IT", "LTU": "LT", "LUX": "LU", "LVA": "LV", "MLT": "MT", "NLD": "NL", "NOR": "NO",
           "POL": "PL", "PRT": "PT", "ROU": "RO", "SWE": "SE", "SVN": "SI", "SVK": "SK", "GBR": "UK", "ALB": "AL",
           "BIH": "BA", "MNE": "ME", "MKD": "MK", "SRB": "RS", "XKX": "KS"}


def parse(answer: list) -> pd.DataFrame:
    """The API's answer ([page info, records]) -> region, year, value (the model's region codes; no value: dropped)"""
    records = answer[1] if len(answer) > 1 and answer[1] else []
    rows = [(REGIONS.get(r["countryiso3code"], r["countryiso3code"]), int(r["date"]), r["value"])
            for r in records if r.get("value") is not None]
    return pd.DataFrame(rows, columns=["region", "year", "value"]).sort_values(["region", "year"], ignore_index=True)


def get(url: str, cache: Path, refresh: bool = False) -> list:
    f = cache / (url.split("/indicator/")[1].split("?")[0] + "_" + url.split("date=")[1].replace(":", "-") + ".json.gz")
    if f.exists() and not refresh:
        return json.loads(gzip.decompress(f.read_bytes()))
    for attempt in range(4):
        try:
            with urllib.request.urlopen(url, timeout=120) as r:
                raw = r.read()
            break
        except Exception:
            if attempt == 3:
                raise
            time.sleep(5 * (attempt + 1))
    cache.mkdir(parents=True, exist_ok=True)
    f.write_bytes(gzip.compress(raw))
    return json.loads(raw)


def fetch(indicator: str, years: str = "1990:2024", refresh: bool = False) -> Path:
    url = API.format(countries=";".join(REGIONS), indicator=indicator, years=years)
    answer = get(url, ROOT / "data" / "raw" / "worldbank", refresh)
    df = parse(answer)
    out_dir = ROOT / "data" / "sources" / "worldbank"
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"{indicator}.parquet"
    df.to_parquet(out, index=False)
    name = answer[1][0]["indicator"]["value"] if len(answer) > 1 and answer[1] else indicator
    missing = sorted(set(REGIONS.values()) - set(df["region"]))
    meta = {"indicator": indicator, "name": name, "years": years, "url": url, "no_data_for": missing,
            "lastupdated": answer[0].get("lastupdated"), "retrieved": dt.datetime.now().isoformat(timespec="seconds"),
            "rows": len(df)}
    (out_dir / f"{indicator}.json").write_text(json.dumps(meta, indent=1))
    print(f"{indicator} ({name}): {len(df):,} values, {df['region'].nunique()} regions"
          + (f", years {df['year'].min()}-{df['year'].max()}" if len(df) else "")
          + (f"; no data for {', '.join(missing)}" if missing else "") + f" -> {out}")
    return out


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("indicator")
    p.add_argument("--years", default="1990-2024", help="first-last")
    p.add_argument("--refresh", action="store_true")
    a = p.parse_args(argv)
    fetch(a.indicator, a.years.replace("-", ":"), a.refresh)


if __name__ == "__main__":
    sys.exit(main())
