"""VT_EUReg_TRA (docs/data/phase1.md section 7): road transport, rail, aviation, navigation and maritime bunkers: the base-year vehicle stocks, mileages, efficiencies,
occupancies and demands from JRC-IDEES 2023 (TrRoad_act, TrRoad_ene), EU-27; the other countries keep the
template's values (TRACCS/TREMOVE, 2010).

JRC-IDEES gives each vehicle type by powertrain (cars, buses, light commercial vehicles: gasoline, diesel, LPG,
natural gas, plug-in hybrid, battery electric; heavy goods vehicles: diesel; powered two-wheelers: gasoline): stock,
vehicle-km, passenger- or tonne-km and energy (incl. blended biofuels). The template splits them further: cars in
four size classes (Exe, Lom, Sma, Upm), buses in coaches and urban buses, two-wheelers in mopeds and motorcycles. A
type-fuel total is spread over its classes with the country's 2010 template values: stock shares, mileages and
efficiencies relative to the class average (the EU average where the country had none), scaled so that the classes
add up to the 2019 stock, vehicle-km and energy exactly. Plug-in hybrids go with gasoline cars (their electricity,
0.03 % of road energy in 2019, with them). Battery-electric cars, buses and vans get base-year processes of their own
(TRA_Car_Bev, TRA_Bus_Bev_Urb, TRA_Lcv_Bev: TRAELC in), which the template did not have. Flexi-fuel and "other" cars,
gasoline heavy trucks: none in JRC-IDEES (stock 0).

Rail, aviation, inland and coastal navigation and maritime bunkers (TrRail, TrAvia, TrNavi, MBunk): efficiencies
(billion pkm or tkm per PJ), demands, electric shares of rail (FLO_MARK), navigation's fuel inputs per tkm, bunkers'
fuel shares, from activity and energy. The template had aviation freight's intra- and extra-EU swapped (its
"Extra-EU" process carried the intra-EU tonne-km and efficiency): mapped by their names here. Navigation's and
bunkers' biofuels go with diesel; JRC-IDEES 2023 has no gasoline in navigation.

Units, as the template's: stock in thousand vehicles (capacity), mileage in thousand km per vehicle (AF: activity in
million vehicle-km), efficiency in million vehicle-km per TJ (EFF), occupancy or load in passenger- or tonne-km per
vehicle-km (ACTFLO), demand in billion passenger- or tonne-km.

    .venv/bin/python -m datapipe.build.tra [--year 2019] [--check 2010] [--write]
"""
import argparse
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
TEMPLATE = ROOT / "model" / "veda" / "VT_EUReg_TRA_V2p0"
SOURCE = ROOT / "data" / "sources" / "jrc_idees" / "transport.parquet"
KTOE_TJ = 41.868
# (mode, JRC-IDEES prefix after Tr.Road.) and the template's fuel codes -> JRC-IDEES powertrains (summed)
MODES = {"Car": "Passenger.Car", "Bus": "Passenger.Bus", "Lcv": "Freight.LCV", "Hdt": "Freight.HGV_All",
         "P2W": "Passenger.P2W"}
FUELS = {"Gas": ["ICE.Gasoline", "PHEV.Gasoline"], "Dis": ["ICE.Diesel"], "Lpg": ["ICE.LPG"], "Cng": ["ICE.NGas"],
         "Bev": ["BEV"]}
DEMAND = {"TCar": ["Car"], "TBus": ["Bus"], "TLCV": ["Lcv"], "THDT": ["Hdt"], "TMop": ["Mop"], "TMot": ["Mot"]}
NEW = {"TRA_Car_Bev": ("TCar", "Road Transport Cars Battery electric"),
       "TRA_Bus_Bev_Urb": ("TBus", "Road Transport Buses Battery electric"),
       "TRA_Lcv_Bev": ("TLCV", "Road Transport LCVs Battery electric")}
