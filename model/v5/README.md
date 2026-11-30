# model/v5 — the updated model (phase 1)

An overlay of `model/veda/` (the published JRC-EU-TIMES as CSV, the phase-0 reference): only the sheets the builders
of `datapipe/build/` change. In a changed workbook the template's replaced tables are switched off (their tag cell
emptied) and the builder's tables are in an added sheet, `Builder.csv`. `datapipe.build.vedatable.assemble` lays the
overlay over `model/veda/` into a full CSV tree for `datapipe/veda/csv2xlsx.py` and xl2times. Notes:
`docs/data/phase1.md`.

| Workbook | Builder | Tables |
|---|---|---|
| VT_EUReg_SUP_V2p0 | `datapipe/build/sup.py` | coal mining, coke ovens, pipelines (Eurostat 2015-2019) |
| VT_EUReg_ELC_V2p0 | `datapipe/build/elc.py` | district heating: EFF (2015-2019), heat output and fuel shares 2019-2023, PASTI 2019 |
| VT_EUReg_AGR_V2p0 | `datapipe/build/agr.py` | agriculture's demand, end-use and fuel shares (JRC-IDEES 2023, 2019, EU-27) |
| VT_EUReg_RSD_V2p0 | `datapipe/build/rsd.py` | the template recalculated (LibreOffice) with JRC-IDEES 2023's 2019 households, final and useful energy (EU-27); its own sheets' Veda tables |
| VT_EUReg_COM_V2p0 | `datapipe/build/com.py` | the template recalculated (LibreOffice) with JRC-IDEES 2023's 2019 tertiary final and useful energy, specific electricity and appliance stocks (EU-27) |
| VT_EUReg_IND_V2p0 | `datapipe/build/ind.py` | the template recalculated (LibreOffice) with Eurostat's 2019 industry balance (nrg_bal_c, in the old blast-furnace convention) and JRC-IDEES 2023's physical outputs |
| VT_EUReg_TRA_V2p0 | `datapipe/build/tra.py` | road transport (Python): stocks, mileages, efficiencies, occupancies by size class, demands (JRC-IDEES 2023, 2019, EU-27); new base-year battery-electric cars, buses, vans; rail, aviation, navigation, bunkers (efficiencies, shares, demands) |
| SysSettings | `datapipe/build/settings.py` | start year 2019, milestones 2019, 2020, 2023, 2025, 2030 ... 2060 (D1, D10) |
| SuppXLS/Scen_20_Demand_REF2016 | `datapipe/build/demand.py` | demand projection rescaled to the 2019 base-year demands (interim C1) |
| SuppXLS/Scen_FuelPrices_REF2016 | `datapipe/build/prices.py` | import/export prices 2019-2025 from the World Bank's real prices (interim G1) |
| SuppXLS/Scen_Power_from_JRC-IDEES-2015 | `datapipe/build/powerplants.py` | existing power and CHP plants' past investments, vintages to 2019 (JRC-IDEES 2023 PowerGen, EU-27; B3) |
| VT_EUReg_RSD_V2p0 (TechCool-RES), SubRES_TMPL/SUBRES_30_TECHS_HeatingCooling_Trans (INS-UPD_SpCool, RSD_SpCool) | `datapipe/build/cooling.py` (called by `rsd.py`) | residential air conditioners: capacity of the households with cooling (JRC-IDEES 2023, EU-27; CH, UK, NO, IS from neighbours), availability from the base year's useful cooling, for the base-year and new coolers and the heat pumps' cooling output (C7) |
