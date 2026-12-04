"""VT_EUReg_COM (docs/data/phase1.md section 6): the tertiary template recalculated by its own formulas
(datapipe.build.evaluate) after its JRC-IDEES 2015 inputs (2010 values) are overwritten with JRC-IDEES 2023's for the
base year, for the EU-27 (the others keep the template's values until their sources are in):

- sheet "IDEES": final (rows 4-32, ktoe) and useful energy (rows 38-64) of the thermal uses by end use and fuel,
  the countries in rows 2 and 36; codes <FEC|TES>.ktoe.<country>.Ser.Bld.Thermal.<SH|SC|HW|CA>.<system>.<fuel>, the
  2015 fuels mapping to systems in FUEL (gas: the gas boilers and gas heat pumps; space heating's electricity:
  advanced, conventional and circulation);
- sheet "IDEES(ELC)": specific electricity uses (rows 4-10, ktoe) and the appliance stocks (rows 31-36), codes
  FEC.ktoe.<country>.Ser.SEU.<BL|BT|IT|CR|SL|VE> and NUM.<unit>.<country>.Ser.SEU.<...>. Building lighting's stock
  was serviced floor area in 2015 (million m2) and is a number of lamps in 2023: the floor area
  (SurfaceArea.ksqm.<country>.Ser.Bld) stands for it (AT: 157.9 million m2 serviced in 2010, 163.2 floor area in 2019).

JRC-IDEES 2023's services are reconciled with Eurostat's current balance first (`reconciled`, docs/data/phase1.md
section 94): per country and carrier (oil with the liquid biofuels, gas, bioenergy, heat, coal, electricity; the gate's
products of FC_OTH_CP_E, datapipe.validate.CARRIERS, section 97), the systems' final and useful energy are scaled together by Eurostat over
JRC-IDEES, so the efficiencies stay and the useful demand follows (Romania's oil: 12.5 PJ in JRC-IDEES, 4.5 in
Eurostat; France's 2.3 x). A carrier JRC-IDEES does not have (below 0.01 PJ) is left as it is.

    .venv/bin/python -m datapipe.build.com [--year 2019] [--write]
"""
import argparse
import sys
from pathlib import Path

import openpyxl
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
BOOK = ROOT / "veda-model" / "VT_EUReg_COM_V2p0.xlsx"
IDEES, ELC = "IDEES", "IDEES(ELC)"
END_USE = {"catering": "CA", "cooling": "SC", "hot water": "HW", "space heating": "SH"}
FUEL = {"biomass and wastes": ["Biomass"], "derived heat": ["DistrHeat"], "gdo and other liquids": ["Oil"],
        "geothermal energy": ["Geo"], "lpg": ["LPG"], "solar": ["TotalSolar", "Solar"], "solids": ["Solids"],
        "gas": ["Gas", "GasTH", "GasHP"], "gases": ["Gas", "GasTH", "GasHP"],
        "electricity": ["Elc", "AC", "AdvElc", "ConvElc", "TotalCirculation"]}
APPLIANCE = {"building lighting": "BL", "building technologies": "BT", "ict and multimedia": "IT",
             "refrigeration": "CR", "street lighting": "SL", "ventilation etc.": "VE"}