TABLES = {"stock": ("000Veh.csv", "~FI_T: Stock"), "actflo": ("Occupancy.csv", "~FI_T: ACTFLO"),
          "eff": ("mvkmPerTJ.csv", "~FI_T: EFF"), "af": ("kmPerVeh.csv", "~FI_T: AF")}


def idees(year: int, path: Path = SOURCE) -> pd.DataFrame:
    """(country, mode, fuel) -> stock (vehicles), vkm (million), act (million pkm or tkm), TJ"""
    d = pd.read_parquet(path, columns=["country", "sheet", "code", "year", "value"])
    d = d[(d["year"] == year) & d["sheet"].isin(["TrRoad_act", "TrRoad_ene"]) & d["code"].notna()
          & (d["country"].str.len() == 2)]                                  # not the EU aggregate
    v = dict(zip(d["code"], d["value"]))
    rows = []
    for c in sorted(d["country"].unique()):
        for mode, prefix in MODES.items():
            unit = "Mtkm" if prefix.startswith("Freight") else "Mpkm"
            fuels = {"Dis": [""]} if mode == "Hdt" else {"Gas": [""]} if mode == "P2W" else FUELS
            for fuel, parts in fuels.items():
                def get(kind, unit_):
                    keys = [f"{kind}.{unit_}.{c}.Tr.Road.{prefix}" + (f".{p}" if p else "") for p in parts]
                    vals = [v.get(k) for k in keys]
                    return sum(x for x in vals if x is not None) if any(x is not None for x in vals) else None
                stock, vkm = get("Stock", "number"), get("VehicleKm", "Mkm")
                act, ktoe = get("Activity", unit), get("FEC", "ktoe")
                if stock is None:
                    continue
                rows.append({"country": c, "mode": mode, "fuel": fuel, "stock": stock, "vkm": vkm or 0.0,
                             "act": act or 0.0, "TJ": (ktoe or 0.0) * KTOE_TJ})
    return pd.DataFrame(rows).set_index(["country", "mode", "fuel"])


def template_values() -> dict:
    """{kind: {process: {country: value}}} of the template's stock, ACTFLO, EFF and AF tables (both blocks)"""
    from datapipe.build import vedatable
    out = {}
    for kind, (f, tag) in TABLES.items():
        out[kind] = {}
        for nth in (0, 1):
            t = vedatable.read(TEMPLATE / f, tag, nth)
            for _, r in t.iterrows():
                name = str(r["TechName"]).strip()
                if not name.startswith("TRA_"):
                    continue
                vals = {}
                for col in t.columns:
                    if len(col) == 2 and col.isupper():
                        try:
                            vals[col] = float(r[col])
                        except (TypeError, ValueError):
                            pass
                out[kind].setdefault(name, {}).update(vals)
    return out


def _classes(mode: str, fuel: str) -> list[str]:
    """the template's processes of a JRC-IDEES (mode, fuel)"""
    if mode == "Car":
        if fuel == "Bev":
            return ["TRA_Car_Bev"]
        return [f"TRA_Car_{fuel}_{s}" for s in ("Exe", "Lom", "Sma", "Upm")]
    if mode == "Bus":
        return ["TRA_Bus_Bev_Urb"] if fuel == "Bev" else [f"TRA_Bus_{fuel}_{s}" for s in ("Coa", "Urb")]
    if mode == "Lcv":
        return [f"TRA_Lcv_{fuel}"]
    if mode == "Hdt":
        return ["TRA_Hdt_Dis"]
    return ["TRA_Mop_Gas", "TRA_Mot_Gas"]


def _normalised(share: pd.Series, af: pd.Series, eff: pd.Series) -> pd.DataFrame:
    """shares summing to 1, mileages with a stock-weighted mean of 1, efficiencies with a vkm-weighted harmonic mean
    of 1: the classes then add up to the type-fuel's stock, vehicle-km and energy"""
    share = share / share.sum()
    af = af / (share * af).sum()
    vkm = share * af
    eff = eff / (vkm.sum() / (vkm / eff).sum())
    return pd.DataFrame({"share": share, "af": af, "eff": eff})


