"""NetZero's industry structure floors from 2030 (docs/data/phase1.md section 117).

Scen_UC-IND's structure constraints keep each route's share of an industry's output at least a fraction of its base
share (TUC_Istruc_*: UC_COMPRD -share x output + the route's flows >= 0; 0.9 x in 2025, 0.85 x in 2050). BAU follows
the template's mix and never meets them; NetZero restructures, and three took UC slack in 2025-2060 (the fiftieth
NetZero, on the BAU's base year): the primary aluminium (TUC_Istruc_ALU-HHE: eight countries, 2025-2060), the inert
anodes (ALU-ANO: CH, UK, 2035-2060) and the mechanical pulp (PUP-MEC: ten countries, 2050). The published NetZero
never kept them: its UC slack was free (priced at 2222 since section 14). From 2030 their output coefficient is 0 in
NetZero (the floor bounds nothing), through a sheet of a scenario only NetZero reads, after Scen_UC-IND
(Scen_Z_DAC_Limit); until 2025 the template's floors hold, and BAU keeps them all.

    .venv/bin/python -m datapipe.build.netzero [--write]
"""
import argparse
import csv
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
VEDA, V5 = ROOT / "model" / "veda", ROOT / "model" / "v5"
BOOK = Path("SuppXLS") / "Scen_Z_DAC_Limit"
SHEET, TITLE = "NZ_Structure.csv", "NZ Structure"
RELAX = {"TUC_Istruc_ALU-HHE": "MALCAL", "TUC_Istruc_ALU-ANO": "MALCAL", "TUC_Istruc_PUP-MEC": "MPPPUP"}
YEARS = (2030, 2050)
REGIONS = ["AT", "BE", "BG", "CH", "CY", "CZ", "DE", "DK", "EE", "ES", "FI", "FR", "EL", "HU", "IE", "IS", "IT", "LT",
           "LU", "LV", "MT", "NL", "NO", "PL", "PT", "RO", "SE", "SI", "SK", "UK", "HR"]


def sheet() -> list[list[str]]:
    """the UC table: each floor's output coefficient 0 in YEARS, every region"""
    rows = [["", "~UC_Sets: R_E: AllRegions"], [],
            ["", "", "", "~UC_T: UC_COMPRD"], ["UC_N", "Cset: CN", "Year", *REGIONS]]
    for uc, com in RELAX.items():
        for y in YEARS:
            rows.append([uc, com, str(y), *["0"] * len(REGIONS)])
    return rows


def write_v5() -> Path:
    src, dst = VEDA / BOOK, V5 / BOOK
    dst.mkdir(parents=True, exist_ok=True)
    for f in src.glob("*.csv"):                          # the workbook's own sheets, as published
        if not (dst / f.name).exists():
            shutil.copy2(f, dst / f.name)
    with open(dst / SHEET, "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh, lineterminator="\n").writerows(sheet())
    book = json.loads((src / "_workbook.json").read_text())
    if not any(s["csv"] == SHEET for s in book["sheets"]):
        book["sheets"].append({"title": TITLE, "csv": SHEET})
    (dst / "_workbook.json").write_text(json.dumps(book, indent=1) + "\n")
    return dst / SHEET


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--write", action="store_true")
    a = p.parse_args(argv)
    if a.write:
        print(f"-> {write_v5()}: {len(RELAX)} structure floors at 0 from {YEARS[0]} in NetZero")
        return
    print("\n".join(",".join(r) for r in sheet()))


if __name__ == "__main__":
    sys.exit(main())
