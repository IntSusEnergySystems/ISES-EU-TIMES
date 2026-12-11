"""The existing cement's blast-furnace slag within the base year's slag supply (docs/data/phase1.md section 54).

VT_EUReg_IND's finished cement (ICMFINPRO00, ICM_ILM_IGF_IGH_INM) takes clinker (MCMCLK) and granulated blast-furnace
slag (MISBFS) in fixed proportions: a default for all regions in the column "2010" (0.767 clinker, 0.233 slag) and
some countries' own (Germany 0.772 and 0.228). The slag comes only from the country's blast furnaces and ferrochrome
furnaces (IIS: IISBLAFUR00 0.25 t per t, IISFECRFR00 1.2 t per t); there is no trade in it. Once the new industry units
were out of the base year (section 51), the existing cement needed 11.5 Mt more slag in 2019 than the furnaces give:
Germany 6.4 Mt against 3.7, and 23 % slag in Greece, Portugal, Ireland, Denmark, Cyprus..., which have no blast furnace.
Here each country's slag share is at most 0.98 x its furnaces' slag over its cement production (the stocks of the
overlay's IIS and ICM sheets, which datapipe.build.ind writes), the rest of the share going to clinker, whose kilns
(ICMDRYPRD00, sized on the cement output) have the room. Every country gets explicit values and the slag row loses
its 2010 default: xl2times drops a 0, and the default 0.233 then applied in 2019 to the countries without furnaces.
Runs after datapipe.build.ind.

    .venv/bin/python -m datapipe.build.cement [--write]
"""
import argparse
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
V5 = ROOT / "model" / "v5" / "VT_EUReg_IND_V2p0"
IIS, ICM = V5 / "IIS.csv", V5 / "ICM_ILM_IGF_IGH_INM.csv"
FURNACES = ("IISBLAFUR00", "IISFECRFR00")
MARGIN = 0.98


def _table(rows: list[list[str]]) -> tuple[list[str], dict]:
    """the ~FI_T table's header and (TechName, Attribute, CommName) -> row"""
    i = next(k for k, r in enumerate(rows) if len(r) > 5 and r[2] == "TechName")
    return rows[i], {(r[2], r[3], r[4]): r for r in rows[i + 1:] if len(r) > 5 and r[2]}


def _value(row: list[str], head: list[str], c: str) -> float | None:
    """a country's value, else the row's default (the column "2010")"""
    for j in (head.index(c), head.index("2010")):
        if j < len(row) and row[j].strip():
            return float(row[j])
    return None


def countries(head: list[str]) -> list[str]:
    return [c for c in head if len(c) == 2 and c.isupper()]


def slag_supply(iis: list[list[str]]) -> dict:
    """country -> Mt of slag from its blast furnaces and ferrochrome furnaces at their 2019 stock"""
    head, t = _table(iis)
    out = {}
    for c in countries(head):
        s = 0.0
        for p in FURNACES:
            stock, yld = _value(t[(p, "STOCK", "-")], head, c), _value(t[(p, "OUTPUT", "MISBFS")], head, c)
            s += (stock or 0.0) * (yld or 0.0)
        out[c] = s
    return out


def rewrite(icm: list[list[str]], supply: dict, margin: float = MARGIN) -> tuple[list[list[str]], dict]:
    """ICMFINPRO00's slag share capped at margin x supply / production, the rest to clinker; country -> (slag share
    before, after)"""
    out = [list(r) for r in icm]
    head, t = _table(out)
    clk, slag, stock = (t[("ICMFINPRO00", a, c)] for a, c in (("INPUT", "MCMCLK"), ("INPUT", "MISBFS"), ("STOCK", "-")))
    changed = {}
    for c in countries(head):
        prod, s, k = _value(stock, head, c), _value(slag, head, c), _value(clk, head, c)
        if not prod or s is None or k is None or c not in supply:
            continue
        new = min(s, margin * supply[c] / prod)
        j = head.index(c)
        for row in (slag, clk):
            while len(row) <= j:
                row.append("")
        # every country explicit, and no slag left empty: xl2times drops a 0, which let the 2010 default through
        slag[j], clk[j] = (repr(float(new)) if new > 0 else ""), repr(float(k + s - new))
        if new < s:
            changed[c] = (s, new)
    d = head.index("2010")
    if d < len(slag):
        slag[d] = ""
    return out, changed


# the kilns at least KILN_MARGIN x the existing cement's clinker (section 120): sized 1:1 on the cement output, they were
# short where the clinker share exceeds 1 after the slag cap (Portugal 1.028 t per t: kilns 4.15 Mt against a need of
# 4.26, 0.12 Mt of dummy clinker in 2019); a country without kilns keeps none (Iceland: no cement made since 2012, its
# demand for the IND port)
KILN_MARGIN = 1.01


def kilns(icm: list[list[str]], margin: float = KILN_MARGIN) -> tuple[list[list[str]], dict]:
    """ICMDRYPRD00's stock at least margin x (the cement stock x its clinker share) less the wet kilns' stock, in the
    countries that have kilns; country -> (stock before, after)"""
    out = [list(r) for r in icm]
    head, t = _table(out)
    prod, clk, dry = t[("ICMFINPRO00", "STOCK", "-")], t[("ICMFINPRO00", "INPUT", "MCMCLK")], t[("ICMDRYPRD00", "STOCK", "-")]
    wet = t.get(("ICMWETPRD00", "STOCK", "-"))
    changed = {}
    for c in countries(head):
        p, k, d = _value(prod, head, c), _value(clk, head, c), _value(dry, head, c)
        w = _value(wet, head, c) or 0.0 if wet is not None else 0.0
        if k is None:
            k = _value(clk, head, "2010")
        if not p or not k or not (d or w):
            continue
        need = margin * p * k - w
        if (d or 0.0) < need - 1e-9:
            j = head.index(c)
            while len(dry) <= j:
                dry.append("")
            dry[j] = repr(float(need))
            changed[c] = (d or 0.0, need)
    return out, changed


def write_v5() -> dict:
    iis = list(csv.reader(open(IIS, newline="", encoding="utf-8")))
    icm = list(csv.reader(open(ICM, newline="", encoding="utf-8")))
    out, changed = rewrite(icm, slag_supply(iis))
    out, raised = kilns(out)
    print(f"{ICM.name}: kilns raised to {KILN_MARGIN} x the clinker in " + ", ".join(f"{c} {a:.2f} -> {b:.2f}"
                                                                                for c, (a, b) in raised.items()))
    with open(ICM, "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh).writerows(out)
    print(f"{ICM.name}: the existing cement's slag share capped by the furnaces' slag in {len(changed)} countries")
    return changed


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--write", action="store_true")
    a = p.parse_args(argv)
    if a.write:
        changed = write_v5()
    else:
        changed = rewrite(list(csv.reader(open(ICM, newline="", encoding="utf-8"))),
                          slag_supply(list(csv.reader(open(IIS, newline="", encoding="utf-8")))))[1]
    for c, (s, n) in sorted(changed.items()):
        print(f"{c}: slag {s:.3f} -> {n:.3f}")


if __name__ == "__main__":
    sys.exit(main())
