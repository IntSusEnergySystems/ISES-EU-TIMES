"""The households' space heaters, water heaters and cookers at 5 % above their fuel's base-year useful energy
(docs/data/phase1.md sections 68, 77).

VT_EUReg_RSD's TechHeat-RES gives each heater (R_ES-SH-<dwelling>_<fuel>) a stock, an availability (NCAP_AFA UP) and an
activity-to-flow factor; their product, the most heat the stock can give in 2019, was 1.4-2 x JRC-IDEES 2019's useful
space heat of the fuel in every country (France's gas heaters 506 PJ against 266, biomass 284 against 203). The
base-year mix was then the model's choice: the cheap biomass ran at its limit (France's households 113 TWh against
Eurostat's 76), and capping it in the calibration corridor left the stocks that cannot switch fuel short (section 67).
Here each fuel's heaters, EU-27, have their availability scaled so that their most heat is 1.05 x the fuel's useful
heat (down mostly; up where the stock is short, as the heat pumps: France's could give 42 PJ against JRC-IDEES's 154,
and once the other fuels lost their headroom 81 PJ of space heat went short; an availability at most 1) (JRC-IDEES TES, space heating: biomass, gas, oil, LPG, solids, district heat, geothermal, the
resistive heaters on ConvElc and the heat pumps on AdvElc); a fuel JRC-IDEES does not have keeps a tiny availability
(xl2times drops a 0, which let the default through for the cement's slag, section 55). The total stays about the
useful heat (the households' 2019 space-heat demand matches it). Runs after datapipe.build.rsd; rerunning changes
nothing.

    .venv/bin/python -m datapipe.build.heaters [--write]
"""
import argparse
import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SHEET = ROOT / "model" / "v5" / "VT_EUReg_RSD_V2p0" / "TechHeat-RES.csv"
# 1 % of headroom: the heaters must give exactly their useful energy (the households' demand times the weather
# adjustment equals JRC-IDEES's useful heat in every country), and with 5 % the cheap fuels ran at their most and the
# dear one, electricity, gave the 5 % of the total up (Poland's households' electricity 0.68 x Eurostat, the UK's 0.84;
# 10 of 27 cells within 5 %; section 89)
HEADROOM, TINY, KTOE_PJ = 1.01, 1e-6, 0.041868
# no headroom for solar: free to run, its water heaters ran at their most, 1.05 x the useful heat, above Eurostat
# (Germany's households' solar 8.97 TWh against 8.11 in the twenty-ninth solve; section 81)
HEADROOM_BY = {"Solar": 1.0}
HEATER = re.compile(r"^R_ES-SH-(DH|DH-70|SD|FL)_(BIO|COA|GAS|HET|LPG|OIL|GEO|ELC-R|ELC-HPA|ELC-HPG)$")
SYSTEM = {"BIO": "Biomass", "COA": "Solids", "GAS": "Gas", "HET": "DistrHeat", "LPG": "LPG", "OIL": "Oil", "GEO": "Geo",
          "ELC-R": "ConvElc", "ELC-HPA": "AdvElc", "ELC-HPG": "AdvElc"}
# water heating and cooking (section 77; scaled up only): their stocks gave exactly (cooking) or about 1.1 x (water heating, but solar
# 0.92 in Cyprus) JRC-IDEES's useful energy of each fuel, and the 2019 demand is 1-3 % above it in places: dummies
WATER = re.compile(r"^R_ES-WH-(DH|DH-70|SD|FL)_(BIO|COA|GAS|HET|LPG|OIL|GEO|ELC|SOL)$")
COOKER = re.compile(r"^R_ES-CK-(DH|DH-70|SD|FL)_(BIO|COA|GAS|LPG|ELC)$")
WH_SYSTEM = {"BIO": "Biomass", "COA": "Solids", "GAS": "Gas", "HET": "DistrHeat", "LPG": "LPG", "OIL": "Oil", "GEO": "Geo",
             "ELC": "Elc", "SOL": "Solar"}
