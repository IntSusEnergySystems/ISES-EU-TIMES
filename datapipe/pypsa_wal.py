"""Data already downloaded by pypsa-wal (PyPSA-Eur's data layer: <root>/<dataset>/<source>/<version>/), linked into
data/raw/pypsa-wal/<dataset>/<version>, with a provenance file data/sources/pypsa-wal/<dataset>.json; downloaded from
the archive (else primary) URL when pypsa-wal has not got it or is not there. The URLs and versions are the rows of
PyPSA-Eur's data/versions.csv for our datasets, kept in datapipe/pypsa_wal_versions.csv (a clone needs no pypsa-wal).

    .venv/bin/python -m datapipe.pypsa_wal jrc_idees 2023-v1 [--root /sylvain/git/pypsa-wal/data]
"""
import argparse
import csv
import datetime as dt
import json
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PYPSA_WAL = Path("/sylvain/git/pypsa-wal/data")
VERSIONS = ROOT / "datapipe" / "pypsa_wal_versions.csv"


def versions(dataset: str, version: str, table: Path = VERSIONS) -> list[dict]:
    """The rows of the versions table for that dataset and version, archive first."""
    with open(table, newline="") as f:
        rows = [r for r in csv.DictReader(f) if r["dataset"] == dataset and r["version"] == version]
    return sorted(rows, key=lambda r: r["source"] != "archive")


def fetch(dataset: str, version: str, root: Path = PYPSA_WAL) -> dict:
    rows = versions(dataset, version)
    if not rows:
        sys.exit(f"{dataset} {version} not in {VERSIONS} (copy its rows from PyPSA-Eur's data/versions.csv)")
    dst = ROOT / "data" / "raw" / "pypsa-wal" / dataset / version
    dst.parent.mkdir(parents=True, exist_ok=True)
    local = next((root / dataset / r["source"] / version for r in rows if (root / dataset / r["source"] / version).is_dir()), None)
    if local:
        if dst.is_symlink():
            dst.unlink()
        if not dst.exists():
            dst.symlink_to(local)
        how = {"linked_from": str(local)}
    else:
        url = next(r["url"] for r in rows if r["url"])
        dst.mkdir(exist_ok=True)
        target = dst / url.rstrip("/").split("/")[-1]
        urllib.request.urlretrieve(url, target)
        how = {"downloaded_from": url}
    files = sorted(p for p in dst.rglob("*") if p.is_file())
    info = {"dataset": dataset, "version": version, **how,
            "urls": {r["source"]: r["url"] for r in rows}, "note": rows[0]["note"],
            "retrieved": dt.datetime.now().isoformat(timespec="seconds"),
            "files": [{"path": str(p.relative_to(dst)), "bytes": p.stat().st_size} for p in files[:200]],
            "n_files": len(files)}
    out = ROOT / "data" / "sources" / "pypsa-wal" / f"{dataset}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(info, indent=1))
    return info


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("dataset")
    p.add_argument("version")
    p.add_argument("--root", type=Path, default=PYPSA_WAL)
    a = p.parse_args(argv)
    info = fetch(a.dataset, a.version, a.root)
    print(f"{a.dataset} {a.version}: {info['n_files']} files, {info.get('linked_from') or info.get('downloaded_from')}")


if __name__ == "__main__":
    main()
