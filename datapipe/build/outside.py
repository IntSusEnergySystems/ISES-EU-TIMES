"""The households of the UK and Norway on Eurostat's end uses (docs/data/phase1.md section 82).

JRC-IDEES 2023 covers the EU-27 only: `rsd.py` leaves the UK, Norway, Switzerland and Iceland with the template's 2010
inputs, and `heaters.py` cannot calibrate their devices. Eurostat's household end uses (nrg_d_hhq: final energy of
space heating, water heating and cooking by fuel) cover the UK and Norway. Converted to useful energy with the model's
own device efficiencies of the country (TechHeat-RES, TechWaterHeat-RES, TechCook-RES: EFF, times the space heaters'
activity-to-heat factor PRC_ACTFLO: the UK's gas boilers 0.9 x 0.755; so that the devices then burn Eurostat's fuel), their 2019 space heat is about 870 PJ in the UK (the model's demand: 894) and 118 in Norway
(the model's: 56; its electricity 0.90 x Eurostat's, its space heat partly a dummy). The heat pumps' electricity is
inferred from the ambient heat Eurostat reports (RA600 / (COP - 1)), the rest of the electricity is resistive.

- `useful(year, use)`: (country, system) -> PJ of useful energy, the form of JRC-IDEES's (heaters.useful takes it for
  these countries: their devices on their fuels' useful energy, as the EU-27's);
- `scale_demand`: the dwellings' per-dwelling inputs (All_Stock INPUT, VDA_FLOP of R_ES-*-SpHeat-I, -WatHeat, -Cook)
  of these countries scaled so that the dwelling stock (Dwelling_stock's PASTI) times them gives that useful energy
  (space heat: times the year's weather adjustment, section 85);
- `scale_appliances`: their lighting and appliances' 2019 demands and stocks (TechELC-RES) so that their electricity
  is Eurostat's (FC_OTH_HH_E_LE; section 86).
Runs after datapipe.build.rsd, before heaters; rerunning changes nothing.

    .venv/bin/python -m datapipe.build.outside [--write]
"""
import argparse
import csv
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RSD = ROOT / "model" / "v5" / "VT_EUReg_RSD_V2p0"
EUROSTAT = ROOT / "data" / "sources" / "eurostat" / "nrg_d_hhq.parquet"
COUNTRIES = ("UK", "NO")
BALANCE = {"SH": "FC_OTH_HH_E_SH", "WH": "FC_OTH_HH_E_WH", "CO": "FC_OTH_HH_E_CK"}
SIEC = {"Gas": ("G3000",), "LPG": ("O4630",), "Biomass": ("R5110-5150_W6000RI",), "Solids": ("SFF_P1000_S2000",),
        "DistrHeat": ("H8000",), "Solar": ("RA410",), "Geo": ("RA200",)}
SHEET = {"SH": "TechHeat-RES.csv", "WH": "TechWaterHeat-RES.csv", "CO": "TechCook-RES.csv"}
DEMAND = {"SH": "SpHeat-I", "WH": "WatHeat", "CO": "Cook"}
PERIOD = {"< 1945": "1940", "1945-1969": "1957", "1970-1979": "1975", "1980-1989": "1985", "1990-1999": "1995",
          "2000-2008": "2004"}
DWELLING = {"Rdw_Flat": "FL", "Rdw_DetH": "DH", "Rdw_DetH-70": "DH-70", "Rdw_SDetH": "SD"}


def final(year: int = 2019, path: Path = EUROSTAT) -> pd.DataFrame:
    """(country, use) x siec -> PJ of final energy"""
    d = pd.read_parquet(path, columns=["nrg_bal", "siec", "geo", "time", "value"])
    d = d[d["geo"].isin(COUNTRIES) & (d["time"].astype(str) == str(year)) & d["nrg_bal"].isin(BALANCE.values())]
    d = d.assign(use=d["nrg_bal"].map({v: k for k, v in BALANCE.items()}))
    return d.pivot_table(index=["geo", "use"], columns="siec", values="value", aggfunc="sum").fillna(0.0) / 1000


