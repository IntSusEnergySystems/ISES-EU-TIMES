"""The model's electricity capacity against Eurostat's, by country, year and type (docs/data/phase1.md section 127).

The calibration years after 2019 (decision D12: 2023, and 2025 held to 2024's statistics) have their final energy on
Eurostat's, but their power fleet is what the model chose to build from 2020: in the fifty-fourth BAU, Germany's
solar PV stayed at its 2019 44 GW through 2025 (Eurostat: 76 GW in 2023, 91 in 2024) and its onshore wind at 54 GW
(61, 64), while it built 19 GW of new gas combined cycles by 2023. This compares, for each calibration year, the
model's capacity (VAR_Cap, GW, of the power and CHP plants, with a capacity-to-activity factor of 31.536: GW) by type
with Eurostat's net maximum electrical capacity of all operators (nrg_inf_epc CAP_NET_ELC, TOTAL, MW -> GW).

A process is a generator when it has an electricity output (the carrier Electricity) in flows.parquet, and its type is
its main input over the horizon: solar (PV or CSP by name), wind (offshore by name), hydro, nuclear, gas, coal (with the
steel gases), oil, bio and waste, geothermal; processes without flows by name (the nuclear units EN*, PV). Hydro is Eurostat's pure and mixed hydro (RA110 + RA120: the pure pumped storage,
RA130, is a storage process in the model).

    .venv/bin/python -m datapipe.capacity <scenario> [--years 2019,2023,2025] [--out file.csv] [--own-years]
"""
import argparse
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
EPC = ROOT / "data" / "sources" / "eurostat" / "nrg_inf_epc.parquet"
SUBSECTORS = ("Power plants", "CHP plants")
GW = 31.536                                             # PJ per GW-year: capacities in GW
EUROSTAT = {"Solar PV": ["RA420"], "Wind onshore": ["RA310"], "Wind offshore": ["RA320"], "Hydro": ["RA110", "RA120"],
            "Nuclear": ["N9000"], "Gas": ["G3000"], "Coal": ["C0000", "P1000"], "Oil": ["O4000"],
            "Bio and waste": ["R5000_W6000"], "Geothermal": ["RA200"]}
WIND_TOTAL = "RA300"                                    # before 2023 Eurostat has no onshore/offshore split
RULES = [                                               # (input commodity pattern, type); the first match
    (r"^(ELCNUC|NUC)", "Nuclear"), (r"SOL$", "Solar"), (r"WIN$", "Wind"), (r"HYD$", "Hydro"), (r"GEO$", "Geothermal"),
    (r"(BGS|BIOGAS)$", "Bio and waste"), (r"(GAS|GASNAT)$", "Gas"), (r"(COA|COL|COH|LIG|BFG|COG|HAR|SOLID)$", "Coal"),
    (r"(HFO|DST|RFG|OIL|LFO)$", "Oil"), (r"(WOO|BIO|BLQ|MUN|SLU)$", "Bio and waste"), (r"TID$", "Other"),
]


def kind(process: str, commodity: str | None) -> str | None:
    """a power or CHP process's type, from its main input (None: not a generator, e.g. a resource supply)"""
    if process.startswith("EEHP"):                      # electric heat pumps of district heating
        return None
    if commodity and commodity.startswith("REN"):       # the renewable resources' supply processes
        return None
    t = next((t for p, t in RULES if commodity and re.search(p, commodity)), None)
    if t is None:
        if re.match(r"^EN[A-Z]{2}_", process):
            return "Nuclear"
        if "PV" in process:
            t = "Solar"
        else:
            return "Other" if commodity else None
    if t == "Solar":
        return "Solar PV" if "PV" in process else ("Solar thermal" if "CSP" in process else None)
    if t == "Wind":
        return "Wind offshore" if re.search(r"OFF|WINOF", process) else "Wind onshore"
    return t


def processes(data: Path) -> pd.Series:
    """process -> type, for the power and CHP plants of a fetched scenario"""
    n = pd.read_parquet(data / "names.parquet")
    plants = set(n[(n["kind"] == "process") & n["subsector"].isin(SUBSECTORS)]["code"])
    f = pd.read_parquet(data / "flows.parquet", columns=["process", "commodity", "io", "value"])
    power = set(n[(n["kind"] == "commodity") & (n["carrier"] == "Electricity")]["code"])
    makers = set(f[(f["io"] == "out") & f["commodity"].isin(power)]["process"])   # generators: an electricity output
    plants &= makers | {p for p in plants if re.match(r"^EN[A-Z]{2}_", p) or "PV" in p}
    ins = f[f["process"].isin(plants) & (f["io"] == "in")].groupby(["process", "commodity"], observed=True)["value"].sum()
    main = ins.reset_index().sort_values("value").groupby("process").tail(1).set_index("process")["commodity"]
    out = {p: kind(p, main.get(p)) for p in plants}
    return pd.Series({p: t for p, t in out.items() if t})