def _profile(tv: dict, names: list[str], c: str, countries: list[str]) -> pd.DataFrame:
    """per class: 2010 stock share, mileage and efficiency relative to the class average, of country c (or the
    mean of the other countries' profiles where c has no stock in these classes)"""
    def one(cc):
        s = pd.Series({n: tv["stock"].get(n, {}).get(cc, 0.0) for n in names}).fillna(0.0)
        af = pd.Series({n: tv["af"].get(n, {}).get(cc) for n in names}, dtype=float)
        eff = pd.Series({n: tv["eff"].get(n, {}).get(cc) for n in names}, dtype=float)
        if s.sum() <= 0 or af[s > 0].isna().any() or eff[s > 0].isna().any() or (eff[s > 0] <= 0).any():
            return None
        return _normalised(s, af.fillna(af[s > 0].mean()), eff.fillna(eff[s > 0].mean()))
    p = one(c)
    if p is not None:
        return p
    others = [o for o in (one(cc) for cc in countries if cc != c) if o is not None]
    if not others:
        n = len(names)
        return _normalised(pd.Series(1.0, index=names), pd.Series(1.0, index=names), pd.Series(1.0, index=names))
    mean = sum(others) / len(others)
    return _normalised(mean["share"], mean["af"], mean["eff"])


def build(year: int) -> dict:
    """{kind: {process: {country: value}}} for stock, af, eff, actflo, and {"demand": {commodity: {country: value}}}"""
    data = idees(year)
    tv = template_values()
    countries = sorted(data.index.get_level_values("country").unique())
    tcountries = sorted({c for v in tv["stock"].values() for c in v})
    out = {k: {} for k in ("stock", "af", "eff", "actflo", "demand")}

    def put(kind, name, c, value):
        out[kind].setdefault(name, {})[c] = value

    for (c, mode, fuel), r in data.iterrows():
        names = _classes(mode, fuel)
        prof = _profile(tv, names, c, tcountries)
        stock = r["stock"] / 1000                                           # thousand vehicles
        # no ratio where JRC-IDEES has the vehicles but not the activity (BG's CNG vans: vehicle-km, no tonne-km):
        # a zero ACTFLO is a fatal error in TIMES, a zero AF makes the stock useless; the template's value stays
        af = r["vkm"] * 1000 / r["stock"] if r["stock"] > 0 and r["vkm"] > 0 else None   # thousand km per vehicle
        occ = r["act"] / r["vkm"] if r["vkm"] > 0 and r["act"] > 0 else None
        for n in names:
            put("stock", n, c, stock * prof.at[n, "share"])
            put("af", n, c, af * prof.at[n, "af"] if af else None)
            put("actflo", n, c, occ)
        if r["TJ"] > 0 and r["vkm"] > 0:
            eff = r["vkm"] / r["TJ"]                                          # million vkm per TJ
            for n in names:
                put("eff", n, c, eff * prof.at[n, "eff"])
        else:
            for n in names:
                put("eff", n, c, None)
        dem = r["act"] / 1000
        if mode == "P2W":
            vkm = prof["share"] * prof["af"]
            for n, com in (("TRA_Mop_Gas", "TMop"), ("TRA_Mot_Gas", "TMot")):
                out["demand"].setdefault(com, {})[c] = out["demand"].get(com, {}).get(c, 0.0) + dem * vkm[n] / vkm.sum()
        else:
            com = {"Car": "TCar", "Bus": "TBus", "Lcv": "TLCV", "Hdt": "THDT"}[mode]
            out["demand"].setdefault(com, {})[c] = out["demand"].get(com, {}).get(c, 0.0) + dem
    # what JRC-IDEES does not have: flexi-fuel and "other" cars, gasoline heavy trucks
    for c in countries:
        for n in [f"TRA_Car_{f}_{s}" for f in ("Fle_Fue", "Oth") for s in ("Exe", "Lom", "Sma", "Upm")] + ["TRA_Hdt_Gas"]:
            put("stock", n, c, 0.0)
    return out


