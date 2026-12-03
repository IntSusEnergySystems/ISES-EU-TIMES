"""Space heat's winter-peak share from each country's own sheet where no observed peak calibrated it
(docs/data/phase1.md section 72).

Scen_DEMAND_Com-FR spreads each demand over the twelve timeslices (COM_FR). Its country sheets (<country>.csv) compute
space heat's shares from the monthly heating degree-days, with the peak a tenth of a winter day: Sweden's households
put 3.4 % of their year's heat in the winter peak (WP, 110 hours, 1.26 % of the year), its services 3.9 %. The table
the model reads (N_VEDA_INPUT) replaces every country's WP share by one value, 8.37 %, and takes the difference from
the winter day (WD): fitted so that the computed peak load matched the observed one (Peak.csv: the year-2000 peaks of
18 countries). The other 12 (Cyprus, Denmark, Estonia, Finland, Ireland, Iceland, Lithuania, Latvia, Malta, Norway,
Sweden, the UK) have no observed peak and inherited the 8.37 %: 6.7 times the average heat in the peak hours, a
peak load of 35 GW for Sweden (2019: about 26), and every heater follows its demand's profile. With the households'
heaters on their 2019 fuel mix (sections 68-69) the Nordic electric heating then needed more power in the winter peak
than the plants and links could give: the fast 2019 solve imported 15.6 PJ of Sweden's space heat as a dummy, 10.6
of Norway's and 4.8 of Finland's, at a winter-peak electricity value of 20,000 against 2-10 elsewhere. (The published
2010 solve had the same scarcity, hidden at 2,202 just under the dummy price: its heaters could switch fuel.)

Here the 12 countries without an observed peak get their own sheet's WD and WP shares back, for the households' and
the services' space heat; the other ten timeslices and the 18 calibrated countries are unchanged (the winter total
WD + WP is the same, checked). The fast solve with these shares for Sweden, Finland and Norway: 2019 dummies 71.6 ->
43.6 PJ (Sweden 0, Finland 0, Norway 3.2), the winter-peak value 91-967.

    .venv/bin/python -m datapipe.build.loadcurve [--write]
"""
import argparse
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FOLDER = Path("SuppXLS") / "Scen_DEMAND_Com-FR"
SOURCE, TARGET = ROOT / "model" / "veda" / FOLDER, ROOT / "model" / "v5" / FOLDER
TABLE = "N_VEDA_INPUT.csv"
HEAT = {"res": "Heating Demand Res", "com": "Heating demand Com"}       # section titles of the table and the sheets


def _rows(path: Path) -> list[list[str]]:
    return list(csv.reader(open(path, newline="", encoding="utf-8", errors="replace")))


def without_observed_peak(folder: Path = SOURCE) -> list[str]:
    """the countries of Peak.csv without an observed peak"""
    rows = _rows(folder / "Peak.csv")
    head = next(r for r in rows if "AT" in r and "SE" in r)
    obs = next(r for r in rows if r and r[0].strip() == "Observed peak")
    return [c.strip() for j, c in enumerate(head) if len(c.strip()) == 2 and not (j < len(obs) and obs[j].strip())]


def sheet_shares(country: str, folder: Path = SOURCE) -> dict:
    """{"res"|"com": {timeslice: share}} computed in the country's sheet"""
    f = folder / f"{country.upper()}.csv"
    rows, out, title = _rows(f), {}, None
    for i, r in enumerate(rows):
        if r and r[0].strip() in HEAT.values():
            title = next(k for k, v in HEAT.items() if v == r[0].strip())
        if title and len(r) > 14 and r[3:6] == ["WD", "WN", "WP"] and i + 1 < len(rows):
            out.setdefault(title, {ts: float(x) for ts, x in zip(r[3:15], rows[i + 1][3:15])})
            title = None
    return out


def restore(rows: list[list[str]], shares: dict) -> tuple[list[list[str]], list[str]]:
    """the table with the WD and WP shares of space heat set to `shares` ({country: sheet_shares}); countries changed"""
    out = [list(r) for r in rows]
    hi = next(k for k, r in enumerate(out) if "TimeSlice" in r and "Attribute" in r)
    head, ts = out[hi], out[hi].index("TimeSlice")
    section, rows_of = None, {}                       # (kind, timeslice) -> row
    for r in out[hi + 1:]:
        if len(r) > ts and r[2].strip() in HEAT.values():
            section = next(k for k, v in HEAT.items() if v == r[2].strip())
        elif len(r) > ts and r[2].strip():
            section = None
        if section and len(r) > ts and r[ts].strip():
            rows_of[(section, r[ts].strip())] = r
    changed = []
    for c, sh in shares.items():
        if c not in head:
            continue
        j = head.index(c)
        for kind, new in sh.items():
            wd, wp = rows_of[(kind, "WD")], rows_of[(kind, "WP")]
            old = float(wd[j]) + float(wp[j])
            if abs(new["WD"] + new["WP"] - old) > 1e-6:
                raise ValueError(f"{c} {kind}: the sheet's winter day and peak ({new['WD'] + new['WP']:.6f}) are not "
                                 f"the table's ({old:.6f})")
            if abs(float(wp[j]) - new["WP"]) > 1e-12:
                wd[j], wp[j] = repr(new["WD"]), repr(new["WP"])
                changed.append(f"{c} {kind}")
    return out, changed


def write_v5() -> list[str]:
    shares = {c: sheet_shares(c) for c in without_observed_peak() if (SOURCE / f"{c.upper()}.csv").exists()}
    out, changed = restore(_rows(SOURCE / TABLE), shares)
    TARGET.mkdir(parents=True, exist_ok=True)
    with open(TARGET / TABLE, "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh).writerows(out)
    print(f"{(TARGET / TABLE).relative_to(ROOT)}: space heat's winter peak from the country sheets: {', '.join(changed)}")
    return changed


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    if a.write:
        write_v5()
    else:
        for c in without_observed_peak():
            print(c, {k: round(v["WP"], 4) for k, v in sheet_shares(c).items()})


if __name__ == "__main__":
    sys.exit(main())