CK_SYSTEM = {"BIO": "Biomass", "COA": "Solids", "GAS": "Gas", "LPG": "LPG", "ELC": "Elc"}
# (sheet, JRC-IDEES end use, devices, fuel -> system, the table that turns stock x availability into output)
# (space heat both ways: its headroom let the cheap biomass take the mix, section 68; the others up only, to close gaps)
# (water heating and cooking both ways in the UK and Norway, whose devices are the template's: the UK's electric water
# heaters could give 2.9 x their useful heat, Norway's cookers 5.8 x; section 88)
OUTSIDE = ("UK", "NO")
# (all both ways since section 89: the water heaters' and cookers' template headroom, up to 1.1 x, let the dear fuel give
# way as well, and their demand equals the useful energy in every EU-27 country)
END_USES = [("TechHeat-RES.csv", "SH", HEATER, SYSTEM, "PRC_ACTFLO", True),
            ("TechWaterHeat-RES.csv", "WH", WATER, WH_SYSTEM, "PRC_CAPACT", True),
            ("TechCook-RES.csv", "CO", COOKER, CK_SYSTEM, "PRC_CAPACT", True)]


def useful(year: int = 2019, use: str = "SH") -> dict:
    """(country, JRC-IDEES system) -> PJ of useful energy (TES) of the households' end use (SH, WH, CO); the UK and
    Norway, outside JRC-IDEES, from Eurostat's end uses (datapipe.build.outside, section 82)"""
    from datapipe.build import outside
    from datapipe.build.rsd import index_2023
    out = {(c, s): v * KTOE_PJ for (k, c, u, s), v in index_2023(year).items() if k == "TES" and u == use and s}
    have = {c for c, _ in out}
    out.update({k: v for k, v in outside.useful(year, use).items() if k[0] not in have})
    return out


def useful_heat(year: int = 2019) -> dict:
    """(country, JRC-IDEES system) -> PJ of useful space heat (TES)"""
    return useful(year, "SH")


def _tables(rows: list[list[str]], regex: re.Pattern = HEATER) -> dict:
    """attribute -> (header, {heater: row}) for the sheet's ~FI_T tables"""
    out = {}
    for i, r in enumerate(rows):
        tag = next((c.strip() for c in r if c.strip().startswith("~FI_T")), None)
        if tag and i + 1 < len(rows):
            attr = tag.split(":")[1].strip() if ":" in tag else ""
            head = rows[i + 1]
            body = {}
            for x in rows[i + 2:]:
                if len(x) > 2 and x[2].strip() and regex.match(x[2].strip()):
                    body.setdefault(x[2].strip(), x)
                elif len(x) > 2 and x[2].strip().startswith("~"):
                    break
            out.setdefault(attr, (head, body))
    return out


def scale(rows: list[list[str]], heat: dict, headroom: float = HEADROOM, regex: re.Pattern = HEATER,
          system: dict = SYSTEM, factor: str = "PRC_ACTFLO", down=True, types: dict | None = None) -> tuple[list[list[str]], dict]:
    """the heaters' NCAP_AFA scaled so that each fuel's most heat is `headroom` x its useful heat (an availability at
    most 1; above it, the stock takes the rest: cooking's availabilities are all 1, France's heat pumps were short at
    1); (country, system) -> factor applied"""
    out = [list(r) for r in rows]
    t = _tables(out, regex)
    (hs, stock), (ha, afa), (hf, actflo) = t["Stock"], t["NCAP_AFA"], t[factor]
    countries = sorted({c for (c, _) in heat} & {c for c in ha if len(c) == 2 and c.isupper()})
    num = lambda row, head, c: float(row[head.index(c)]) if row is not None and c in head and len(row) > head.index(c) \
        and row[head.index(c)].strip() else None
    factors = {}
    for _ in range(300):                                 # until no availability moves (some stop at 1)
        moved = _scale_once(afa, stock, actflo, ha, hs, hf, countries, heat, headroom, num, factors, regex, system,
                            down)
        if types:
            moved = _scale_types(afa, stock, actflo, ha, hs, hf, countries, heat, headroom, num, factors, regex,
                                 system, types) or moved
        if not moved:
            break
    return out, factors