def check(year: int = 2010) -> pd.DataFrame:
    """JRC-IDEES 2023's values of `year` against the template's (stock-weighted by mode and fuel group), per country"""
    b, tv = build(year), template_values()
    rows = []
    for kind in ("stock", "af", "eff", "actflo"):
        for n, vals in b[kind].items():
            for c, v in vals.items():
                old = tv[kind].get(n, {}).get(c)
                if v is not None and old is not None and old != 0 and not n.startswith(("TRA_Car_Fle", "TRA_Car_Oth")):
                    rows.append({"kind": kind, "process": n, "country": c, "template": old, "idees": v})
    return pd.DataFrame(rows)


def _other_modes(year: int, path: Path = SOURCE) -> list:
    """[(file, tag, nth, key column(s), {key: {country: value}})] for rail, aviation, navigation and bunkers"""
    d = pd.read_parquet(path, columns=["country", "code", "year", "value"])
    d = d[(d["year"] == year) & d["code"].notna() & (d["country"].str.len() == 2)]
    v = dict(zip(d["code"], d["value"]))
    countries = sorted(d["country"].unique())
    PJ = KTOE_TJ / 1000

    def g(code):
        return v.get(code)

    def ratio(num, den):
        return num / den if num is not None and den else None

    rail_eff, rail_dem, rail_mark = {}, {}, {}
    avia_eff, avia_dem, nav_in, nav_dem, bunk_ceff, bunk_share, bunk_dem = {}, {}, {}, {}, {}, {}, {}
    rail = {"TRA_Rai_Frt-Dsl": ("Mtkm", "Freight.Diesel"), "TRA_Rai_Frt-Elc": ("Mtkm", "Freight.Elc"),
            "TRA_Rai_Pas_Conv-Dsl": ("Mpkm", "Passenger.CPT.Diesel"), "TRA_Rai_Pas_Conv-Elc": ("Mpkm", "Passenger.CPT.Elc"),
            "TRA_Rai_Pas_Hspd": ("Mpkm", "Passenger.HST"), "TRA_Rai_Pas_Metro": ("Mpkm", "Passenger.MTU")}
    rail_demand = {"TRai_Frt": ("Mtkm", "Freight"), "TRai_Pas_Conv": ("Mpkm", "Passenger.CPT"),
                   "TRai_Pas_Hspd": ("Mpkm", "Passenger.HST"), "TRai_Pas_Metro": ("Mpkm", "Passenger.MTU")}
    avia = {"TRA_Avi_Frt_Extra-EU": ("Mtkm", "Freight", ["ExtraEEAwCHUK"]),
            "TRA_Avi_Frt_Intra-EU": ("Mtkm", "Freight", ["Domestic", "IntraEEAwCHUK"]),
            "TRA_Avi_Pas_Dom": ("Mpkm", "Passenger", ["Domestic"]),
            "TRA_Avi_Pas_Extra-EU": ("Mpkm", "Passenger", ["ExtraEEAwCHUK"]),
            "TRA_Avi_Pas_Intra-EU": ("Mpkm", "Passenger", ["IntraEEAwCHUK"])}
    for c in countries:
        for name, (unit, part) in rail.items():
            act = g(f"Activity.{unit}.{c}.Tr.Rail.{part}")
            ene = g(f"FEC.ktoe.{c}.Tr.Rail.{part}")
            rail_eff.setdefault(name, {})[c] = ratio(act / 1000 if act is not None else None, ene * PJ if ene else None)
        for com, (unit, part) in rail_demand.items():
            act = g(f"Activity.{unit}.{c}.Tr.Rail.{part}")
            rail_dem.setdefault(com, {})[c] = act / 1000 if act is not None else None
        for name, total, part in (("TRA_Rai_Frt-Elc", "Mtkm.{c}.Tr.Rail.Freight", "Mtkm.{c}.Tr.Rail.Freight.Elc"),
                                  ("TRA_Rai_Pas_Conv-Elc", "Mpkm.{c}.Tr.Rail.Passenger.CPT",
                                   "Mpkm.{c}.Tr.Rail.Passenger.CPT.Elc")):
            rail_mark.setdefault(name, {})[c] = ratio(g("Activity." + part.format(c=c)), g("Activity." + total.format(c=c)))
        for name, (unit, kind, parts) in avia.items():
            act = sum(g(f"Activity.{unit}.{c}.Tr.Avia.{kind}.{p}") or 0.0 for p in parts)
            ene = sum(g(f"FEC.ktoe.{c}.Tr.Avia.{kind}.{p}") or 0.0 for p in parts)
            avia_eff.setdefault(name, {})[c] = ratio(act / 1000, ene * PJ) if act > 0 else None
            avia_dem.setdefault("T" + name[4:].replace("Avi_", "Avi_"), {})[c] = act / 1000
        tkm = g(f"Activity.Mtkm.{c}.Tr.DNavi.Freight")
        fuels = {f: sum(g(f"FEC.ktoe.{c}.ES.Tr.DNavi.{s}.{f}") or 0.0 for s in ("DCS", "IWW"))
                 for f in ("Diesel", "RFO_Other", "LiqBio", "NG", "Biogas")}
        if tkm:
            nav_in.setdefault("TRAGSLSP95", {})[c] = 0.0
            nav_in.setdefault("TRADST", {})[c] = (fuels["Diesel"] + fuels["LiqBio"] + fuels["NG"] + fuels["Biogas"]) * PJ / (tkm / 1000)
            nav_in.setdefault("TRAHFO", {})[c] = fuels["RFO_Other"] * PJ / (tkm / 1000)
        nav_dem.setdefault("TNav", {})[c] = tkm / 1000 if tkm is not None else None
        btkm = g(f"Activity.Mtkm.{c}.MBunk.Freight")
        bf = {f: sum(g(f"FEC.ktoe.{c}.ES.MBunk.{s}.{f}") or 0.0 for s in ("IntraEEA", "ExtraEEA"))
              for f in ("Diesel", "RFO_Other", "LiqBio", "NG", "Biogas")}
        total = sum(bf.values())
        if btkm and total > 0:
            for com in ("TRADST", "TRAHFO", "TRALH2"):
                bunk_ceff.setdefault(com, {})[c] = (btkm / 1000) / (total * PJ)
            bunk_share.setdefault("TRADST", {})[c] = (total - bf["RFO_Other"]) / total
            bunk_share.setdefault("TRAHFO", {})[c] = bf["RFO_Other"] / total
        bunk_dem.setdefault("TBunk", {})[c] = btkm / 1000 if btkm is not None else None
    return [("Rail.csv", "~FI_T: EFF", 0, ["TechName"], rail_eff),
            ("Rail.csv", "~FI_T: Demand", 0, ["CommName"], rail_dem),
            ("Rail.csv", "~FI_T: FLO_MARK~LO", 0, ["TechName"], rail_mark),
            ("Aviation.csv", "~FI_T: EFF", 0, ["TechName"], avia_eff),
            ("Aviation.csv", "~FI_T: Demand", 0, ["CommName"], avia_dem),
            ("Navigation.csv", "~FI_T: INPUT", 0, ["Comm-IN"], nav_in),
            ("Navigation.csv", "~FI_T: Demand", 0, ["CommName"], nav_dem),
            ("Bunkers.csv", "~FI_T: CEFF", 0, ["Comm-IN"], bunk_ceff),
            ("Bunkers.csv", "~FI_T", 0, ["Attribute", "Comm-IN"], {("SHARE-I", k): w for k, w in bunk_share.items()}),
            ("Bunkers.csv", "~FI_T: Demand", 0, ["CommName"], bunk_dem)]


