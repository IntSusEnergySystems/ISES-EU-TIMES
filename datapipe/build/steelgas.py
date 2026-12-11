"""No new steel-gas power plants where no steel gas is made (docs/data/phase1.md section 118).

The power plants on the steel works' gases (EUSTIIS*: blast-furnace gas, its top-gas-recycling variant ELCBFT, with
or without CO2 capture) may be built in every region. In the fifty-first NetZero, Norway (no blast furnace) built
0.11 GW of EUSTIISGASCS101 by 2060, counted towards its dispatchable capacity, and fed it with dummy gas (ELCBFT,
2.3 PJ of IMPNRGZ in 2050-2060). Their new capacity is now 0 (NCAP_BND UP, every period) in the regions whose blast
furnaces have no stock (IIS's IISBLAFUR00 STOCK in the recalculated sheet), through a sheet of Scen_ZIETASSUMPTIONS
(read by BAU and NetZero, after the SubRES); existing plants keep their stock.

    .venv/bin/python -m datapipe.build.steelgas [--write]
"""
import argparse
import csv
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
VEDA, V5 = ROOT / "model" / "veda", ROOT / "model" / "v5"
BOOK = Path("SuppXLS") / "Scen_ZIETASSUMPTIONS"
SHEET, TITLE = "SteelGas.csv", "Steel gas"
PLANTS = "EUSTIIS*"
IIS = Path("VT_EUReg_IND_V2p0") / "IIS.csv"
IIS_HEADER = 53
MODEL = ["AT", "BE", "BG", "CH", "CY", "CZ", "DE", "DK", "EE", "EL", "ES", "FI", "FR", "HR", "HU", "IE", "IS", "IT",
         "LT", "LU", "LV", "MT", "NL", "NO", "PL", "PT", "RO", "SE", "SI", "SK", "UK"]


def without_furnaces(iis: Path | None = None) -> list[str]:
    """the model's regions whose blast furnaces (IISBLAFUR00) have no stock"""
    p = iis or (V5 / IIS if (V5 / IIS).exists() else VEDA / IIS)
    rows = list(csv.reader(open(p, newline="", encoding="utf-8")))
    head = rows[IIS_HEADER - 1]
    stock = next(r for r in rows[IIS_HEADER:] if len(r) > 4 and r[2] == "IISBLAFUR00" and r[3] == "STOCK")
    val = lambda c: float(stock[head.index(c)]) if head.index(c) < len(stock) and stock[head.index(c)].strip() else 0.0
    return [c for c in MODEL if c in head and val(c) <= 1e-6]


def sheet(regions: list[str]) -> list[list[str]]:
    """an insert table: NCAP_BND UP 0 for the steel-gas plants in `regions`, extrapolated to every period (option 5)"""
    return [["", "~TFM_INS"], ["", "TimeSlice", "LimType", "Attribute", "Year", "Pset_PN", *regions],
            ["", "", "UP", "NCAP_BND", "2019", PLANTS, *["0"] * len(regions)],
            ["", "", "UP", "NCAP_BND", "0", PLANTS, *["5"] * len(regions)]]


def write_v5() -> list[str]:
    regions = without_furnaces()
    src, dst = VEDA / BOOK, V5 / BOOK
    dst.mkdir(parents=True, exist_ok=True)
    for f in src.glob("*.csv"):                          # the workbook's sheets (INS: nuclear.py's overlay, if any)
        if not (dst / f.name).exists():
            shutil.copy2(f, dst / f.name)
    with open(dst / SHEET, "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh, lineterminator="\n").writerows(sheet(regions))
    book = json.loads(((dst if (dst / "_workbook.json").exists() else src) / "_workbook.json").read_text())
    if not any(s["csv"] == SHEET for s in book["sheets"]):
        book["sheets"].append({"title": TITLE, "csv": SHEET})
    (dst / "_workbook.json").write_text(json.dumps(book, indent=1) + "\n")
    return regions


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--write", action="store_true")
    a = p.parse_args(argv)
    regions = write_v5() if a.write else without_furnaces()
    print(f"{SHEET}: no new {PLANTS} in {len(regions)} regions without blast furnaces: {', '.join(regions)}")


if __name__ == "__main__":
    sys.exit(main())