def efficiencies(use: str) -> dict:
    """(country, system) -> the mean efficiency of the country's devices of the system (the sheet's EFF table)"""
    from datapipe.build import heaters as H
    name, _, regex, system, _, _ = next(e for e in H.END_USES if e[1] == use)
    rows = list(csv.reader(open(RSD / name, newline="", encoding="utf-8")))
    t = H._tables(rows, regex)
    he, eff = t["EFF"]
    hf, flo = t.get("PRC_ACTFLO", ([], {}))          # space heaters: heat = activity x ACTFLO (UK gas 0.9 x 0.755)
    out = {}
    for c in COUNTRIES:
        if c not in he:
            continue
        for p, r in eff.items():
            s = system[regex.match(p).group(2)]
            try:
                e = float(r[he.index(c)])
                if flo.get(p) is not None and c in hf and flo[p][hf.index(c)].strip():
                    e *= float(flo[p][hf.index(c)])
                out.setdefault((c, s), []).append(e)
            except (ValueError, IndexError):
                pass
    return {k: sum(v) / len(v) for k, v in out.items() if v}


def adjustment(c: str) -> float:
    """the country's weather adjustment of space heat (TechHeat-RES's Adj_*-SpHeat EFF: the demand R_ES-*-SpHeat-I is
    the heaters' heat times it; the UK's 2019 0.915): the mean over the dwelling types, 1 where none is given"""
    rows = list(csv.reader(open(RSD / "TechHeat-RES.csv", newline="", encoding="utf-8")))
    head, vals = None, []
    for r in rows:
        if "TechName" in r:
            head = r
        elif head is not None and len(r) > 2 and r[2].startswith("Adj_") and c in head:
            try:
                vals.append(float(r[head.index(c)]))
            except (ValueError, IndexError):
                pass
    return sum(vals) / len(vals) if vals else 1.0


def useful(year: int = 2019, use: str = "SH") -> dict:
    """(country, system) -> PJ of useful energy of the end use, from Eurostat's final energy and the model's
    efficiencies"""
    f, eff = final(year), efficiencies(use)
    out = {}
    for c in COUNTRIES:
        if (c, use) not in f.index:
            continue
        row = f.loc[(c, use)]
        get = lambda k: float(row.get(k, 0.0))
        for s, codes in SIEC.items():
            v = sum(get(k) for k in codes)
            if v > 0 and (c, s) in eff:
                out[(c, s)] = v * (1.0 if s in ("Solar", "Geo") else eff[(c, s)])
        oil = get("O4000") - get("O4630")
        if oil > 0 and (c, "Oil") in eff:
            out[(c, "Oil")] = oil * eff[(c, "Oil")]
        elc = get("E7000")
        if use == "SH":
            cop = eff.get((c, "AdvElc"), 2.5)
            hp = min(elc, get("RA600") / max(cop - 1.0, 0.1))
            if hp > 0:
                out[(c, "AdvElc")] = hp * cop
            if elc - hp > 0:
                out[(c, "ConvElc")] = (elc - hp) * eff.get((c, "ConvElc"), 1.0)
        elif elc > 0:
            out[(c, "Elc")] = elc * eff.get((c, "Elc"), 1.0)
    return out


def _stock(c: str) -> dict:
    """(dwelling code, period year) -> thousand dwellings: Dwelling_stock's first PASTI table"""
    rows = list(csv.reader(open(RSD / "Dwelling_stock.csv", newline="", encoding="utf-8")))
    hi = next(i for i, r in enumerate(rows) if "TechName" in r and c in r)
    head, out = rows[hi], {}
    for r in rows[hi + 1:]:
        if len(r) <= head.index(c) or r[3] not in DWELLING or r[2] not in PERIOD:
            if out and not any(x.strip() for x in r[:4]):
                break
            continue
        try:
            out[(DWELLING[r[3]], PERIOD[r[2]])] = out.get((DWELLING[r[3]], PERIOD[r[2]]), 0.0) + float(r[head.index(c)])
        except ValueError:
            pass
    return out