SIZES = ("Exe", "Lom", "Sma", "Upm")
TYPE_UC = ROOT / "model" / "veda" / "SuppXLS" / "Scen_UC_TRA" / "TypeUC.csv"


def size_shares(b: dict) -> pd.DataFrame:
    """country x size class: the car-km share of executive, lower-medium, small and upper-medium cars in the base
    year (stock x mileage of the builder's classes; the denominator all cars, battery-electric ones included)"""
    vkm = {}
    for name, by_c in b["stock"].items():
        if not name.startswith("TRA_Car_"):
            continue
        for c, st in by_c.items():
            af = b["af"].get(name, {}).get(c)
            if st is not None and af is not None:
                vkm[(c, name)] = float(st) * float(af)
    t = pd.Series(vkm).unstack()
    total = t.sum(axis=1)
    return pd.DataFrame({z: t[[n for n in t.columns if n.endswith("_" + z)]].sum(axis=1) / total for z in SIZES})


FUEL_UC = ROOT / "model" / "veda" / "SuppXLS" / "Scen_UC_TRA" / "FuelUC.csv"
FUEL_MODE = {"Car": "TRA_Car_", "Bus": "TRA_Bus_", "Lcv": "TRA_Lcv"}


def fuel_shares(b: dict) -> pd.DataFrame:
    """(country, "<mode>-<fuel>") -> the base year's share of the mode's output (stock x mileage x occupancy or load)
    by the fuel class's vehicles: the measure of Scen_UC_TRA's fuel caps (UC_FLO of the class over UC_COMPRD of the
    demand)"""
    out = {}
    for mode, prefix in FUEL_MODE.items():
        rows = {}
        for name, by_c in b["stock"].items():
            if not name.startswith(prefix):
                continue
            fuel = name[len(prefix):].lstrip("_").split("_")[0]
            for c, st in by_c.items():
                af = b["af"].get(name, {}).get(c)
                occ = b["actflo"].get(name, {}).get(c)
                if st is not None and af is not None and occ is not None:
                    rows[(c, fuel)] = rows.get((c, fuel), 0.0) + float(st) * float(af) * float(occ)
        if not rows:
            continue
        t = pd.Series(rows).unstack().fillna(0.0)
        t = t.div(t.sum(axis=1), axis=0)
        for fuel in t.columns:
            for c, v in t[fuel].items():
                out[(c, f"{mode}-{fuel}")] = float(v)
    s = pd.Series(out)
    s.index = s.index.set_names(["country", "class"])
    return s