def index_2023(year: int, path: Path = ROOT / "data" / "sources" / "jrc_idees" / "tertiary.parquet") -> dict:
    """(kind, country, end use, system) -> ktoe (kind FEC or TES; end use "ALL" for the thermal total, system None for
    an end use's total); ("SEU", country, appliance or "ALL") -> ktoe; ("STOCK", country, appliance) -> stock;
    ("TOTAL", country) -> the tertiary sector's final energy"""
    d = pd.read_parquet(path, columns=["country", "sheet", "code", "year", "value"])
    d = d[(d["year"] == year) & (d["country"].str.len() == 2) & d["code"].notna()]
    out, deep = {}, {}
    for sheet, code, c, v in zip(d["sheet"], d["code"], d["country"], d["value"]):
        p = code.split(".")
        if sheet in ("SER_hh_fec", "SER_hh_tes") and p[0] in ("FEC", "TES") and p[3:6] == ["Ser", "Bld", "Thermal"]:
            if len(p) == 6:
                out[(p[0], c, "ALL", None)] = v
            elif len(p) == 7:
                out[(p[0], c, p[6], None)] = v
            elif len(p) == 8:
                out[(p[0], c, p[6], p[7])] = v
            else:                                       # a system's fuels: summed unless the system has a total
                deep[(p[0], c, p[6], p[7])] = deep.get((p[0], c, p[6], p[7]), 0.0) + v
        elif sheet == "SER_se-appl" and p[:2] == ["FEC", "ktoe"] and p[3:5] == ["Ser", "SEU"]:
            out[("SEU", c, p[5] if len(p) > 5 else "ALL")] = v
        elif sheet == "SER_se-appl" and p[0] == "NUM" and p[1] in ("k", "Msqm") and p[3:5] == ["Ser", "SEU"] and len(p) == 6:
            out[("STOCK", c, p[5])] = v                   # thousand units or million m2 (not the penetration rates)
        elif sheet == "SER_summary" and code == f"SurfaceArea.ksqm.{c}.Ser.Bld":
            out[("AREA", c)] = v
        elif sheet == "SER_summary" and code == f"FEC.ktoe.{c}.Ser":
            out[("TOTAL", c)] = v
    for k, v in deep.items():
        out.setdefault(k, v)
    for c in {k[1] for k in out if k[0] == "AREA"}:     # building lighting: serviced area = floor area (million m2)
        out[("STOCK", c, "BL")] = out[("AREA", c)] / 1000
    return out


EUROSTAT = ROOT / "data" / "sources" / "eurostat" / "nrg_bal_c.parquet"
KTOE_PJ = 0.041868
SYSTEMS = {"Oil products": ["Oil", "LPG"], "Natural gas": ["Gas", "GasTH", "GasHP"], "Bioenergy": ["Biomass"],
           "Heat": ["DistrHeat"], "Coal": ["Solids"],
           "Electricity": ["Elc", "AC", "AdvElc", "ConvElc", "TotalCirculation"]}
THERMAL = ("SH", "SC", "HW", "CA")
MIN_PJ = 0.01


def products(carrier: str) -> list[str]:
    """Eurostat's products of a carrier's systems: the gate's (datapipe.validate.CARRIERS), the liquid biofuels with
    the oil products (the model blends them into the oil its oil devices burn), not with the biomass boilers'
    bioenergy (section 97: Sweden's services' 2.2 PJ of biodiesel went to biomass boilers the corridor then capped)"""
    from datapipe.validate import CARRIERS, LIQUID_BIO
    if carrier == "Oil products":
        return CARRIERS[carrier] + LIQUID_BIO
    if carrier == "Bioenergy":
        return [x for x in CARRIERS[carrier] if x not in LIQUID_BIO]
    return CARRIERS[carrier]


def eurostat(year: int, path: Path = EUROSTAT) -> dict:
    """(country, carrier) -> PJ of the services' final consumption (FC_OTH_CP_E), in `products`"""
    d = pd.read_parquet(path, columns=["nrg_bal", "siec", "geo", "time", "value"])
    d = d[(d["nrg_bal"] == "FC_OTH_CP_E") & (d["time"].astype(int) == year)]
    out = {}
    for carrier in SYSTEMS:
        s = d[d["siec"].isin(products(carrier))].groupby("geo")["value"].sum() / 1000
        out.update({(c, carrier): float(v) for c, v in s.items()})
    return out


def reconciled(ix: dict, year: int) -> tuple[dict, dict]:
    """(the index with each country's services carriers at Eurostat's final energy: FEC and TES of the carrier's
    systems, and for electricity the specific uses, times Eurostat / JRC-IDEES, the totals moved by the same amounts;
    {(country, carrier): factor})"""
    e = eurostat(year)
    out, factors = dict(ix), {}
    for c in sorted({k[1] for k in ix if k[0] == "TOTAL"}):
        for carrier, systems in SYSTEMS.items():
            keys = [("FEC", c, u, s) for u in THERMAL for s in systems if ("FEC", c, u, s) in ix]
            seu = [k for k in ix if k[0] == "SEU" and k[1] == c] if carrier == "Electricity" else []
            jrc = (sum(ix[k] for k in keys) + ix.get(("SEU", c, "ALL"), 0.0) * bool(seu)) * KTOE_PJ
            if (c, carrier) not in e or jrc < MIN_PJ:
                continue
            f = e[(c, carrier)] / jrc
            if abs(f - 1) < 1e-9:
                continue
            factors[(c, carrier)] = f
            for kind in ("FEC", "TES"):
                for u in THERMAL:
                    for s in systems:
                        if (kind, c, u, s) in ix:
                            d = ix[(kind, c, u, s)] * (f - 1)
                            out[(kind, c, u, s)] += d
                            for total in ((kind, c, u, None), (kind, c, "ALL", None)) + ((("TOTAL", c),) if kind == "FEC" else ()):
                                if total in out:
                                    out[total] += d
            for k in seu:
                out[k] = ix[k] * f
            if seu and ("TOTAL", c) in out:
                out[("TOTAL", c)] += ix.get(("SEU", c, "ALL"), 0.0) * (f - 1)
    return out, factors