def _inputs(rows: list[list[str]]) -> tuple[list[str], list[tuple[int, str, str, str]]]:
    """All_Stock's INPUT table: its header and (row index, use, dwelling code, period year or '') of its rows"""
    hi = next(i for i, r in enumerate(rows) if "TechName" in r and "UK" in r)
    out = []
    for i, r in enumerate(rows[hi + 1:], start=hi + 1):
        if len(r) < 3 or r[0].startswith("\\I") or not r[1].startswith("R_ES-"):
            continue
        for use, tail in DEMAND.items():
            if r[1].endswith("-" + tail):
                # the dwelling process's own type (Rdw_DetH-70 takes R_ES-DH-WatHeat): mapped by commodity, the
                # detached houses' two rows each took both stocks, and the water heating and cooking were counted
                # twice there (the UK's and Norway's set 17-25 % low; section 89)
                dw = DWELLING.get(r[0].strip(), r[1][len("R_ES-"):-len(tail) - 1])
                out.append((i, use, dw, r[2].strip()))
    return rows[hi], out


def demand(rows: list[list[str]], c: str) -> dict:
    """use -> PJ of 2019 demand: the stock times the per-dwelling inputs"""
    head, idx = _inputs(rows)
    stock, out = _stock(c), {}
    for i, use, dw, year in idx:
        for (d, y), n in stock.items():
            if d == dw and (year == y or not year):
                try:
                    out[use] = out.get(use, 0.0) + n * float(rows[i][head.index(c)])
                except ValueError:
                    pass
    return out


def adjustment_by_type(c: str) -> dict:
    """the country's weather adjustment of space heat by dwelling type (Adj_FL-SpHeat... -> {'FL': ...})"""
    rows = list(csv.reader(open(RSD / "TechHeat-RES.csv", newline="", encoding="utf-8")))
    head, out = None, {}
    for r in rows:
        if "TechName" in r:
            head = r
        elif head is not None and len(r) > 2 and r[2].startswith("Adj_") and c in head:
            try:
                out[r[2][len("Adj_"):].split("-SpHeat")[0]] = float(r[head.index(c)])
            except (ValueError, IndexError):
                pass
    return out


def type_need(rows: list[list[str]], c: str, use: str) -> dict:
    """the heat the country's devices of each dwelling group must give in 2019 (PJ): the stock times the per-dwelling
    inputs, for space heat divided by the group's weather adjustment; water heating and cooking group the two
    detached types (Rdw_DetH-70 takes R_ES-DH-WatHeat and -Cook, served by the DH devices) (section 90)"""
    head, idx = _inputs(rows)
    stock = _stock(c)
    adj = adjustment_by_type(c) if use == "SH" else {}
    out = {}
    for i, u, dw, year in idx:
        if u != use:
            continue
        group = dw if use == "SH" else ("DH" if dw in ("DH", "DH-70") else dw)
        for (d, y), n in stock.items():
            if d == dw and (year == y or not year):
                try:
                    out[group] = out.get(group, 0.0) + n * float(rows[i][head.index(c)]) / adj.get(group, 1.0)
                except (ValueError, ZeroDivisionError):
                    pass
    return out