def rewrite_fuel_uc(rows: list[list[str]], shares: pd.Series, margin: float = 1.02) -> tuple[list[list[str]], int]:
    """Scen_UC_TRA's caps on the CNG and LPG shares of cars, buses and vans (TUC_TRA_<mode>-<fuel>, UP, 2011:
    coefficient -share on the demand) at margin x the 2019 share; the table's year 2011 becomes 2019"""
    out, n, head, cap = [list(r) for r in rows], 0, None, False
    for r in out:
        for k, cell in enumerate(r):
            if re.match(r"~UC_T: UC_COMPRD~UP~2011", cell.strip()):
                r[k] = cell.replace("~2011", "~2019")
                cap = True
            elif cell.strip().startswith("~UC_T"):
                cap = False
        if "UC_N" in r:
            head = r
            continue
        if not cap or head is None or len(r) <= head.index("UC_N"):
            continue
        m = re.match(r"TUC_TRA_(Car|Bus|Lcv)-(\w+)$", r[head.index("UC_N")].strip())
        if not m:
            continue
        cls = f"{m.group(1)}-{m.group(2)}"
        for k, c in enumerate(head):
            if (c, cls) in shares.index and len(r) > k and r[k].strip() != "":
                r[k] = repr(float(-margin * shares[(c, cls)]))
                n += 1
    return out, n


