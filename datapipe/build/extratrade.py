"""Electricity trade with the countries outside the model, on Eurostat's partner flows (docs/data/phase1.md section 93).

SubRes_41_TRADE-ELC-EXTRAEU (Russia, Belarus, Ukraine, Moldova, Turkey, Tunisia, Algeria, Morocco) and
SubRes_42_TRADE-ELC-BALKANS (Albania, Bosnia, North Macedonia, Serbia) fix each region's yearly imports (IMPELC-<p>)
and exports (EXPELC-<p>) by ACT_BND FX: the Balkans' 2010 and 2015 statistics, the others' projections of the 2010s
for 2020-2030. With the 2019 start year the base years took the projections: Romania imported 31.7 PJ from Moldova,
Turkey and Ukraine in 2019 (Eurostat: 7.5 PJ, from Serbia and Ukraine; Romania and Turkey share no line), Italy 23.7 PJ
from Tunisia (no line yet), Spain 23.7 PJ from Algeria from 2025; Romania's trade bound (UCE_CAL-IMP-MAX, section
74) took 11.3 PJ of slack.

Here every (region, partner, direction) is set to Eurostat's flow (nrg_ti_eh imports and nrg_te_eh exports by
partner, E7000, GWh -> PJ) in the calibration years (decision D12: 2019, 2023, and 2025 on 2024's;
datapipe.build.settings.CALIBRATION); a flow Eurostat does not have is 0. The
partners with a flow of 0.1 TWh in one of those years but no process get one (in SubRes_41, with its availability):
Montenegro (Italy's cable, 2019), Morocco's exports to Spain, the exports to Turkey, Moldova, Ukraine (Hungary,
Poland, Romania), Andorra and Liechtenstein. Russia and Belarus are 0 from 2025 (Finland stopped in 2022, the Baltic
states left their grid in February 2025). The projections after 2025 stay (Scen_BAU-General makes 2030-2050 upper
bounds); new processes hold 2025's value (the sheet's interpolation option 5).

    .venv/bin/python -m datapipe.build.extratrade [--write]
"""
import argparse
import csv
import sys
from pathlib import Path

import pandas as pd

from datapipe.build.settings import CALIBRATION

ROOT = Path(__file__).resolve().parents[2]
VEDA, V5 = ROOT / "model" / "veda", ROOT / "model" / "v5"
EUROSTAT = ROOT / "data" / "sources" / "eurostat"
EXTRA = Path("SubRES_TMPL") / "SubRes_41_TRADE-ELC-EXTRAEU"
BALKANS = Path("SubRES_TMPL") / "SubRes_42_TRADE-ELC-BALKANS"
BOUNDS = {EXTRA: EXTRA.with_name(EXTRA.name + "_Trans") / "IMP-EXP_ELC_ExtraEU.csv",
          BALKANS: BALKANS.with_name(BALKANS.name + "_Trans") / "exchange_NO_CH.csv"}
AVA = {s: s.with_name(s.name + "_Trans") / "AVA.csv" for s in BOUNDS}
SUP = EXTRA / "SUP_IMP-EXP_ELC_ExtraEU.csv"
REGIONS = "AT BE BG CH CY CZ DE DK EE EL ES FI FR HR HU IE IS IT LT LU LV MT NL NO PL PT RO SE SI SK UK".split()
CODE = {"DZ": "AG"}                                       # Eurostat's partner -> the process's suffix
NAME = {"RU": "Russia", "BY": "Belarus", "UA": "Ukraine", "MD": "Moldova", "TR": "Turkey", "TN": "Tunisia",
        "AG": "Algeria", "MA": "Morocco", "AL": "Albania", "BA": "Bosnia and Herzegovina", "MK": "North Macedonia",
        "RS": "Serbia", "ME": "Montenegro", "AD": "Andorra", "LI": "Liechtenstein", "XK": "Kosovo", "GE": "Georgia"}
YEARS = dict(CALIBRATION)                                 # model year -> Eurostat year
CUT, CUT_FROM = ("RU", "BY"), 2025
MIN_PJ = 0.36                                             # 0.1 TWh: a partner without a process gets one above it
AGGREGATES = {"TOTAL", "NSP", "EUR_OTH", "EX_SU_OTH", "AFR_OTH", "AME_OTH", "ASI_OTH", "ASI_NME_OTH", "OCE_OTH"}