def _scale_types(afa, stock, actflo, ha, hs, hf, countries, heat, headroom, num, factors, regex, system, types) -> bool:
    """each dwelling group's devices to their share of the fuels' total (iterative proportional fitting with
    _scale_once: each fuel's devices on its useful energy, each group's on the heat its dwellings need; with one
    per cent of headroom the groups whose devices were spread unlike their demand went short: Poland's detached houses'
    space heat, Italy's flats' cooking; section 90)"""
    moved = False
    for c in countries:
        need = {g: v for (cc, g), v in types.items() if cc == c and v > 0}
        if not need:
            continue
        total = sum(need.values())
        most, present = {}, set()
        for p, row in afa.items():
            g = regex.match(p).group(1)
            cap, a, f = num(stock.get(p), hs, c), num(row, ha, c), num(actflo.get(p), hf, c)
            if cap and a and a > TINY:
                most[g] = most.get(g, 0.0) + cap * a * (f or 1.0)
                present.add(system[regex.match(p).group(2)])
        # only the systems that have devices: JRC-IDEES's "TotalCirculation" (pumps), or geothermal water heating
        # where no device exists, are useful energy no fuel step can deliver, and the two steps fought over it
        rows_target = sum(HEADROOM_BY.get(s, headroom) * v for (cc, s), v in heat.items() if cc == c and s in present)
        for g, m in most.items():
            if g not in need or m <= 0:
                continue
            k = rows_target * need[g] / total / m
            if abs(k - 1) <= 1e-4:
                continue
            for p, row in afa.items():
                if regex.match(p).group(1) != g:
                    continue
                v = num(row, ha, c)
                if v and v > TINY:
                    st = stock.get(p)
                    cap = num(st, hs, c)
                    if v * k > 1.0 + 1e-12 and cap:
                        st[hs.index(c)] = repr(cap * v * k)
                        row[ha.index(c)] = repr(1.0)
                    else:
                        row[ha.index(c)] = repr(max(v * k, TINY))
                    moved = True
            factors[(c, "group " + g)] = factors.get((c, "group " + g), 1.0) * k
    return moved


def _scale_once(afa, stock, actflo, ha, hs, hf, countries, heat, headroom, num, factors, regex=HEATER,
                system=SYSTEM, down=True) -> bool:
    moved = False
    for c in countries:
        most = {}
        for p, row in afa.items():
            s = system[regex.match(p).group(2)]
            cap, a, f = num(stock.get(p), hs, c), num(row, ha, c), num(actflo.get(p), hf, c)
            if cap and a:
                most[s] = most.get(s, 0.0) + cap * a * (f or 1.0)
        for s, m in most.items():
            k = (HEADROOM_BY.get(s, headroom) if headroom == HEADROOM else headroom) * heat.get((c, s), 0.0) / m
            # `down`: True, False, or the countries scaled both ways (water heating and cooking: those outside
            # JRC-IDEES, whose devices are the template's; section 88)
            both = down if isinstance(down, bool) else c in down
            if abs(k - 1) > 1e-4 and (both or k > 1):
                changed = False
                for p, row in afa.items():
                    v = num(row, ha, c)
                    if system[regex.match(p).group(2)] == s and v and v > TINY:
                        new = min(max(v * k, TINY), 1.0)
                        st = stock.get(p)
                        cap = num(st, hs, c)
                        if v * k > 1.0 + 1e-12 and cap:            # availability at 1: the stock takes the rest
                            st[hs.index(c)] = repr(cap * v * k)
                            changed = True
                        if abs(new - v) > 1e-12:
                            row[ha.index(c)] = repr(new)
                            changed = True
                if changed:
                    factors[(c, s)] = factors.get((c, s), 1.0) * k
                    moved = True
    return moved


SEED = {"AdvElc": "ELC-HPA"}            # a system JRC-IDEES has and the template has no stock of: on these devices