def rewrite_gasoline_path(rows: list[list[str]], shares: pd.Series, margin: float = 0.98,
                          year: int = 2019) -> tuple[list[list[str]], int]:
    """Scen_UC_TRA's minimum share of gasoline cars in car output (TUC_TRA_Car-Gsl, LO, rows 2011, 2015, 2025, 2050:
    Germany 0.72, 0.72, 0.36, 0.036) re-based on the 2019 fleet: the path is scaled so that its 2019 value (between
    2015 and 2025) is margin x the 2019 share, the 2011 row becomes 2019 and the 2015 row is emptied. Before, the 2025
    value bound 2019 above the fleet's share in 8 regions."""
    out = [list(r) for r in rows]
    head = next(r for r in out if "UC_N" in r and "Year" in r)
    i = next(k for k, r in enumerate(out) if len(r) > head.index("UC_N") and r[head.index("UC_N")] == "TUC_TRA_Car-Gsl")
    body = []
    for r in out[i:]:
        if len(r) <= head.index("Year") or not r[head.index("Year")].strip().isdigit():
            break
        body.append(r)
    years = [int(r[head.index("Year")]) for r in body]
    n = 0
    for j, c in enumerate(head):
        if (c, "Car-Gas") not in shares.index:
            continue
        try:
            v = {y: -float(r[j]) for y, r in zip(years, body) if r[j].strip()}
        except ValueError:
            continue
        if 2015 not in v or 2025 not in v:
            continue
        at = v[2015] + (v[2025] - v[2015]) * (year - 2015) / 10
        if at <= 0:
            continue
        f = margin * float(shares[(c, "Car-Gas")]) / at
        for y, r in zip(years, body):
            if y in v:
                r[j] = repr(float(-v[y] * f))
        n += 1
    for y, r in zip(years, body):
        if y == 2011:
            r[head.index("Year")] = str(year)
            for j, c in enumerate(head):
                if (c, "Car-Gas") in shares.index and r[j].strip():
                    r[j] = repr(float(-margin * float(shares[(c, "Car-Gas")])))
        elif y == 2015:
            for j, c in enumerate(head):
                if len(c) == 2 and c.isupper() and j < len(r):
                    r[j] = ""
    return out, n


def rewrite_type_uc(rows: list[list[str]], shares: pd.DataFrame, margin: float = 0.99) -> tuple[list[list[str]], int]:
    """Scen_UC_TRA's minimum car-km shares by size class (TUC_TRA_Car_<size>, coefficient -share on TCAR, at 2011,
    2025 and 2050) from the base year's fleet: 0.99 x the 2019 share, as the template took 0.99 x 2010's"""
    out, n, head = [list(r) for r in rows], 0, None
    for r in out:
        if "UC_N" in r:
            head = r
            continue
        if head is None or len(r) <= head.index("UC_N"):
            continue
        uc = r[head.index("UC_N")]
        if not uc.startswith("TUC_TRA_Car_") or uc[-3:] not in SIZES:
            continue
        for k, c in enumerate(head):
            if c in shares.index and len(r) > k and r[k].strip():
                r[k] = repr(float(-margin * shares.at[c, uc[-3:]]))
                n += 1
    return out, n