def index(year: int) -> dict:
    """index_2023 reconciled with Eurostat"""
    return reconciled(index_2023(year), year)[0]

def _thermal(ix: dict, kind: str, c: str, end_use: str, fuel: str) -> float | None:
    """an end use's consumption of a 2015 fuel: the sum of its systems in 2023; 0 where the end use is reported
    without that fuel"""
    if (kind, c, end_use, None) not in ix:
        return None
    return sum(ix.get((kind, c, end_use, s), 0.0) for s in FUEL[fuel])


def overrides(year: int = 2019) -> dict:
    """{(sheet, cell): value} of the template's JRC-IDEES input cells (numbers, not formulas), for the countries
    JRC-IDEES 2023 has (reconciled with Eurostat)"""
    ix = index(year)
    have = {k[1] for k in ix}
    wb = openpyxl.load_workbook(BOOK, data_only=False)
    out = {}

    def put(ws, r, j, v):
        cell = ws.cell(r, j)
        if v is None or (isinstance(cell.value, str) and cell.value.startswith("=")):
            return
        out[(ws.title, cell.coordinate)] = v

    ws = wb[IDEES]
    for kind, header, rows in (("FEC", 2, range(4, 33)), ("TES", 36, range(38, 65))):
        cols = {ws.cell(header, j).value: j for j in range(5, ws.max_column + 1) if ws.cell(header, j).value in have}
        end_use = None
        for r in rows:
            a, b, f = (str(ws.cell(r, k).value or "").strip().lower() for k in (1, 2, 3))
            for c, j in cols.items():
                if a.startswith(("energy consumption of thermal", "total energy service")):
                    v = ix.get((kind, c, "ALL", None))
                elif a.startswith("specific electricity"):
                    v = ix.get(("SEU", c, "ALL"))
                elif a.startswith("total energy consumption"):
                    v = ix.get(("TOTAL", c))
                elif b in END_USE:
                    v = ix.get((kind, c, END_USE[b], None))
                elif f in FUEL and end_use:
                    v = _thermal(ix, kind, c, end_use, f)
                else:
                    v = None
                put(ws, r, j, v)
            if b in END_USE:
                end_use = END_USE[b]
            elif a:
                end_use = None
    ws = wb[ELC]
    for header, rows, kind in ((2, range(4, 11), "SEU"), (29, range(31, 37), "STOCK")):
        cols = {ws.cell(header, j).value: j for j in range(4, ws.max_column + 1) if ws.cell(header, j).value in have}
        for r in rows:
            label = str(ws.cell(r, 2).value or "").strip().lower().split(" (")[0]
            app = "ALL" if not label and kind == "SEU" else APPLIANCE.get(label)
            if app is None:
                continue
            for c, j in cols.items():
                put(ws, r, j, ix.get((kind, c, app)))
    return out


def write_v5(year: int = 2019) -> Path:
    from datapipe.build import evaluate
    values, failed = evaluate.recompute(BOOK, overrides(year))
    values = evaluate.eu_only(BOOK, values)          # the other countries keep their published values
    evaluate.write_sheets(BOOK.name, values)
    print(f"{len(values):,} cells recomputed, {len(failed)} kept as stored")
    return ROOT / "model" / "v5" / BOOK.stem


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--year", type=int, default=2019)
    p.add_argument("--write", action="store_true")
    a = p.parse_args(argv)
    if a.write:
        print(f"-> {write_v5(a.year)}")
        return
    o = overrides(a.year)
    by_sheet = pd.Series([s for s, _ in o]).value_counts()
    print(f"{len(o)} input cells from JRC-IDEES 2023 ({a.year}): {by_sheet.to_dict()}")
    for k in list(o)[:12]:
        print("  ", k, round(o[k], 3))


if __name__ == "__main__":
    sys.exit(main())
