"""The recovered-paper supply caps on the base year's need (docs/data/phase1.md section 95).

VT_EUReg_SUP's Reserves caps the supply of recovered paper (MINMPPRYC1, BNDACT UP, the same value in 2005 and 2050)
in five countries at 2005 values: Austria 2.31 Mt, Czechia 0.30, Germany 15.3, Hungary 0.11, Slovakia 0.19. The
model has no pulp trade, and the industry template fixes each country's pulp mix (Austria: 85 % recycled pulp); with
the 2019 paper production the recycled pulp of Austria, Hungary, Slovakia and Czechia needs more recovered paper than
the cap, the recycled pulp plants ran part-loaded and the rest of the pulp was a dummy import (2.4 Mt in the
thirty-seventh fast case). Here each cap is at least 1.01 x the 2019 need: the recycled pulp stock (IPP's
IPPPUPRYC00 STOCK) times its recovered-paper input (1.15 t/t) plus the paper machines' direct input (IPPLOWQUA00:
0.09 t per t of paper) times their stock, from the recalculated IND template (model/v5, datapipe.build.ind). A cap
above the need is kept.

The pulp mix itself is far from JRC-IDEES (Germany's virgin pulp 9.6 Mt against 2.3, Finland's 4.9 against 11.6);
the fast experiment that put it on JRC-IDEES (scenarios/JRC_BAU_v5_fast_pulp) showed that the chemical pulp's
black liquor and heat chain has to move with it: left to the IND template's port (decision D11).

    .venv/bin/python -m datapipe.build.paper [--write]
"""
import argparse
import csv
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
VEDA, V5 = ROOT / "model" / "veda", ROOT / "model" / "v5"
RESERVES = Path("VT_EUReg_SUP_V2p0") / "Reserves.csv"
IPP = Path("VT_EUReg_IND_V2p0") / "IPP.csv"
SUPPLY, HEADROOM = "MINMPPRYC1", 1.01
USERS = {"IPPPUPRYC00": "MPPRYC", "IPPLOWQUA00": "MPPRYC"}     # process -> its recovered-paper input


def _rows(rel: Path, root: Path) -> list[list[str]]:
    return list(csv.reader(open(root / rel, newline="", encoding="utf-8")))


def _num(x: str) -> float | None:
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def need(rows: list[list[str]] | None = None) -> pd.Series:
    """country -> recovered paper the 2019 stocks need (Mt): sum over USERS of input coefficient (the country's, or
    the default in the Value column) x STOCK"""
    rows = rows if rows is not None else _rows(IPP, V5)
    head = next(r for r in rows if len(r) > 7 and r[3:6] == ["TechName", "Attribute", "CommName"])
    first = head.index("AT")                       # the default value in the column before (the year 2010)
    countries = [c for c in head[first:] if len(c) == 2 and c.isupper()]
    cols = {c: first + k for k, c in enumerate(countries)}
    coef, stock = {}, {}
    for r in rows:
        if len(r) <= first or r[3] not in USERS:
            continue
        if r[4] == "INPUT" and r[5] == USERS[r[3]]:
            default = _num(r[6])
            coef[r[3]] = {c: (_num(r[k]) if _num(r[k]) is not None else default) for c, k in cols.items()}
        elif r[4] == "STOCK":
            stock[r[3]] = {c: _num(r[k]) or 0.0 for c, k in cols.items()}
    out = {c: sum((coef.get(p, {}).get(c) or 0.0) * stock.get(p, {}).get(c, 0.0) for p in USERS) for c in cols}
    return pd.Series(out)


def raised(rows: list[list[str]], n: pd.Series) -> tuple[list[list[str]], dict]:
    """Reserves with MINMPPRYC1's BNDACT UP at max(cap, HEADROOM x need), every year row; {country: (old, new)}"""
    out = [list(r) for r in rows]
    head = next(r for r in out if "TechName" in r and "Attribute" in r and "Year" in r)
    t, a, lim = head.index("TechName"), head.index("Attribute"), head.index("LimType")
    cols = {c: k for k, c in enumerate(head) if len(c) == 2 and c.isupper()}
    changed = {}
    for r in out:
        if len(r) > lim and r[t] == SUPPLY and r[a] == "BNDACT" and r[lim] == "UP":
            for c, k in cols.items():
                old = _num(r[k]) if k < len(r) else None
                if old is None or c not in n.index:
                    continue
                new = round(HEADROOM * float(n[c]), 6)
                if new > old:
                    r[k] = repr(new)
                    changed[c] = (old, new)
    return out, changed


def write_v5() -> dict:
    n = need()
    out, changed = raised(_rows(RESERVES, VEDA), n)
    (V5 / RESERVES).parent.mkdir(parents=True, exist_ok=True)
    with open(V5 / RESERVES, "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh, lineterminator="\n").writerows(out)
    print(f"{RESERVES}: recovered-paper caps raised to {HEADROOM} x the 2019 need: "
          + ", ".join(f"{c} {o:.3f} -> {v:.3f}" for c, (o, v) in sorted(changed.items())))
    return changed


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    if a.write:
        write_v5()
    else:
        print(need().round(3).to_string())


if __name__ == "__main__":
    sys.exit(main())