def write_v5(year: int = 2019) -> Path:
    from datapipe.build import vedatable
    import csv
    b = build(year)
    rows = list(csv.reader(open(TYPE_UC, newline="", encoding="utf-8")))
    out, n = rewrite_type_uc(rows, size_shares(b))
    target = ROOT / "model" / "v5" / "SuppXLS" / "Scen_UC_TRA"
    target.mkdir(parents=True, exist_ok=True)
    with open(target / TYPE_UC.name, "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh).writerows(out)
    import shutil
    shutil.copy2(TYPE_UC.parent / "_workbook.json", target / "_workbook.json")
    print(f"{TYPE_UC.name}: {n} size-class shares from {year}")
    rows = list(csv.reader(open(FUEL_UC, newline="", encoding="utf-8")))
    out, n = rewrite_fuel_uc(rows, fuel_shares(b))
    out, m = rewrite_gasoline_path(out, fuel_shares(b))
    print(f"{FUEL_UC.name}: gasoline cars' minimum share re-based in {m} countries")
    with open(target / FUEL_UC.name, "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh).writerows(out)
    print(f"{FUEL_UC.name}: {n} fuel caps from {year}")
    tables, switch = [], []
    for kind, (f, tag) in TABLES.items():
        for nth in (0, 1):
            t = vedatable.read(TEMPLATE / f, tag, nth)
            for i, r in t.iterrows():
                name = str(r["TechName"]).strip()
                for c, v in b[kind].get(name, {}).items():
                    if c in t.columns and v is not None:
                        t.at[i, c] = repr(float(v))
            if nth == 1 or kind != "stock":
                pass
            extra = [n for n in NEW if (nth == 1) == (n != "TRA_Lcv_Bev")]
            for n in extra:
                row = {col: "" for col in t.columns}
                row["TechName"] = n
                if kind == "stock":
                    row["Comm-IN"], row["Comm-OUT"] = "TRAELC", NEW[n][0]
                if kind == "actflo":
                    row["CommName"] = "DEMO"
                for c, v in b[kind].get(n, {}).items():
                    if c in t.columns and v is not None:
                        row[c] = repr(float(v))
                if "CAP2ACT" in t.columns:          # thousand vehicles -> billion vkm, as the table's other vehicles
                    row["CAP2ACT"] = t["CAP2ACT"][t["CAP2ACT"].astype(str).str.strip() != ""].mode().iloc[0]
                t = pd.concat([t, pd.DataFrame([row])], ignore_index=True)
            tables.append((tag, t))
            switch.append((f, tag, nth))
    # the new processes' declarations, beside the template's (its FI_Process tables stay)
    decl = pd.DataFrame([{"Sets": "DMD", "TechName": n, "TechDesc": d, "Tact": "MVkms", "Tcap": "000Veh",
                          "Tslvl": "", "PrimaryCG": ""} for n, (_, d) in NEW.items()])
    tables.append(("~FI_Process", decl))
    dem = vedatable.read(TEMPLATE / "000Veh.csv", "~FI_T: Demand", 0)
    for i, r in dem.iterrows():
        for c, v in b["demand"].get(str(r["CommName"]).strip(), {}).items():
            if c in dem.columns:
                dem.at[i, c] = repr(float(v))
    tables.append(("~FI_T: Demand", dem))
    switch.append(("000Veh.csv", "~FI_T: Demand", 0))
    for f, tag, nth, keys, values in _other_modes(year):
        t = vedatable.read(TEMPLATE / f, tag, nth)
        for i, r in t.iterrows():
            key = tuple(str(r[k]).strip().upper() for k in keys)
            key = key[0] if len(key) == 1 else key
            vals = {(k.upper() if isinstance(k, str) else tuple(x.upper() for x in k)): w for k, w in values.items()}.get(key)
            for c, v in (vals or {}).items():
                if c in t.columns and v is not None:
                    t.at[i, c] = repr(float(v))
        tables.append((tag, t))
        switch.append((f, tag, nth))
    return vedatable.write(TEMPLATE.name, switch, tables)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--year", type=int, default=2019)
    p.add_argument("--check", type=int, help="compare JRC-IDEES 2023's values of this year with the template's")
    p.add_argument("--write", action="store_true")
    a = p.parse_args(argv)
    if a.check:
        d = check(a.check)
        d["ratio"] = d["idees"] / d["template"]
        print(d.groupby("kind")["ratio"].describe(percentiles=[0.1, 0.5, 0.9]).round(3).to_string())
        return
    if a.write:
        print(f"-> {write_v5(a.year)}")
        return
    b = build(a.year)
    print(pd.DataFrame(b["demand"]).round(2).to_string())


if __name__ == "__main__":
    sys.exit(main())