def flows() -> pd.DataFrame:
    """(direction IMP|EXP, region, partner suffix) x model year -> PJ (0 where Eurostat has none; Russia and Belarus 0
    from 2025)"""
    out = []
    for name, kind in (("nrg_ti_eh", "IMP"), ("nrg_te_eh", "EXP")):
        d = pd.read_parquet(EUROSTAT / f"{name}.parquet", columns=["siec", "partner", "geo", "time", "value"])
        d = d[(d["siec"] == "E7000") & d["geo"].isin(REGIONS) & ~d["partner"].isin(REGIONS)
              & ~d["partner"].isin(AGGREGATES) & ~d["partner"].str.contains("_|EU|EA", regex=True)]
        d = d[d["time"].astype(int).isin(set(YEARS.values()))]
        out.append(d.assign(kind=kind, pj=d["value"] * 0.0036))
    d = pd.concat(out)
    d["partner"] = d["partner"].map(lambda p: CODE.get(p, p))
    t = d.pivot_table(index=["kind", "geo", "partner"], columns="time", values="pj", aggfunc="sum").fillna(0.0)
    t.columns = [int(c) for c in t.columns]
    t = pd.DataFrame({y: t.get(e, 0.0) for y, e in YEARS.items()})
    t.loc[t.index.get_level_values("partner").isin(CUT), [y for y in YEARS if y >= CUT_FROM]] = 0.0
    t.index = t.index.set_names(["kind", "region", "partner"])
    return t


def _read(rel: Path) -> list[list[str]]:
    """the published sheet (this module is the only writer of its v5 copy)"""
    return list(csv.reader(open(VEDA / rel, newline="", encoding="utf-8")))


