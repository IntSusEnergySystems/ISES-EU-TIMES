"""Parse the Veda DD files of a TIMES run folder into two long tables (parquet).

    python scripts/dd2parquet.py <run folder> <out folder>

Writes
  inputs_params.parquet : param, file, seq, ndim, d1..d8, value
  inputs_sets.parquet   : set, file, seq, ndim, d1..d8, text
The DD files are read in the order the run file includes them; `seq` is the global record order, so the
value TIMES uses for a duplicated key is the one with the highest `seq` (later files override earlier ones).
"""
import re
import sys
from pathlib import Path

import pandas as pd

MAXD = 8
TOK = re.compile(r"'([^']*)'|\"([^\"]*)\"|([^.\s'\"]+)")


def dd_order(run_folder: Path) -> list[Path]:
    run = next(run_folder.glob("*.run"))
    files = re.findall(r"^\$BATINCLUDE\s+(\S+\.dd)", run.read_text(errors="replace"), flags=re.M | re.I)
    return [run_folder / f for f in files if (run_folder / f).exists()]


def split_key(key: str) -> list[str]:
    return [a or b or c for a, b, c in TOK.findall(key)]


def parse_line(line: str, is_set: bool):
    """Return (index tuple, value-or-text). Keys are dot-joined, quoted or bare; the value follows whitespace."""
    s = line.strip()
    # walk the key: tokens joined by '.', a quoted token may contain spaces
    i, n = 0, len(s)
    while i < n:
        if s[i] in "'\"":
            j = s.find(s[i], i + 1)
            i = n if j < 0 else j + 1
        elif s[i] in " \t":
            break
        else:
            i += 1
    key, rest = s[:i], s[i:].strip()
    idx = split_key(key)
    if is_set:
        return idx, rest.strip("'\"")
    if not rest:            # a scalar: the line is the value alone
        return [], key
    return idx, rest


def to_float(v: str):
    u = v.upper()
    if u == "EPS":
        return 0.0
    if u in ("INF", "+INF"):
        return float("inf")
    if u == "-INF":
        return float("-inf")
    try:
        return float(v)
    except ValueError:
        return None


def parse_file(path: Path, seq0: int, prows: list, srows: list) -> int:
    seq = seq0
    name, is_set, inside = None, False, False
    for raw in path.open(errors="replace"):
        line = raw.rstrip("\n")
        st = line.strip()
        if not st or st.startswith("*") or st.startswith("$"):
            continue
        if not inside:
            m = re.match(r"^SET\s+([A-Za-z0-9_]+)", st, re.I)
            if m:
                name, is_set = m.group(1).upper(), True
                if st.endswith("/"):
                    inside = True
                continue
            if re.match(r"^PARAMETERS?\b", st, re.I):
                name, is_set = None, False
                continue
            m = re.match(r"^([A-Za-z0-9_]+)\s*(?:'[^']*')?\s*/\s*$", st)
            if m:
                name, is_set, inside = m.group(1).upper(), False, True
                continue
            if st == "/" and name:
                inside = True
            continue
        if st.startswith("/"):
            inside = False
            continue
        idx, val = parse_line(st, is_set)
        idx = idx[:MAXD] + [None] * (MAXD - len(idx))
        nd = sum(x is not None for x in idx)
        if is_set:
            srows.append((name, path.name, seq, nd, *idx, val))
        else:
            prows.append((name, path.name, seq, nd, *idx, to_float(val)))
        seq += 1
    return seq


def main(run_folder: str, out: str):
    rf, of = Path(run_folder), Path(out)
    of.mkdir(parents=True, exist_ok=True)
    prows, srows, seq = [], [], 0
    files = dd_order(rf)
    for f in files:
        seq = parse_file(f, seq, prows, srows)
    dcols = [f"d{i}" for i in range(1, MAXD + 1)]
    p = pd.DataFrame(prows, columns=["param", "file", "seq", "ndim", *dcols, "value"])
    s = pd.DataFrame(srows, columns=["set", "file", "seq", "ndim", *dcols, "text"])
    for df in (p, s):
        for c in ["file", *dcols] + (["param"] if "param" in df else ["set"]):
            df[c] = df[c].astype("category")
    p.to_parquet(of / "inputs_params.parquet", index=False)
    s.to_parquet(of / "inputs_sets.parquet", index=False)
    pd.DataFrame({"file": [f.name for f in files], "order": range(len(files))}).to_csv(of / "dd_files.csv", index=False)
    print(f"{len(files)} DD files: {len(p):,} parameter records ({p.param.nunique()} parameters), "
          f"{len(s):,} set records ({s.set.nunique()} sets) -> {of}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
