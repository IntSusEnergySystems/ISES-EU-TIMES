"""Every builder of the updated model's overlay (model/v5), in order: the overlay's CSV files are their outputs, and
this rebuilds them all from the sources (data/sources) and the published templates (model/veda, veda-model).

    .venv/bin/python -m datapipe.build.all [--only rsd,tra] [--skip demand]

Order: the settings first; the base-year templates (SUP, ELC, AGR, RSD with its air conditioners, COM, IND, TRA);
the services' new electricity uses on the recalculated COM template (appliances);
then what reads them or runs after them: the demand projection (rescaled to the base year's demands, which it
reads from a base-year DD: datapipe/veda/base_v5.sh), prices, the power fleet, the new nuclear units' dates, and the legacy rule on dead bounds,
which works on top of the other builders' files. RSD, COM and IND recalculate their templates with LibreOffice
(interim until their Python ports, decision D11): run this under scripts/capped.sh. The calibration corridor's
re-base (datapipe.build.calibration) is not in the chain yet (docs/data/phase1.md section 15).
"""
import argparse
import importlib
import sys
import time

ORDER = ["settings", "sup", "biomass", "elc", "agr", "rsd", "outside", "heaters", "com", "appliances", "dwellings", "shares", "ind", "cement", "paper", "tra", "demand", "services_heat", "loadcurve", "trade", "extratrade", "generation", "roadelc", "heatpumps", "sectorelc", "prices", "powerplants", "retirement", "nuclear", "steelgas", "blending", "netzero", "legacy"]
ARGS = {"settings": []}                       # the others take --write


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--only", help="comma-separated builders")
    p.add_argument("--skip", help="comma-separated builders")
    a = p.parse_args(argv)
    names = a.only.split(",") if a.only else ORDER
    names = [n for n in names if n not in (a.skip.split(",") if a.skip else [])]
    unknown = set(names) - set(ORDER)
    if unknown:
        p.error(f"unknown builders: {', '.join(sorted(unknown))}")
    for n in sorted(names, key=ORDER.index):
        t = time.time()
        print(f"== {n}", flush=True)
        importlib.import_module(f"datapipe.build.{n}").main(ARGS.get(n, ["--write"]))
        print(f"   {time.time() - t:.0f} s", flush=True)


if __name__ == "__main__":
    sys.exit(main())
