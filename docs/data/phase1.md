# Phase 1 — the 2019 base year: notes

Phase 1 of `docs/data/plan.md` (section 4): the base-year templates (`VT_EUReg_*`) rebuilt from 2019 statistics,
milestones 2020-2023/24 calibrated, driver-based demands, prices, 2030/2040/2050 policy → scenarios v5 BAU and
NetZero. Started while phase 0's last solves wait in nic6's queue (29 Nov 2026).

## 1. Where the base-year values come from

`scripts/template_anatomy.py` reads the original workbooks (`veda-model/`, with their formulas; the CSV copies in
`model/veda/` keep the values only) and lists, for each of the 292 Veda tables of the seven base-year templates and
BY_Trans, its range, its formula and constant cells, and the sheets its formulas read
(`docs/data/phase1_templates.csv`).

| Template | Veda tables | Formula cells | Fed by (sheets the formulas read) |
|---|---|--:|---|
| VT_EUReg_RSD (residential) | 91 FI_T, FI_Process, COMEMI | 14,740 | All Stock, "IDEES okt 2017 template", TechWaterHeat-RES, IDEES(ELC), HP-Stock, dwelling types |
| VT_EUReg_COM (tertiary) | 93 FI_T, FI_Process, COMEMI | 13,432 | IDEES, TechHeat/WaterHeat/Cook/Cool-COM, IDEES(ELC), Building stock, Entranze/BPIE areas |
| VT_EUReg_TRA (transport) | 20 FI_T, 7 FI_Process | 8,854 | Occupancy, kmPerVeh, 000Veh |
| VT_EUReg_SUP (supply) | 9 FI_T, 2 FI_Process, COMEMI | 1,397 | Copied Pivots (of Eurostat Dump: the old nrg_100a-110a, 2009-2013, indic_nrg codes) |
| VT_EUReg_ELC (power) | 3 FI_T, 3 FI_Process, COMEMI | 1,160 | distHeat for VEDA |
| VT_EUReg_AGR (agriculture) | 3 FI_T, 2 FI_Process, COMEMI | 901 | IDEES |
| VT_EUReg_IND (industry) | 34 FI_T, 3 FI_Process, PRCCOMEMI | 598 | Demands_Sources (mostly values) |
| BY_Trans | 14 TFM_INS | 1,514 | HYD-PHS data comparison, HYDRO_CAP_ACTBND, TimeSlices |

So the base year is JRC-IDEES (an October 2017 edition, base 2010-2015) for the buildings and agriculture, old-format
Eurostat balances for supply, and own sheets for transport and power. JRC-IDEES 2023 (2000-2023, already linked:
`data/raw/pypsa-wal/jrc_idees/2023-v1`) and Eurostat `nrg_bal_c` 2010-2024 (`data/sources/eurostat/`) cover 2019
directly, but in other layouts (JRC-IDEES 2023 by country and sector workbook; `nrg_bal_c` with `nrg_bal` × `siec`
codes instead of `indic_nrg` × product codes).

## 2. Approach

Per template, a builder (`datapipe/build/<template>.py`) that writes the values of its Veda tables into the CSV
tables of `model/veda/`, from the sources of `data/sources/`:

1. Reproduce first: the builder fed the template's own inputs (its IDEES and Eurostat sheets, as CSV) must give
   the published values (the phase-0 comparison, table by table): the template's formula logic re-implemented and
   tested.
2. Then switch the inputs to the 2019 sources, with the mapping tables (Eurostat `nrg_bal` × `siec` → TIMES
   commodity × sector: B1; JRC-IDEES 2023 sheets → the template's IDEES layout).
3. Periods: base year 2019, milestones 2019, 2020, 2023, 2025, 2030, 2035, 2040, 2045, 2050, 2060 (D10), in
   SysSettings; the calibration milestones 2020-2023 bounded by statistics (B1).

Order (the plan's priorities): SUP and ELC (smallest, balance-driven: B1, B3, B8), then RSD/COM/AGR (IDEES-driven:
B4, B5), TRA (B7), IND (B6).