def scale_demand(rows: list[list[str]], target: dict) -> tuple[list[list[str]], dict]:
    """All_Stock with the per-dwelling inputs of (country, use) in `target` scaled to it; (country, use) -> factor"""
    out = [list(r) for r in rows]
    head, idx = _inputs(out)
    factors = {}
    for c in COUNTRIES:
        now = demand(out, c)
        for use in DEMAND:
            t = target.get((c, use))
            if not t or not now.get(use):
                continue
            k = t / now[use]
            if abs(k - 1) > 1e-9:
                for i, u, _, _ in idx:
                    if u == use and out[i][head.index(c)].strip():
                        out[i][head.index(c)] = repr(float(out[i][head.index(c)]) * k)
                factors[(c, use)] = k
    return out, factors


APPLIANCE = "TechELC-RES.csv"


def appliance_tables(rows: list[list[str]]) -> tuple[list[str], dict, list[str], dict, dict]:
    """TechELC-RES: the DEMAND table's header and rows by demand (RLIG...), and for each appliance its Stock row and its
    INPUT row (electricity per unit of service), with their headers"""
    demand, stock, inp, tag = {}, {}, {}, None
    dhead = shead = None
    for i, r in enumerate(rows):
        t = next((c.split(":")[1].strip() for c in r if c.strip().startswith("~FI_T")), None)
        if t:
            tag, head = t, rows[i + 1]
            if tag == "DEMAND":
                dhead = head
            elif tag in ("Stock", "INPUT"):
                shead = head
            continue
        if tag == "DEMAND" and len(r) > 4 and r[4].strip() and r[4].strip() != "CommName":
            demand[r[4].strip()] = r
        elif tag in ("Stock", "INPUT") and len(r) > 2 and r[2].strip().endswith("ELC00"):
            (stock if tag == "Stock" else inp).setdefault(r[2].strip()[:-5], r)
    return dhead, demand, shead, stock, inp


def appliance_electricity(rows: list[list[str]], c: str) -> float:
    """PJ of electricity of the country's lighting and appliances in 2019: demand x input per unit"""
    dhead, demand, shead, _, inp = appliance_tables(rows)
    total = 0.0
    for d, r in demand.items():
        try:
            total += float(r[dhead.index(c)]) * float(inp[d][shead.index(c)])
        except (KeyError, ValueError, IndexError):
            pass
    return total


APPLIANCE_MAP = {"RLIG": ("LI",), "RREF": ("RF",), "RCWA": ("WM",), "RDWA": ("DW",), "RCDR": ("DR",),
                 "ROEL": ("TV", "IT", "OA")}


def jrc_appliances(year: int = 2019, path: Path = ROOT / "data" / "sources" / "jrc_idees" / "residential.parquet") -> dict:
    """(country, demand) -> PJ of electricity of each appliance in JRC-IDEES 2023 (FEC.ktoe.<c>.Res.HH.Appl.<XX>;
    the model's other electric uses ROEL take TV, IT and the other appliances)"""
    d = pd.read_parquet(path, columns=["country", "code", "year", "value"])
    d = d[(d["year"] == year) & d["code"].str.match(r"^FEC\.ktoe\.[A-Z]{2}\.Res\.HH\.Appl\.[A-Z]{2}$")]
    d = d.drop_duplicates(subset=["code"])
    part = {(c.split(".")[2], c.split(".")[-1]): v * 0.041868 for c, v in zip(d["code"], d["value"])}
    return {(c, dem): sum(part.get((c, x), 0.0) for x in xs) for c in {c for c, _ in part} - {"EU"}
            for dem, xs in APPLIANCE_MAP.items()}


def appliance_targets(rows: list[list[str]], year: int = 2019) -> dict:
    """(country, demand) -> PJ of electricity: JRC-IDEES's appliances for the EU-27; for the UK and Norway
    Eurostat's lighting and appliances at the template's split"""
    out = jrc_appliances(year)
    dhead, demand, shead, _, inp = appliance_tables(rows)
    for c, total in lighting_and_appliances(year).items():
        now = {d: float(r[dhead.index(c)]) * float(inp[d][shead.index(c)]) for d, r in demand.items()
               if d in inp and r[dhead.index(c)].strip() and inp[d][shead.index(c)].strip()}
        s = sum(now.values())
        out.update({(c, d): total * v / s for d, v in now.items()} if s else {})
    return out