def model_capacity(scenario: str, data: Path = ROOT / "data") -> pd.DataFrame:
    """region, year, type, model GW"""
    d = data / scenario
    types = processes(d)
    r = pd.read_parquet(d / "results.parquet", columns=["attribute", "process", "period", "region", "value"],
                        filters=[("attribute", "in", ["VAR_Cap"])])
    r = r[r["process"].isin(types.index) & r["period"].astype(str).str.isdigit()]
    r = r.assign(type=r["process"].astype(str).map(types), year=r["period"].astype(str).astype(int))
    return r.groupby(["region", "year", "type"], as_index=False, observed=True)["value"].sum().rename(
        columns={"value": "model_gw"})


def eurostat_capacity(years: dict, path: Path = EPC) -> pd.DataFrame:
    """region, year, type, Eurostat GW, in the statistics' year of each year (`years`: year -> statistics' year); wind
    as one type where its split is missing"""
    e = pd.read_parquet(path)
    e = e[(e["plant_tec"] == "CAP_NET_ELC") & (e["operator"] == "TOTAL") & (e["unit"] == "MW")]
    e = e.assign(time=e["time"].astype(int))
    rows = []
    for y, s in years.items():
        d = e[e["time"] == s].set_index(["geo", "siec"])["value"]
        for geo in d.index.get_level_values("geo").unique():
            g = d.xs(geo, level="geo")
            for t, codes in EUROSTAT.items():
                v = [g.get(c) for c in codes if pd.notna(g.get(c))]
                if v:
                    rows.append((geo, y, t, sum(v) / 1000))
            if pd.isna(g.get("RA310")) and pd.notna(g.get(WIND_TOTAL)):
                rows.append((geo, y, "Wind", g.get(WIND_TOTAL) / 1000))
    return pd.DataFrame(rows, columns=["region", "year", "type", "eurostat_gw"])


def compare(scenario: str, years=None, data: Path = ROOT / "data", own: bool = False) -> pd.DataFrame:
    """region, year, stat_year, type, model GW, Eurostat GW, ratio, for the calibration years (D12) by default"""
    from datapipe.build.settings import CALIBRATION
    years = dict(CALIBRATION) if years is None else ({int(y): int(y) for y in years} if not isinstance(years, dict)
                                                     else dict(years))
    if own:
        years = {y: y for y in years}
    m = model_capacity(scenario, data)
    m = m[m["year"].isin(years)]
    e = eurostat_capacity(years)
    wind_only = e[e["type"] == "Wind"][["region", "year"]]
    if len(wind_only):                                    # wind as one type where Eurostat has no split
        mw = m[m["type"].str.startswith("Wind")].merge(wind_only, on=["region", "year"])
        m = pd.concat([m.merge(wind_only.assign(_w=1), on=["region", "year"], how="left")
                       .query("not (type.str.startswith('Wind') and _w == 1)", engine="python").drop(columns="_w"),
                       mw.groupby(["region", "year"], as_index=False)["model_gw"].sum().assign(type="Wind")])
    out = m.merge(e, on=["region", "year", "type"], how="outer")
    out = out[out["region"].isin(set(m["region"])) & out["region"].isin(set(e["region"]))]
    out = out.fillna({"model_gw": 0.0, "eurostat_gw": 0.0})
    out["stat_year"] = out["year"].map(years)
    out["ratio"] = out["model_gw"] / out["eurostat_gw"].where(out["eurostat_gw"] > 0)
    return out.sort_values(["year", "type", "region"]).reset_index(drop=True)


def summary(c: pd.DataFrame, tol: float = 0.1) -> str:
    """Markdown: by type and year, the countries together (model / Eurostat GW) and the cells above 0.5 GW within tol"""
    t = c.groupby(["type", "year"])[["model_gw", "eurostat_gw"]].sum().unstack("year")
    years = sorted(c["year"].unique())
    lines = ["| GW, model / Eurostat | " + " | ".join(f"{y}" + (f" (on {c[c.year == y].stat_year.iloc[0]})"
                                                      if c[c.year == y].stat_year.iloc[0] != y else "") for y in years) + " |",
             "|---|" + "--:|" * len(years)]
    cell = lambda ty, y: (f"{t.at[ty, ('model_gw', y)]:,.1f} / {t.at[ty, ('eurostat_gw', y)]:,.1f}"
                          if pd.notna(t.at[ty, ("model_gw", y)]) else "–")
    for ty in t.index:
        lines.append(f"| {ty} | " + " | ".join(cell(ty, y) for y in years) + " |")
    big = c[c[["model_gw", "eurostat_gw"]].max(axis=1) > 0.5]
    ok = big[(big["model_gw"] - big["eurostat_gw"]).abs() <= tol * big["eurostat_gw"]]
    per = ", ".join(f"{y}: {len(ok[ok.year == y])} of {len(big[big.year == y])}" for y in years)
    lines.append(f"\n(country, type) cells above 0.5 GW within {tol:.0%}: {per}; {c['region'].nunique()} countries.")
    return "\n".join(lines)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("scenario")
    p.add_argument("--years", help="comma-separated (default: the calibration years, 2025 on 2024)")
    p.add_argument("--out", help="CSV of all rows")
    p.add_argument("--own-years", action="store_true", help="each year against its own year's statistics")
    a = p.parse_args(argv)
    c = compare(a.scenario, [int(y) for y in a.years.split(",")] if a.years else None, own=a.own_years)
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        c.to_csv(a.out, index=False)
    print(summary(c))


if __name__ == "__main__":
    sys.exit(main())