def seed(rows: list[list[str]], heat: dict, headroom: float = HEADROOM, regex: re.Pattern = HEATER, system: dict = SYSTEM,
         factor: str = "PRC_ACTFLO", least: float = 0.05, seeds: dict | None = None) -> tuple[list[list[str]], dict]:
    """a stock for the systems of SEED that give JRC-IDEES useful heat (at least `least` PJ) in a country where the
    template has none: Greece's heat pumps 4.4 PJ, Slovenia's 2.5, Croatia's 1.0, Cyprus's 0.75, Romania's, Malta's,
    Luxembourg's (section 77): `headroom` x the useful heat, spread over the dwelling types as the country's other
    heaters' heat, at the template's availability and activity-flow factor; (country, system) -> PJ seeded"""
    out = [list(r) for r in rows]
    t = _tables(out, regex)
    (hs, stock), (ha, afa), (hf, fac) = t["Stock"], t["NCAP_AFA"], t[factor]
    num = lambda row, head, c: float(row[head.index(c)]) if row is not None and c in head and len(row) > head.index(c) \
        and row[head.index(c)].strip() else 0.0
    seeded = {}
    for (c, s), useful_pj in sorted(heat.items()):
        seeds_ = SEED if seeds is None else seeds
        if s not in seeds_ or useful_pj < least or c not in hs:
            continue
        out_by = {}                                    # (dwelling, system) -> most heat
        for p, row in afa.items():
            m = regex.match(p)
            out_by[(m.group(1), system[m.group(2)])] = out_by.get((m.group(1), system[m.group(2)]), 0.0) + \
                num(stock.get(p), hs, c) * num(row, ha, c) * (num(fac.get(p), hf, c) or 1.0)
        if sum(v for (d, x), v in out_by.items() if x == s) > 1e-6:
            continue
        weight = {}
        for (d, x), v in out_by.items():
            weight[d] = weight.get(d, 0.0) + v
        total = sum(weight.values())
        if total <= 0:
            continue
        for d, w in weight.items():
            p = next((q for q in afa if regex.match(q).group(1) == d and regex.match(q).group(2) == seeds_[s]), None)
            if p is None or stock.get(p) is None:
                continue
            # at least the device's median availability where it has a stock: Malta's, 0.005-0.02, would have
            # needed more heat pumps than its dwellings may have (UC_RSD_HPCAP-*_MAX, 66 units of slack)
            have = sorted(num(afa[p], ha, g) for g in hs if len(g) == 2 and g.isupper() and g in ha
                          and num(stock[p], hs, g) > TINY and num(afa[p], ha, g) > TINY)
            a = max(num(afa.get(p), ha, c), have[len(have) // 2] if have else 0.0)
            k = num(fac.get(p), hf, c) or 1.0
            if a <= TINY:
                continue
            afa[p][ha.index(c)] = repr(a)
            stock[p][hs.index(c)] = repr(headroom * useful_pj * w / total / (a * k))
            seeded[(c, s)] = headroom * useful_pj          # only where a device took it (no geothermal water heaters)
    return out, seeded


def final_energy(year: int = 2019, use: str = "SH") -> dict:
    """(country, JRC-IDEES system) -> PJ of final energy (FEC) of the households' end use (EU-27)"""
    from datapipe.build.rsd import index_2023
    return {(c, s): v * KTOE_PJ for (k, c, u, s), v in index_2023(year).items() if k == "FEC" and u == use and s}


def calibrate_efficiency(rows: list[list[str]], heat: dict, fec: dict, regex: re.Pattern = HEATER,
                         system: dict = SYSTEM, flow: bool = True) -> tuple[list[list[str]], dict]:
    """each country's devices' efficiency (EFF; for space heat EFF x PRC_ACTFLO, the heat per unit of fuel) set to
    JRC-IDEES's useful over final energy of their system, by a factor on EFF: the heat pumps gave 1.9-2.4 against
    JRC-IDEES's 2.7-3.2, the biomass water heaters 0.42-0.55 against 0.71-0.82, the gas cookers 0.44-0.49 against
    0.58-0.63, and with the useful energy on JRC-IDEES the households burned more fuel than Eurostat (section 92);
    (country, system) -> factor"""
    out = [list(r) for r in rows]
    t = _tables(out, regex)
    he, eff = t["EFF"]
    hf, fl = t.get("PRC_ACTFLO", ([], {})) if flow else ([], {})
    factors = {}
    for (c, s), useful_pj in heat.items():
        final = fec.get((c, s))
        if not final or final < 0.05 or useful_pj <= 0 or c not in he:
            continue
        devices, effs, zero = [], [], []
        target = useful_pj / final
        for p, r in eff.items():
            if system[regex.match(p).group(2)] != s or len(r) <= he.index(c) or not r[he.index(c)].strip():
                continue
            try:
                e = float(r[he.index(c)])
                af = float(fl[p][hf.index(c)]) if fl.get(p) is not None and c in hf and fl[p][hf.index(c)].strip() else 1.0
            except ValueError:
                continue
            if e <= 0:
                # an efficiency of 0 (the template's, where its 2015 data had no such use: Italy's biomass cookers):
                # xl2times creates no base-year process with EFF 0, and a factor keeps it 0, so JRC-IDEES's useful
                # over final energy is set outright (Italy's, Croatia's, Slovakia's cooking dummies; section 110)
                if af > 0:
                    zero.append((r, target / af))
                continue
            devices.append(r)
            effs.append(e * af)
        for r, v in zero:
            r[he.index(c)] = repr(float(v))
        if zero:
            factors[(c, s)] = float("inf")
        if not effs:
            continue
        k = target / (sum(effs) / len(effs))
        if abs(k - 1) <= 1e-4:
            continue
        for r in devices:
            r[he.index(c)] = repr(float(r[he.index(c)]) * k)
        factors[(c, s)] = k
    return out, factors


def write_v5(year: int = 2019) -> dict:
    """each end use's devices (space heat, water heating, cooking) on HEADROOM x their fuel's useful energy"""
    factors = {}
    for name, use, regex, system, factor, down in END_USES:
        sheet = SHEET.parent / name
        rows = list(csv.reader(open(sheet, newline="", encoding="utf-8")))
        # space heat: heat pumps only; water heating and cooking: any fuel (the UK's biomass water heaters, 12 PJ)
        seeds = None if use == "SH" else {s: k for k, s in reversed(list(system.items()))}
        rows, seeded = seed(rows, useful(year, use), regex=regex, system=system, factor=factor, seeds=seeds)
        if seeded:
            print(f"{name}: a stock seeded for " + ", ".join(f"{c} {s} {v:.2f} PJ" for (c, s), v in seeded.items()))
        from datapipe.build import outside
        stock_rows = list(csv.reader(open(SHEET.parent / "All_Stock.csv", newline="", encoding="utf-8")))
        heat = useful(year, use)
        types = {(c, g): v for c in sorted({c for c, _ in heat}) for g, v in outside.type_need(stock_rows, c, use).items()}
        out, f = scale(rows, heat, regex=regex, system=system, factor=factor, down=down, types=types)
        out, e = calibrate_efficiency(out, heat, final_energy(year, use), regex=regex, system=system, flow=(use == "SH"))
        if e:
            print(f"{name}: {len(e)} systems' efficiency on JRC-IDEES's useful / final energy")
        with open(sheet, "w", newline="", encoding="utf-8") as fh:
            csv.writer(fh).writerows(out)
        print(f"{name}: {len(f)} fuels' devices scaled to {HEADROOM} x their {year} useful energy ({use})")
        factors.update({(use, *k): v for k, v in f.items()})
    return factors


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--write", action="store_true")
    a = p.parse_args(argv)
    if a.write:
        factors = write_v5()
    else:
        factors = {}
        for name, use, regex, system, factor, down in END_USES:
            rows = list(csv.reader(open(SHEET.parent / name, newline="", encoding="utf-8")))
            factors.update({(use, *k): v for k, v in scale(rows, useful(2019, use), regex=regex, system=system,
                                                            factor=factor, down=down)[1].items()})
    for (u, c, s), k in sorted(factors.items())[:60]:
        print(f"{u} {c} {s}: x{k:.3f}")


if __name__ == "__main__":
    sys.exit(main())
