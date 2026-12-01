"""Residential air conditioners of the updated model (B5, C7; docs/data/phase1.md section 13): capacity from the
households that have one, availability from the base year's useful cooling.

The template (VT_EUReg_RSD, TechCool-RES) gives every dwelling an air conditioner (rows 4-6: dwellings x 2 kW per
flat, 5 kW per house), so the availability that reproduces the base year's useful cooling (rows 32-34, NCAP_AFA UP =
useful / (capacity x 31.536)) is 2-5 full-load hours a year in the cold countries, and SubRES_30's ~TFM_UPD
(INS-UPD_SpCool) gives it to every R_ES-SC-* cooler, the base-year ones (over TechCool-RES's) and the new ones: a PJ
of new cooling then costs as much as the dummy import (C7), and the v5 BAU left 14 PJ a year unmet from 2030.

Here, EU-27: the capacity is the households with space cooling (JRC-IDEES 2023, RES_hh_num, base year) in the
template's mix of dwelling types and kW per dwelling, the availability the base year's useful cooling (JRC-IDEES,
thermal energy service) over that capacity: 35-4,600 full-load hours. CH, UK, NO and IS, without JRC-IDEES, take the
mean availability of neighbours (ANALOG) when above their own, their capacity then following from their template's
useful cooling; the western Balkans keep theirs (200-570 h). The UPD row takes the new availability, and the
reversible heat pumps' cooling output (RSD_SpCool: NCAP_AFC of R_ES_SH* on R_ES-*-SpCool, published at about 0.15 of
the coolers') is scaled by the same factor. Each region's capacity is split among the dwelling types by their
base-year cooling demand (dwelling stock x cooling per dwelling, All_Stock's INPUT), not by dwellings x kW: with
2 kW per flat and 5 per house against half a house's cooling per flat, the flats' coolers covered 82-91 % of their
demand at the common availability and 9 units of flats' cooling a year were dummy imports in 26 regions (section 41).
Reads the published template, JRC-IDEES and the overlay's dwellings: it can run again; it
writes TechCool-RES over datapipe.build.rsd's, so it runs after it (rsd.write_v5 calls it).

    .venv/bin/python -m datapipe.build.cooling [--year 2019] [--write]
"""
import argparse
import csv
import shutil
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
VEDA, V5 = ROOT / "model" / "veda", ROOT / "model" / "v5"
TECH = Path("VT_EUReg_RSD_V2p0") / "TechCool-RES.csv"
SUBRES = Path("SubRES_TMPL") / "SUBRES_30_TECHS_HeatingCooling_Trans"
UPD, AFC = SUBRES / "INS-UPD_SpCool.csv", SUBRES / "RSD_SpCool.csv"
KW = {3: 2.0, 4: 5.0, 5: 5.0}           # TechCool-RES rows (0-based) of flats, detached, semi-detached: kW (column AR)
DWELLINGS = {3: ("Rdw_Flat",), 4: ("Rdw_DetH", "Rdw_DetH-70"), 5: ("Rdw_SDetH",)}   # the rows' dwelling processes
INPUT = Path("VT_EUReg_RSD_V2p0") / "All_Stock.csv"                                 # ~FI_T: INPUT, cooling per dwelling
AFA_ROWS, PJ_PER_GW, KTOE_PJ = (31, 32, 33), 31.536, 0.041868
ANALOG = {"CH": ["AT", "DE", "FR", "IT"], "UK": ["IE", "FR", "BE", "NL"],
          "NO": ["SE", "FI", "DK"], "IS": ["SE", "FI", "DK"]}


def idees(year: int = 2019) -> tuple[dict, dict]:
    """country -> households with space cooling; country -> useful cooling, PJ"""
    from datapipe.build.rsd import index_2023
    ix = index_2023(year)
    pick = lambda kind: {c: v for (k, c, u, s), v in ix.items() if k == kind and u == "SC" and s is None}
    return pick("NUM"), {c: v * KTOE_PJ for c, v in pick("TES").items()}


def _columns(head: list[str]) -> dict:
    return {h: j for j, h in enumerate(head) if len(h) == 2 and h.isupper()}


def demand_shares() -> dict:
    """region -> {TechCool-RES row: the dwelling type's share of the base-year cooling demand}: the dwellings (the
    overlay's Dwelling stock, by process) times their cooling input per dwelling (All_Stock's ~FI_T: INPUT)"""
    from datapipe.build import dwellings
    stock = dwellings.stock(dwellings._read(dwellings.STOCK), by="process")
    rows = _read(V5 / INPUT if (V5 / INPUT).exists() else VEDA / INPUT)
    i = next(k for k, r in enumerate(rows) if any(c.strip() == "~FI_T: INPUT" for c in r))
    head = rows[i + 1]
    cols = _columns(head)
    per = {}
    for r in rows[i + 2:]:
        if len(r) > 1 and r[0] in sum(DWELLINGS.values(), ()) and r[1].endswith("SpCool"):
            per[r[0]] = {c: float(r[j]) for c, j in cols.items() if j < len(r) and r[j].strip()}
    out = {}
    for c in cols:
        d = {t: sum(stock.get((c, p), 0.0) * per.get(p, {}).get(c, 0.0) for p in ps) for t, ps in DWELLINGS.items()}
        if sum(d.values()) > 0:
            out[c] = {t: v / sum(d.values()) for t, v in d.items()}
    return out


