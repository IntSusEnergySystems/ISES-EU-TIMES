"""The households' space heaters at most 5 % above their fuel's base-year useful heat (docs/data/phase1.md section 68).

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
HEADROOM, TINY, KTOE_PJ = 1.05, 1e-6, 0.041868
HEATER = re.compile(r"^R_ES-SH-(DH|DH-70|SD|FL)_(BIO|COA|GAS|HET|LPG|OIL|GEO|ELC-R|ELC-HPA|ELC-HPG)$")
SYSTEM = {"BIO": "Biomass", "COA": "Solids", "GAS": "Gas", "HET": "DistrHeat", "LPG": "LPG", "OIL": "Oil", "GEO": "Geo",
          "ELC-R": "ConvElc", "ELC-HPA": "AdvElc", "ELC-HPG": "AdvElc"}


def useful_heat(year: int = 2019) -> dict:
    """(country, JRC-IDEES system) -> PJ of useful space heat (TES)"""
    from datapipe.build.rsd import index_2023
    return {(c, s): v * KTOE_PJ for (k, c, u, s), v in index_2023(year).items() if k == "TES" and u == "SH" and s}


def _tables(rows: list[list[str]]) -> dict:
    """attribute -> (header, {heater: row}) for the sheet's ~FI_T tables"""
    out = {}
    for i, r in enumerate(rows):
        tag = next((c.strip() for c in r if c.strip().startswith("~FI_T")), None)
        if tag and i + 1 < len(rows):
            attr = tag.split(":")[1].strip() if ":" in tag else ""
            head = rows[i + 1]
            body = {}
            for x in rows[i + 2:]:
                if len(x) > 2 and x[2].strip() and HEATER.match(x[2].strip()):
                    body.setdefault(x[2].strip(), x)
                elif len(x) > 2 and x[2].strip().startswith("~"):
                    break
            out.setdefault(attr, (head, body))
    return out


def scale(rows: list[list[str]], heat: dict, headroom: float = HEADROOM) -> tuple[list[list[str]], dict]:
    """the heaters' NCAP_AFA scaled so that each fuel's most heat is `headroom` x its useful heat (an availability at
    most 1); (country, system) -> factor applied"""
    out = [list(r) for r in rows]
    t = _tables(out)
    (hs, stock), (ha, afa), (hf, actflo) = t["Stock"], t["NCAP_AFA"], t["PRC_ACTFLO"]
    countries = sorted({c for (c, _) in heat} & {c for c in ha if len(c) == 2 and c.isupper()})
    num = lambda row, head, c: float(row[head.index(c)]) if row is not None and c in head and len(row) > head.index(c) \
        and row[head.index(c)].strip() else None
    factors = {}
    for _ in range(30):                                  # until no availability moves (some stop at 1)
        moved = _scale_once(afa, stock, actflo, ha, hs, hf, countries, heat, headroom, num, factors)
        if not moved:
            break
    return out, factors


def _scale_once(afa, stock, actflo, ha, hs, hf, countries, heat, headroom, num, factors) -> bool:
    moved = False
    for c in countries:
        most = {}
        for p, row in afa.items():
            s = SYSTEM[HEATER.match(p).group(2)]
            cap, a, f = num(stock.get(p), hs, c), num(row, ha, c), num(actflo.get(p), hf, c)
            if cap and a:
                most[s] = most.get(s, 0.0) + cap * a * (f or 1.0)
        for s, m in most.items():
            k = headroom * heat.get((c, s), 0.0) / m
            if abs(k - 1) > 1e-9:
                for p, row in afa.items():
                    v = num(row, ha, c)
                    if SYSTEM[HEATER.match(p).group(2)] == s and v and v > TINY:
                        new = min(max(v * k, TINY), 1.0)
                        if abs(new - v) > 1e-12:
                            row[ha.index(c)] = repr(new)
                            factors[(c, s)] = factors.get((c, s), 1.0) * k
                            moved = True
    return moved


def write_v5(year: int = 2019) -> dict:
    rows = list(csv.reader(open(SHEET, newline="", encoding="utf-8")))
    out, factors = scale(rows, useful_heat(year))
    with open(SHEET, "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh).writerows(out)
    print(f"{SHEET.name}: {len(factors)} fuels' space heaters scaled to at most {HEADROOM} x their {year} useful heat")
    return factors


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--write", action="store_true")
    a = p.parse_args(argv)
    factors = write_v5() if a.write else scale(list(csv.reader(open(SHEET, newline="", encoding="utf-8"))), useful_heat())[1]
    for (c, s), k in sorted(factors.items())[:40]:
        print(f"{c} {s}: x{k:.3f}")


if __name__ == "__main__":
    sys.exit(main())