def _write(rel: Path, rows: list[list[str]]):
    (V5 / rel).parent.mkdir(parents=True, exist_ok=True)
    with open(V5 / rel, "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh, lineterminator="\n").writerows(rows)


def _table(rows: list[list[str]], tag: str) -> tuple[int, int, int]:
    """(header row, first column, end row) of the table under `tag` (its rows end at the first blank row)"""
    i = next(k for k, r in enumerate(rows) if any(c.strip() == tag for c in r))
    end = i + 2
    while end < len(rows) and any(c.strip() for c in rows[end]):
        end += 1
    head = rows[i + 1]
    return i + 1, next(k for k, c in enumerate(head) if c.strip()), end


def availability(rows: list[list[str]]) -> dict[str, set[str]]:
    """the AVA sheet's process -> regions"""
    h, _, end = _table(rows, "~TFM_AVA")
    head = rows[h]
    p = head.index("PSET_PN")
    out = {}
    for r in rows[h + 1:end]:
        if len(r) > p and r[p].strip() and r[p].strip() != "*":
            out[r[p].strip()] = {c for k, c in enumerate(head) if len(c) == 2 and c.isupper() and k < len(r)
                                 and r[k].strip() == "1"}
    return out


def needed(f: pd.DataFrame) -> dict[str, set[str]]:
    """process -> regions with a flow of MIN_PJ in one of the years"""
    out = {}
    for (kind, region, partner), v in f.max(axis=1).items():
        if v >= MIN_PJ:
            out.setdefault(f"{kind}ELC-{partner}", set()).add(region)
    return out


def with_availability(rows: list[list[str]], add: dict[str, set[str]]) -> list[list[str]]:
    """the AVA sheet with the regions (and the processes) of `add`"""
    out = [list(r) for r in rows]
    h, c0, end = _table(out, "~TFM_AVA")
    head = out[h]
    p = head.index("PSET_PN")
    col = {c: k for k, c in enumerate(head) if len(c) == 2 and c.isupper()}
    seen = set()
    for r in out[h + 1:end]:
        name = r[p].strip() if len(r) > p else ""
        if name in add:
            seen.add(name)
            r.extend([""] * (len(head) - len(r)))
            for g in add[name]:
                r[col[g]] = "1"
    new = []
    for name in sorted(set(add) - seen):
        r = [""] * len(head)
        r[p] = name
        for g in add[name]:
            r[col[g]] = "1"
        new.append(r)
    return out[:end] + new + out[end:]


def with_processes(rows: list[list[str]], new: list[str]) -> list[list[str]]:
    """SUP_IMP-EXP_ELC_ExtraEU with the `new` processes in its ~FI_T and ~FI_Process tables"""
    out = [list(r) for r in rows]
    for tag in ("~FI_Process", "~FI_T"):                  # the lower table first: the upper's insert shifts it
        h, _, end = _table(out, tag)
        head = out[h]
        add = []
        for name in new:
            imp = name.startswith("IMP")
            desc = f"Electricity {'import from' if imp else 'export to'} {NAME.get(name[-2:], name[-2:])}"
            r = [""] * len(head)
            if tag == "~FI_T":
                r[head.index("TechName")], r[head.index("TechDesc")] = name, desc
                r[head.index("Comm-OUT" if imp else "Comm-IN")] = "ELCHIG"
            else:
                r[head.index("Sets")], r[head.index("TechName")], r[head.index("TechDesc")] = \
                    ("IMP" if imp else "EXP"), name, desc
                r[head.index("Tact")], r[head.index("Tslvl")] = "PJ", "DAYNITE"
            add.append(r)
        out = out[:end] + add + out[end:]
    return out


def with_bounds(rows: list[list[str]], f: pd.DataFrame, ava: dict[str, set[str]]) -> tuple[list[list[str]], int]:
    """the ~TFM_DINS table with the years of YEARS on `f` for the processes of `ava` (rows of other years kept; Russia's
    and Belarus's after CUT_FROM 0); returns (rows, values written)"""
    out = [list(r) for r in rows]
    h, c0, end = _table(out, "~TFM_DINS")
    head = out[h]
    idx = {c.strip(): k for k, c in enumerate(head) if c.strip()}
    regions = [c for c in head if len(c) == 2 and c.isupper()]
    regions += sorted({g for gs in ava.values() for g in gs} - set(regions))
    body, order = {}, []
    attribute = ts = lim = None
    for r in out[h + 1:end]:
        r = r + [""] * (len(head) - len(r))
        name, year = r[idx["PSet_PN"]].strip(), int(r[idx["Year"]])
        ts, lim, attribute = r[idx["TimeSlice"]], r[idx["LimType"]], r[idx["Attribute"]]
        if name not in order:
            order.append(name)
        vals = {g: r[k] for g, k in ((g, head.index(g)) for g in regions if g in head)}
        if name[-2:] in CUT and year >= CUT_FROM:
            vals = {g: ("0" if v.strip() else v) for g, v in vals.items()}
        body[(name, year)] = vals
    n = 0
    for name in sorted(ava, key=lambda x: (x not in order, x)):
        if name not in order:
            order.append(name)
        kind, partner = name[:3], name[-2:]
        for year in YEARS:
            vals = dict(body.get((name, year), {}))
            for g in ava[name]:
                v = f.at[(kind, g, partner), year] if (kind, g, partner) in f.index else 0.0
                vals[g] = repr(round(float(v), 6))
                n += 1
            body[(name, year)] = vals
    table = [[""] * c0 + ["TimeSlice", "LimType", "Attribute", "Year", "PSet_PN"] + regions]
    for name in order:
        for year in sorted(y for (p, y) in body if p == name):
            v = body[(name, year)]
            table.append([""] * c0 + [ts, lim, attribute, str(year), name] + [v.get(g, "") for g in regions])
    return out[:h] + table + out[end:], n


def write_v5() -> pd.DataFrame:
    f = flows()
    need = needed(f)
    ava = {s: availability(_read(AVA[s])) for s in BOUNDS}
    defined = {p for s in ava for p in ava[s]}
    new = sorted(set(need) - defined)
    add = {s: {p: need[p] - ava[s][p] for p in ava[s] if p in need and need[p] - ava[s][p]} for s in BOUNDS}
    add[EXTRA].update({p: need[p] for p in new})
    for s in BOUNDS:
        if add[s]:
            _write(AVA[s], with_availability(_read(AVA[s]), add[s]))
        full = {p: ava[s].get(p, set()) | add[s].get(p, set()) for p in set(ava[s]) | set(add[s])}
        full = {p: g for p, g in full.items() if p.startswith(("IMPELC-", "EXPELC-")) and p != "IMPELC-DESTEC"}
        rows, n = with_bounds(_read(BOUNDS[s]), f, full)
        _write(BOUNDS[s], rows)
        print(f"{BOUNDS[s].name}: {n} bounds on Eurostat ({', '.join(map(str, YEARS))}); "
              f"regions added: {', '.join(f'{p} {sorted(g)}' for p, g in sorted(add[s].items())) or 'none'}")
    if new:
        _write(SUP, with_processes(_read(SUP), new))
        print(f"{SUP.name}: new processes {', '.join(new)}")
    return f


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    f = write_v5() if a.write else flows()
    print(f[f.max(axis=1) >= MIN_PJ].round(2).to_string())


if __name__ == "__main__":
    sys.exit(main())