def availability(tech: list[list[str]], cooled: dict, useful: dict, shares: dict | None = None) -> pd.DataFrame:
    """region -> the template's capacity (GW) and availability, the useful cooling (PJ), the new capacity by type
    (r3-r5, GW) and in all, availability and full-load hours; `tech` the published TechCool-RES; with `shares`
    (demand_shares) each region's capacity split among the types by their cooling demand"""
    rows = []
    for c, j in _columns(tech[2]).items():
        caps = {r: float(tech[r][j] or 0) for r in KW}
        afa = float(tech[AFA_ROWS[0]][j] or 0)
        r = {"region": c, "capacity": sum(caps.values()), "afa": afa, "useful": afa * sum(caps.values()) * PJ_PER_GW}
        if c in cooled and c in useful and sum(caps.values()) > 0:
            dwellings = {t: v / KW[t] for t, v in caps.items()}
            new = {t: cooled[c] * n / sum(dwellings.values()) * KW[t] / 1e6 for t, n in dwellings.items()}
            r["useful"] = useful[c]
        else:
            new = caps
        if shares and c in shares:
            total = sum(new.values())
            new = {t: total * shares[c][t] for t in KW}
        rows.append({**r, **{f"r{t}": v for t, v in new.items()}})
    t = pd.DataFrame(rows).set_index("region")
    t["capacity_new"] = t[[f"r{r}" for r in KW]].sum(axis=1)
    t["afa_new"] = (t["useful"] / (t["capacity_new"] * PJ_PER_GW)).where(t["capacity_new"] > 0, t["afa"])
    for c, near in ANALOG.items():
        if c in t.index and t.at[c, "useful"] > 0:
            afa = max(t.at[c, "afa"], t.loc[[n for n in near if n in cooled], "afa_new"].mean())
            for r in KW:
                t.at[c, f"r{r}"] *= t.at[c, "afa_new"] / afa
            t.at[c, "afa_new"] = afa
    t["capacity_new"] = t[[f"r{r}" for r in KW]].sum(axis=1)
    t["hours"] = t["afa_new"] * 8760
    return t


def rewrite_tech(tech: list[list[str]], t: pd.DataFrame) -> list[list[str]]:
    out = [list(r) for r in tech]
    for c, j in _columns(out[2]).items():
        for r in KW:
            if out[r][j] not in ("", None):
                out[r][j] = repr(float(t.at[c, f"r{r}"]))
        for r in AFA_ROWS:
            if out[r][j] not in ("", None):
                out[r][j] = repr(float(t.at[c, "afa_new"]))
    return out


def rewrite_upd(upd: list[list[str]], t: pd.DataFrame) -> tuple[list[list[str]], dict]:
    """the AFA row of R_ES-SC-* with the new availabilities; region -> factor on the published one"""
    out = [list(r) for r in upd]
    h = next(i for i, r in enumerate(out) if "Attribute" in r and "PSET_PN" in r)
    row = next(r for r in out[h + 1:] if len(r) > 3 and r[out[h].index("Attribute")] == "AFA")
    factor = {}
    for c, j in _columns(out[h]).items():
        if c in t.index and row[j] not in ("", None) and float(row[j]) > 0:
            if abs(float(t.at[c, "afa_new"]) / float(row[j]) - 1) < 1e-9:
                continue                                     # kept (the western Balkans)
            factor[c] = float(t.at[c, "afa_new"]) / float(row[j])
            row[j] = repr(float(t.at[c, "afa_new"]))
    return out, factor


def rewrite_afc(afc: list[list[str]], factor: dict) -> list[list[str]]:
    out = [list(r) for r in afc]
    h = next(i for i, r in enumerate(out) if "Attribute" in r and "PSET_PN" in r)
    cols = _columns(out[h])
    for r in out[h + 1:]:
        if len(r) > 3 and r[out[h].index("Attribute")] == "NCAP_AFC":
            for c, j in cols.items():
                if c in factor and r[j] not in ("", None) and float(r[j]) != 0:
                    r[j] = repr(float(r[j]) * factor[c])
    return out


def _read(path: Path) -> list[list[str]]:
    return list(csv.reader(open(path, newline="", encoding="utf-8")))


def _write(rows: list[list[str]], path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh).writerows(rows)


def table(year: int = 2019) -> pd.DataFrame:
    return availability(_read(VEDA / TECH), *idees(year), shares=demand_shares())


def write_v5(year: int = 2019) -> pd.DataFrame:
    t = table(year)
    upd, factor = rewrite_upd(_read(VEDA / UPD), t)
    _write(rewrite_tech(_read(V5 / TECH), t), V5 / TECH)
    _write(upd, V5 / UPD)
    _write(rewrite_afc(_read(VEDA / AFC), factor), V5 / AFC)
    shutil.copy2(VEDA / SUBRES / "_workbook.json", V5 / SUBRES / "_workbook.json")
    return t


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--year", type=int, default=2019)
    p.add_argument("--write", action="store_true")
    a = p.parse_args(argv)
    t = write_v5(a.year) if a.write else table(a.year)
    print(t[["capacity", "afa", "useful", "capacity_new", "afa_new", "hours"]].round(4).to_string())


if __name__ == "__main__":
    sys.exit(main())
