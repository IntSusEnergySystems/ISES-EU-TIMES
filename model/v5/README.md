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