def scale_appliances(rows: list[list[str]], target: dict) -> tuple[list[list[str]], dict]:
    """TechELC-RES with each (country, appliance)'s 2019 demand and stock scaled so that its electricity (demand x
    input per unit) is `target`'s (PJ); (country, appliance) -> factor (section 86; every country since section 91:
    the template's appliances gave 0.70 x JRC-IDEES's electricity in Hungary, 1.21 x in France)"""
    out = [list(r) for r in rows]
    dhead, demand, shead, stock, inp = appliance_tables(out)
    factors = {}
    for (c, d), tgt in target.items():
        r = demand.get(d)
        if r is None or c not in dhead or d not in inp or not r[dhead.index(c)].strip():
            continue
        try:
            now = float(r[dhead.index(c)]) * float(inp[d][shead.index(c)])
        except ValueError:
            continue
        if now <= 0 or tgt <= 0 or abs(tgt / now - 1) < 1e-6:
            continue
        k = tgt / now
        for row, head in ((r, dhead), (stock.get(d), shead)):
            if row is not None and c in head and row[head.index(c)].strip():
                row[head.index(c)] = repr(float(row[head.index(c)]) * k)
        factors[(c, d)] = k
    return out, factors


def lighting_and_appliances(year: int = 2019, path: Path = EUROSTAT) -> dict:
    """country -> PJ of the households' electricity for lighting and appliances (nrg_d_hhq FC_OTH_HH_E_LE)"""
    d = pd.read_parquet(path, columns=["nrg_bal", "siec", "geo", "time", "value"])
    d = d[d["geo"].isin(COUNTRIES) & (d["time"].astype(str) == str(year)) & (d["nrg_bal"] == "FC_OTH_HH_E_LE")
          & (d["siec"] == "E7000")]
    return (d.groupby("geo")["value"].sum() / 1000).to_dict()


def write_v5(year: int = 2019) -> dict:
    # the demand is the heaters' useful heat times the weather adjustment (space heat): at the adjustment's 0.915 the
    # UK's heaters, at 1.05 x Eurostat's useful heat, fell 26 PJ short of a demand set at the useful heat (section 85)
    target = {(c, use): sum(v for (cc, _), v in useful(year, use).items() if cc == c) * (adjustment(c) if use == "SH" else 1.0)
              for c in COUNTRIES for use in DEMAND}
    path = RSD / "All_Stock.csv"
    out, factors = scale_demand(list(csv.reader(open(path, newline="", encoding="utf-8"))), target)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh).writerows(out)
    print("All_Stock.csv: the UK's and Norway's per-dwelling inputs on Eurostat's end uses: "
          + ", ".join(f"{c} {u} x{k:.3f}" for (c, u), k in factors.items()))
    # their lighting and appliances (Norway's 61 PJ of electricity against Eurostat's 35, the UK's 238 against 278)
    path = RSD / APPLIANCE
    rows = list(csv.reader(open(path, newline="", encoding="utf-8")))
    out, af = scale_appliances(rows, appliance_targets(rows, year))
    with open(path, "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh).writerows(out)
    print(f"{APPLIANCE}: {len(af)} appliances on JRC-IDEES (EU-27) and Eurostat (UK, Norway)")
    factors.update(af)
    return factors


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    if a.write:
        write_v5()
        return
    rows = list(csv.reader(open(RSD / "All_Stock.csv", newline="", encoding="utf-8")))
    for c in COUNTRIES:
        for use in DEMAND:
            u = {s: round(v, 1) for (cc, s), v in useful(2019, use).items() if cc == c}
            print(c, use, "model", round(demand(rows, c).get(use, 0), 1), "Eurostat useful", round(sum(u.values()), 1), u)


if __name__ == "__main__":
    sys.exit(main())
