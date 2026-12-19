"""The services' new electricity uses at the base-year stock's intensity (docs/data/phase1.md section 138).

The services' lighting, ventilation, ICT, refrigeration, street lighting and building technologies are two stocks:
the existing one (NRbldg_BuildLight ... of VT_EUReg_COM's TechELC-COM, retiring by 2029) and the new appliances
(NRbldg_N-BuildLight1-4, _N-BuildTech1, _N-ICTM1, _N-Refrig1-4, _N-StLight, _N-Vent of SubRES_30), whose efficiency is
the existing stock's in the base year times the technology's ratio: SubRES_30's ~TFM_UPD (INS-UPD_Others) multiplies
each new appliance's EFF by the reciprocal of the template's INPUT coefficient, by region. The COM template was
recalculated on 2019 (datapipe.build.com): its INPUT fell (Germany's lighting 0.087 -> 0.039 PJ per unit), the update
rows kept the 2010 reciprocals, and the new appliances consume 1.2-6 times the electricity of the 2019 stock per unit
(Germany: lighting 0.073, ventilation 0.102). As the old stock retires the services' electricity rose on its own:
Germany's 2025 at 1.43 x Eurostat's 2024, the countries together 1.10 x in 2023 and 1.21 x in 2025 (the fifty-ninth
fast case), while the demands of the six uses follow Eurostat's electricity.

Here the six update rows take the reciprocal of the base year's INPUT (the overlay's TechELC-COM, i.e. the recalculated
template for the EU-27 and the published one elsewhere), so that a new appliance is as efficient as the 2019 stock
times its ratio (fluorescent lighting 0.84 of the stock's 2010 electricity, the A+ refrigerators 0.72, the others
1: "equal to other equipments" in the template's words). Proper new appliances (LED, heat-recovery ventilation) are
phase 2's technology update (decision D4); until then the turnover of the stock changes no intensity. The households'
appliances need nothing: their INPUT coefficients are still the published ones, which the update rows already mirror.

    .venv/bin/python -m datapipe.build.appliances [--write]
"""
import argparse
import csv
import sys
from pathlib import Path

import pandas as pd

from datapipe.build import vedatable

ROOT = Path(__file__).resolve().parents[2]
VEDA, V5 = vedatable.SOURCE, vedatable.TARGET
TECH = Path("VT_EUReg_COM_V2p0") / "TechELC-COM.csv"
UPD = Path("SubRES_TMPL") / "SUBRES_30_TECHS_HeatingCooling_Trans" / "INS-UPD_Others.csv"
USES = {"BuildLight": "NRbldg_BuildLight", "BuildTech": "NRbldg_BuildTech", "ICTM": "NRbldg_ICTM", "Refrig": "NRbldg_Refrig",
        "StLight": "NRbldg_StLight", "Vent": "NRbldg_Vent"}          # update row "NRbldg_<use>*" -> the stock's process


def inputs(path: Path) -> pd.DataFrame:
    """the ~FI_T: INPUT tables of TechELC-COM: index the stock's process, columns the regions, PJ per unit"""
    out = []
    for k in range(len(USES)):
        t = vedatable.read(path, "~FI_T: INPUT", k)
        row = t.iloc[0]
        out.append(pd.to_numeric(row[3:].dropna(), errors="coerce").rename(row["TechName"]))
    return pd.DataFrame(out)


def _regions(head: list[str]) -> dict:
    return {h: j for j, h in enumerate(head) if len(h) == 2 and h.isupper()}


def rewrite_upd(upd: list[list[str]], old: pd.DataFrame, new: pd.DataFrame) -> tuple[list[list[str]], pd.DataFrame]:
    """the EFF update rows of the services' new appliances with the base year's INPUT: each region's factor times the
    published INPUT over the base year's; (the rows, a table region -> {use: factor on the published one})"""
    out = [list(r) for r in upd]
    changed = {}
    for i, r in enumerate(out):
        if len(r) < 4 or r[2] != "EFF" or not r[0].startswith("NRbldg_") or not r[3].startswith("*N-"):   # (PSET_PN is in the first column)
            continue
        proc = USES.get(r[0][len("NRbldg_"):-1])
        if proc is None or i == 0:
            continue
        cols = _regions(next(h for h in out[:i][::-1] if "Attribute" in h and "PSET_PN" in h))   # the table's header row
        for c, j in cols.items():
            v = r[j]
            if not v.startswith("*") or c not in old.columns or c not in new.columns:
                continue
            o, n = old.at[proc, c], new.at[proc, c]
            if not (o > 0 and n > 0):
                continue
            f = float(o) / float(n)
            changed.setdefault(c, {})[proc] = f
            if abs(f - 1.0) > 1e-9:
                r[j] = "*" + repr(float(v[1:]) * f)
    return out, pd.DataFrame(changed).T


def _read(path: Path) -> list[list[str]]:
    return list(csv.reader(open(path, newline="", encoding="utf-8")))


def table(path: Path | None = None) -> pd.DataFrame:
    """region -> {use: the baseline new appliance's electricity per unit over the stock's in the base year}, as the
    update sheet `path` (the overlay's) stands: 1 when it carries the base year's coefficients"""
    path = path or (V5 / UPD if (V5 / UPD).exists() else VEDA / UPD)
    new = inputs(V5 / TECH)
    out = []
    rows = _read(path)
    for i, r in enumerate(rows):
        if len(r) < 4 or r[2] != "EFF" or not r[0].startswith("NRbldg_") or not r[3].startswith("*N-"):
            continue
        proc = USES[r[0][len("NRbldg_"):-1]]
        cols = _regions(next(h for h in rows[:i][::-1] if "Attribute" in h and "PSET_PN" in h))
        out.append(pd.Series({c: 1.0 / (float(r[j][1:]) * new.at[proc, c]) for c, j in cols.items()
                              if c in new.columns and new.at[proc, c] > 0}, name=proc))
    return pd.DataFrame(out).rename(index=USES).T


def write_v5() -> pd.DataFrame:
    """the update sheet of the overlay: the published sheet with the six rows on the base year's INPUT"""
    src = V5 / TECH if (V5 / TECH).exists() else VEDA / TECH       # the recalculated template when com has run
    out, factor = rewrite_upd(_read(VEDA / UPD), inputs(VEDA / TECH), inputs(src))
    (V5 / UPD).parent.mkdir(parents=True, exist_ok=True)
    with open(V5 / UPD, "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh).writerows(out)
    return factor


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--write", action="store_true")
    a = p.parse_args(argv)
    if a.write:
        f = write_v5()
        print(f"{UPD.name}: {int((f != 1).sum().sum())} of {int(f.notna().sum().sum())} new appliances' efficiencies on the "
              f"base year's stock ({f.index.size} regions)")
        return
    t = table()
    print("the new appliances' electricity per unit over the stock's in the base year, as the update rows stand:")
    print(t.round(2).T[[c for c in ("AT", "DE", "ES", "FR", "IT", "PL", "CH", "UK") if c in t.index]].to_string())


if __name__ == "__main__":
    sys.exit(main())
