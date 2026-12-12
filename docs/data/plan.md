# Updating and automating the input data of JRC-EU-TIMES — plan

Status: plan (28 November 2026). Prototype downloads already in place: `datapipe/eurostat.py` (8 Eurostat
datasets, 2010-2024/25), `scripts/data_inventory.py` (inventory of the model's inputs). Decisions are marked
**[D#]** and gathered in section 7; all were taken on 28 November 2026: **base year 2019** with milestones 2020,
2023 and every 5 years to 2050 (+2060; revised by D12 on 12 December: 2019, 2023, 2025, then every 5 years, 2020 dropped), **rebuild from the Veda workbooks** (xl2times), **own driver-based demand
projections**, **technology-data + DEA**, fuel prices from futures then the EU Reference Scenario 2020, **BAU = laws
in force**, JRC's hurdle rates kept for now.

## 1. Why, and what "the data" are

JRC-EU-TIMES as published (JRC, 2019; Veda 2.0 port by KanORS/E4SMA) describes the energy system of EU-28 + CH,
IS, NO (31 regions; 6 Balkan regions defined but switched off) from a **2010 base year**, calibrated on 2012 and
2016, with projections to 2060 in 9 (BAU) or 11 (NetZero) periods and **12 timeslices** (4 seasons × day, night,
peak). Its inputs are 85 DD files per case (1.9 million records), written by Veda from 148 Excel workbooks
([KanORS-E4SMA/EU_TIMES_Veda2.0](https://github.com/KanORS-E4SMA/EU_TIMES_Veda2.0)): seven base-year templates
(`VT_EUReg_{AGR,COM,ELC,IND,RSD,SUP,TRA}`), 40 technology files (`SubRES_*`), 103 scenario files (`Scen_*`). The
inventory of what each DD file sets is `docs/data/inventory_JRC_BAU.csv` (`scripts/data_inventory.py`).

Where the data come from, as the model's own notes say (`__README` of the Veda repository): energy-service demands,
fuel prices and building-stock projections from the **EU Reference Scenario 2016**; the existing power and CHP
fleet from **JRC-IDEES 2015**; renewable potentials from **ENSPRESO** (2019); technology costs and learning from
**ETRI 2014**; buildings from the **FORECAST** reference; variable-RES integration from an hourly model run outside
TIMES on **EMHIRES** (30 weather years), turned into surplus curves per timeslice (`SepDb-ZIET_VAR`, 229,000 records,
the largest file); 2030 targets of 2018-19 (32 % RES, 32.5 % EE, -40 % CO2, ESR 2016 proposal).

Everything has moved since: statistics now reach 2024 (Eurostat balances, published June 2026), JRC-IDEES 2023
covers 2000-2023, the 2030 targets are Fit for 55 (-55 % net GHG, RED III 42.5 %, EED recast 11.7 % with caps of
992.5 Mtoe primary / 763 Mtoe final, ESR 2023/857 national targets), the 2040 target (-90 %) is law (Reg. (EU)
2026/667), ETS2 starts in 2028, the truck CO2 standards exist (2024/1610) and the car standards are being revised.

**How far the model is from what happened** (first comparison, `data/sources/eurostat/nrg_bal_c.parquet` vs the
`JRC_BAU_v4` results; 29 countries without UK and CH; definitions not yet aligned, see B1):

| TWh | 2010 Eurostat / model | 2016 Eurostat / model | 2020 Eurostat / model | 2023 Eurostat |
|---|--:|--:|--:|--:|
| Final energy (all sectors) | 11,580 / 11,819 | 10,852 (2015) / – | 10,572 / 10,859 | 10,469 (2024) |
| Industry | – | 2,866 / 2,398 | 2,793 / 2,441 | 2,589 |
| Transport | – | 3,315 / 4,153 | 2,986 / 4,543 | 3,313 |
| Residential | – | 2,997 / 2,540 | 2,957 / 2,317 | 2,717 |
| Commercial | – | 1,540 / 1,357 | 1,435 / 1,249 | 1,400 |
| Agriculture | – | 297 / 306 | 335 / 309 | 314 |

The totals are close in the base year, the sectors are not: the model's transport includes international bunkers
(Eurostat's `FC_TRA_E` does not), and blast furnaces, own use and CHP heat are booked differently. Aligning these
definitions is the first work item (B1): without it neither a recalibration nor a validation means anything.

## 2. Principles and the choices already made

1. **One pipeline, from the source to the run folder, rerun at will.** Each source has a fetcher (`datapipe/<source>.py`)
   that writes tidy tables to `data/sources/<source>/` with a provenance record (what was asked, when, which
   release: `<dataset>.json`) and caches the raw answers under `data/raw/`. Builders turn the tables into the
   model's input tables (`datapipe/build_<item>.py`: the CSV versions of the Veda workbooks, in the model's units and
   names), xl2times turns those into DD files, and a scenario of the studio (`scenarios/JRC_*_v5.toml`) runs them; the
   pre-run checks (studio C01-C10), the Sankey's balance and a comparison with the statistics gate each step. *Why:* every number traceable to a source and a date, every step testable, and the published
   model kept as the reference it is.
2. **The model is rebuilt from its Veda workbooks, kept as text** (decided, **[D2]**). The 148 workbooks of
   [EU_TIMES_Veda2.0](https://github.com/KanORS-E4SMA/EU_TIMES_Veda2.0) are converted to CSV (one file per table:
   `scripts/xlsx2csv.py` gives one file per sheet; a VedaTL-aware split per tag `~FI_T`, `~TFM_INS`, `~UC_T`... is the
   next step) and versioned in git; an open VedaTL parser, **xl2times** (etsap-TIMES), generates the DD and RUN files
   from them; TIMES-OS runs them. The data pipeline then writes its values into those tables, not into DD files, so
   that data and structure (new technologies, commodities, the 2019 base year) are edited the same way, as text.
   *Gate before any data change* (phase 0): the regenerated model must be the published one — the same DD content
   (`scripts/dd2parquet.py` on both, compared parameter by parameter) and the same objective with TIMES-OS. Where
   xl2times does not read a feature of this model, either it is extended (an open project), or the feature is
   written by our own converter for those tables; a one-off Veda import remains possible to cross-check.
   *Why this route* (the user's choice over overlays): the base-year move to 2019 rebuilds the base-year templates
   anyway, and a model kept as text tables is reviewable and diffable as a whole.
3. **Snakemake for the data pipeline**, as in pypsa-wal: a DAG of fetch → build → write rules, partial reruns, the
   same tool the group already uses. The studio stays the tool for scenarios and runs; the pipeline's last rule
   writes the model's CSV tables, then xl2times the DD files a scenario of the studio runs.
4. **Reuse pypsa-wal, do not depend on it.** Its data (3.1 GB, full Europe: Eurostat balances to 2024, JRC-IDEES
   2023, powerplantmatching 0.8.1, technology-data v0.14.0, ENSPRESO biomass, ERA5 cutouts 2010/2013, ENTSO-E/OPSD
   load, ERA5 HDD and runoff 1941-2023, CO2Stop, SciGRID gas, SFOE Swiss balances) is read from
   `/sylvain/git/pypsa-wal/data` when present, else downloaded from the same URLs (its `data/versions.csv`, the
   `data.pypsa.org` mirror). Its scripts are adapted, not imported (they are written for PyPSA's nodes and
   carriers): the logic of `build_eurostat_balances.py`, `build_energy_totals.py`,
   `build_industrial_production_per_country.py`, `build_heat_totals.py`, `build_powerplants.py`,
   `build_renewable_profiles.py`, `determine_availability_matrix.py`, `build_biomass_potentials.py`,
   `build_co2_sequestration_potentials.py` carries over.
5. **Units at the edges**: sources stay in their units in `data/sources/`; builders convert to the model's (PJ,
   MEUR2010...) and say so; the studio shows TWh (`studio/units.py`). **Currency**: the model is in EUR2010 (`EUR10`);
   every cost is converted with the Eurostat HICP/GDP deflator (`prc_hicp_aind` / `nama_10_gdp`), the deflator and
   base year stated in the builder.
6. **Statistics win over projections for the past.** The base year is 2019 (decided, **[D1]**: the last year
   before COVID and the energy crisis, covered by JRC-IDEES 2023, by Eurostat for all countries but CH, and still by
   Eurostat for the UK); 2020-2023/24 are calibration milestones from the statistics; projections start after.
7. **Each item is updated, run, checked and compared before the next one** (a v5a, v5b... chain of scenarios in the
   studio), so that a change in results can be attributed.

## 3. Item by item

Legend — *Now*: the DD files and parameters, the source and vintage; *Issues*: what the corrections v2-v4 and the
checks found; *Update*: proposed source(s); *How*: automation route; *Effort*: S (days), M (weeks), L (months);
*Prio*: 1 first.

### A. Structure and time

| # | Item | Now | Issues | Update | How | Effort | Prio |
|---|---|---|---|---|---|---|---|
| A1 | Regions | 31 active (EU-28 + CH, IS, NO), 6 Balkan inactive | UK out of the EU since 2020; Eurostat has no CH and stops UK in 2019 | keep the 31; UK from DESNZ (DUKES, ECUK), CH from SFOE (pypsa-wal rule), IS/NO from Eurostat | fetchers `ukgov.py`, `sfoe.py` | M | 1 |
| A2 | Periods and base year | base 2010; 2012, 2016 calibration; BAU 9 periods, NZ 11 | the historic periods are projections today (see section 1) | base year 2019 (decided **[D1]**); milestones 2019, 2020, 2023, 2025, 2030, 2035, 2040, 2045, 2050, 2060 (decided **[D10]**) | SysSettings (`TimePeriods`), base-year templates rebuilt (B1-B8) | L | 1 |
| A3 | Timeslices | 12 (season × D/N/P; peak ≈ 1 % each) | too coarse for VRES integration (strategy later, as agreed) | keep for now; prepare the hourly data any future strategy needs (F1-F3) | — | — | (later) |
| A4 | Discount rates | `sepdb-zietassumptions_drate.dd` (NCAP_DRATE, 101,658 records: technology-specific hurdle rates), G_DRATE 5 % | hurdle rates of 2016 | **[D7]** keep JRC's sector hurdle rates, or country WACC for power (EU country WACC dataset, Climatic Change 2021; AURES II; IRENA 2023; Steffen et al. 2025, Scientific Data), with the EU RS 2020 hurdle rates (its section 2.6.1) as the reference | builder from a small CSV | S | 3 |

### B. Base year, calibration, existing stock

| # | Item | Now | Issues | Update | How | Effort | Prio |
|---|---|---|---|---|---|---|---|
| B1 | Energy balance mapping | `base.dd` (VDA_FLOP, ACT_BND, PRC_RESID of supply and sector "fuel tech" processes `*00`), `zatemp_calibration.dd` (COM_BNDPRD, FLO_BND, NCAP_AFA for 2012-2016) | forced production thrown away (C2); demand vs stock gaps (C6/C8); sector definitions not those of Eurostat | a mapping table Eurostat `nrg_bal` × `siec` → TIMES commodity × sector (and JRC-IDEES end uses below it), with bunkers, own use, blast furnaces, non-energy use explicit; then the 2019 base year and the calibration milestones 2020-2023/24 built from it | `datapipe/eurostat.py` (done) + `build_calibration.py`; pypsa-wal `build_eurostat_balances.py` | M | 1 |
| B2 | Transformation efficiencies and losses | `zusetrneff_from_eurostat.dd` (COM_IE, ACT_EFF of grids) | Eurostat 2010-2012 | regenerate from `nrg_bal_c` (losses, own use) for 2016-2024 | builder | S | 2 |
| B3 | Power and CHP fleet | `base.dd` PRC_RESID, `power_from_jrc-idees-2015.dd` (NCAP_PASTI, CAP_BND, NCAP_AFA, ACT_EFF, NCAP_CHPR) | CHP vintages above 100 % (C4, still 9 in v4: checks C07) | JRC-IDEES 2023 power module (EU-27; units by vintage), powerplantmatching (all 31 countries, dates in/out, efficiencies; 0.9.1 of Oct 2026, pypsa-wal has 0.8.1), Eurostat `nrg_inf_epc` and `nrg_bal_peh` (2024) for totals, Ember (API, CC BY 4.0) and IRENA capacity statistics 2026 as cross-checks; JRC-PPDB-OPEN (2019) is stale | `build_powerplants.py` logic; vintage = DateIn | M | 1 |
| B4 | Building stock | `newhouses_and_retrofits.dd` (COM_PROJ of floor area/dwellings, NCAP_PASTI, CAP_BND), `32_`, `31_` buildings | used at a fixed rate (NCAP_AF FX): demand cuts do nothing (v4, Iceland) | JRC-IDEES 2023 residential/tertiary (stock, floor area, useful energy by end use), EU Building Stock Observatory (2026 refresh), Hotmaps; FORECAST replaced by own projection or EU RS 2020 | fetcher `jrc_idees.py`; BSO bulk XLSX → CSV | M | 2 |
| B5 | Heating, cooling, appliances stock | `base.dd` PRC_RESID/NCAP_AFA of `R_ES-*`, `C_ES-*`, appliances | base-year stock below demand (C6; check C03 finds 33 cases); cooling availability of 2-5 h/yr (C7; check C04) | JRC-IDEES end-use stock and useful energy; Eurostat `nrg_d_hhq` (end uses, 2010-2024); availability (AFA) from useful energy / capacity, cooling hours from ERA5 cooling degree days | builder; checks C03/C04 as tests | M | 1 |
| B6 | Industry | `base.dd` industry processes, `uc-ind.dd` (structure UCs `TUC_Istruc_*`), production demands (IIS, ICM, IPL...) | demands no plant can make (C8: NO/LV steel, SE paper...); industry structure UCs relaxed (v3) | JRC-IDEES 2023 industry (production in kt by process, energy by process, 2000-2023), GEM steel/cement trackers (pypsa-wal), Eurostat `sts_inpr_a` (index to 2025), EUROFER/CEPI for 2024-25 | adapt `build_industrial_production_per_country.py` | M | 2 |
| B7 | Transport fleets and activity | `20_techs_tra.dd` (existing vehicles), `tra_*.dd` (EV/PHEV sales shares, CO2 targets), demands in Mpkm/Mtkm | transport 25-50 % above Eurostat in 2016-2020 (definitions to check, then data) | JRC-IDEES 2023 transport (activity, stock, efficiency by mode, 2000-2023), Eurostat `road_eqs_carpda` (stock by fuel, 2025), aviation/maritime extension of JRC-IDEES 2024 | fetchers + builder | M | 2 |
| B8 | Primary production, refineries, reserves | `base.dd` MIN*, `refineries_lim.dd`, `50_shalegas.dd`, `MINGASRSV*` | Norwegian gas extracted at no marginal cost (degenerate surplus, 4.5) | Eurostat `nrg_bal_c` PPRD; reserves from national/BGR data; refinery capacities (Concawe, GEM) | builder | S | 3 |

### C. Demand drivers and projections

| # | Item | Now | Issues | Update | How | Effort | Prio |
|---|---|---|---|---|---|---|---|
| C1 | Energy-service demands | `20_demand_ref2016.dd` (COM_PROJ of 55 demands, data years 2010-2050), `demand_com-fr.dd` (COM_FR load shares), `demand_elastpar.dd` (NZ elasticities) | EU RS 2016; past periods are projections | **[D3]**: EU RS 2020 sector activity rescaled to the 2023 statistics, or own driver-based projection (EUROPOP2023 `proj_23np`, GDP from the 2024 Ageing Report or `nama_10_gdp` + growth, activity elasticities per demand); the 2040 impact assessment (S2/S3) as a policy variant | `build_demands.py` from drivers; JRC-IDEES for 2023 levels | M | 1 |
| C2 | Building heat/cool forecasts | `forecastdelheat*.dd` (UC_FLO, VDA_FLOP: FORECAST reference) | FORECAST 2016 | own projection: stock (B4) × specific demand, HDD/CDD trend (Eurostat `nrg_chdd_a` 1980-2025, ERA5 HDD per country 1941-2023, pypsa-wal) | builder | M | 2 |
| C3 | Degree days and seasonal availability | `hdd.dd` (NCAP_AFA/AFC of heating devices by country) | source of the near-zero cooling availabilities (C7) | recompute from ERA5 HDD/CDD (pypsa-wal) and Eurostat `nrg_chdd_a` | builder | S | 1 |

### D. Technologies

| # | Item | Now | Issues | Update | How | Effort | Prio |
|---|---|---|---|---|---|---|---|
| D1 | Power plants (new) | `11_techs_power.dd`, `12_techs_powerlowaf.dd`, `00_nuc-eu.dd` | ETRI 2014 costs (PV, wind, batteries far too high today); ETRI has no newer edition | **[D4]** PyPSA technology-data (v0.16.0 of Nov 2026; pypsa-wal has v0.14.0; 2025-2050, a source cited per value: DEA, JRC, NREL...), the DEA catalogues directly (electricity & district heat Aug 2026, individual heating and industrial process heat Apr 2026, renewable fuels 2026, CCS Apr 2024); nuclear from the Commission's PINC 2026 | `build_technologies.py`: a mapping TIMES process → technology-data name (pypsa-wal's `config/input_parameters_for_models.csv` already maps 140 TIMES names) | M | 1 |
| D2 | CHP and industrial boilers | `10_techs_chp_sup_ind.dd`, `13_techs_ind-chp-boiler.dd` | same vintage | technology-data / DEA (district heating, industrial process heat) | same builder | M | 2 |
| D3 | Heating and cooling devices | `30_techs_heatingcooling.dd` (215,000 records) | 2014 heat-pump costs and COPs | DEA individual heating, technology-data; COP by climate from ERA5 temperatures | same builder | M | 2 |
| D4 | Retrofits | `31_`, `32_` buildings | — | JRC-IDEES / BSO renovation costs, Hotmaps | builder | M | 3 |
| D5 | Vehicles | `20_techs_tra.dd` (124,000 records) | 2014 battery costs | technology-data transport, ICCT, JRC; truck CO2 standard | builder | M | 2 |
| D6 | Hydrogen and P2X | `15_techs_hydrogen.dd`, `p2g.dd`, `z_electrolysers_ncapafa.dd` | — | technology-data, DEA renewable fuels, IEA Global Hydrogen Review 2026, EU Hydrogen Bank auction results (3rd auction May 2026: ~1.1 GW); salt caverns (Caglayan et al. 2020, pypsa-wal) | builder | S | 2 |
| D7 | Storage | `14_techs_storage.dd`, `uc_storage.dd`, `hydrogenustore.dd` | — | technology-data, DEA storage; H2 salt caverns (pypsa-wal) | builder | S | 2 |
| D8 | CCUS and DAC | `23_techs_ccus.dd`, `z_dac_*.dd` | — | technology-data, DEA carbon capture | builder | S | 2 |
| D9 | Biorefineries | `22_techs_biorefineries.dd` | — | technology-data biofuels | builder | S | 3 |

### E. Resources and potentials

| # | Item | Now | Issues | Update | How | Effort | Prio |
|---|---|---|---|---|---|---|---|
| E1 | Wind, solar, hydro potentials | `uc_elcpot.dd` (UC_CAP/UC_ACT per country, ENSPRESO), `uc_elcpot_wind_high.dd` | ENSPRESO 2019 assumptions | ENSPRESO onshore wind 2nd edition (JRC, Feb 2026, road- and grid-constrained) if its data are public, else ENSPRESO 2019; recomputed with atlite on ERA5 + CORINE/Natura/GEBCO/EEZ (pypsa-wal `determine_availability_matrix.py`) for consistency with the profiles; rooftop PV from the JRC building-level study (Nature Energy 2026: ~2.3 TWp upper bound); offshore by sea basin vs the EU offshore goals (111 GW in 2030, ~317 GW in 2050) | adapt pypsa-wal rules to the 31 countries (CY, MT, IS missing there) | M | 2 |
| E2 | Biomass | `biopot_biom16_forestbau.dd` (BIOM16) | — | ENSPRESO biomass (pypsa-wal; still the only EU-wide potential dataset), the JRC Biomass Mandate reports (2023, 2025 brief on 2012-2022 flows) to calibrate base-year supply | adapt `build_biomass_potentials.py` | S | 2 |
| E3 | Hydro | capacities in `base.dd`, seasonality in AF by timeslice | — | EIA/Eurostat capacities, ERA5 runoff 1941-2023 (pypsa-wal) for seasonal shares | builder | S | 3 |
| E4 | Geothermal | `AU_ELC_GEOMIN` (UC), geothermal heat | base-year use above the cap (v3: IS, AT, FR) | Eurostat geothermal production; EGEC | builder | S | 3 |
| E5 | CO2 storage | `uc_co2storage_300.dd`, `limccus.dd`, `killsnkco2_11ms.dd` | — | CO2StoP (2020, the only EU-wide inventory; open ZIP: KML + CSV; pypsa-wal) as an upper bound; Net-Zero Industry Act Art. 23 (50 Mt/yr injection by 2030); ~250 Mt/yr by 2040 in the 2040 impact assessment | builder | S | 2 |

### F. Variable renewables and time (data only; the strategy comes later)

| # | Item | Now | Issues | Update | How | Effort | Prio |
|---|---|---|---|---|---|---|---|
| F1 | VRES integration (surplus curves) | `sepdb-ziet_var*.dd` (229,000 + 14,000 records: UC_FLO/UC_ACT by timeslice, fitted on EMHIRES with 5 h of storage) | EMHIRES and fleet of 2016; the method itself is what the later strategy will revisit | **for now**: assemble hourly capacity factors (the Copernicus C3S energy dataset, ERA5-based, Europe 1979-present, national and NUTS2, CC BY: the natural successor of EMHIRES, which has none; or atlite on the pypsa-wal cutouts 2010, 2013) and hourly load (ENTSO-E transparency API with a token, OPSD, synthetic 1941-2023) per country; ENTSO-E's PECD (3.1 in TYNDP 2024, 4.x in ERAA) as a cross-check; so that any option (refit the curves, more timeslices, soft-link with PyPSA through TIMES_PyPSA) can start from the same data | pypsa-wal `build_renewable_profiles.py`, `build_electricity_demand.py` | M | 3 |
| F2 | Timeslice shares and load shapes | `G_YRFR` (12 slices), `demand_com-fr.dd` (COM_FR) | 2010-era load shapes | recompute from hourly load and heat profiles (BDEW) | builder | S | 3 |
| F3 | Peak and adequacy | `NCAP_PKCNT`, COM_PEAK, `LowAF_*` (peak term with dummies left in v4) | the LowAF peak term needs dummies in LU/EE/DK 2016 | from ENTSO-E ERAA 2024 adequacy data | builder | S | 3 |

### G. Prices and trade

| # | Item | Now | Issues | Update | How | Effort | Prio |
|---|---|---|---|---|---|---|---|
| G1 | Fuel import prices | `fuelprices_ref2016.dd` (IRE_PRICE) | RS 2016 (no 2021-23 crisis) | **[D5]** history from the World Bank CMO (monthly, free; pypsa-wal rule) and Eurostat import prices; projections from EU RS 2020 (free, pre-crisis), IEA WEO 2026 (fossil prices only in the paid extended dataset), or TTF/Brent futures to 2030 + RS 2020 after | `worldbank.py`, a projection CSV | S | 1 |
| G2 | Delivery costs, taxes | `fuelprices-deliv.dd` (FLO_DELIV), COM_TAXNET | — | Eurostat end-user prices `nrg_pc_204/205/202/203` minus wholesale | builder | S | 3 |
| G3 | Extra-EU trade, gas routes | `40_trade-extraeu.dd`, `41_`, `42_`, `01_/02_tradeparameters.dd` | Russian pipeline gas still a cheap option | GEM Europe Gas Tracker, SciGRID_gas (pypsa-wal), LNG terminal capacities; Russian imports per REPowerEU | builder + **[D6]** (policy) | M | 1 |
| G4 | Electricity grid | `x-yesgrid_*.dd`, `x-nationalgrids.dd` (DC flow, N-1), interconnector bounds | TYNDP 2016-2018 | TYNDP 2024 scenario package and reference grid (Jan 2025, CC BY 4.0; electricity and H2, 2030/2040/2050), ERAA 2024/2025 NTCs, TYNDP 2026 when final; OSM grid (pypsa-wal) for the national grids | fetcher for ENTSO-E data (token for the transparency platform) | M | 2 |

### H. Policy and emissions

| # | Item | Now | Issues | Update | How | Effort | Prio |
|---|---|---|---|---|---|---|---|
| H1 | Emission factors | `emisco2.dd` (FLO_EMIS, VDA_EMCB) | — | keep (IPCC 2006); check against the UNFCCC inventory (`env_air_gge`, 2024) for 2016-2023 | test, not an update | S | 3 |
| H2 | 2030 targets | `eu-ren_target2030bis.dd` (32 % RES), `uc_eep_32_5_via_gec.dd` (EE), `co2targetets_2030.dd`, `co2target_nonets_2030.dd` | 2018 targets | RED III 42.5 %, EED recast caps (992.5 / 763 Mtoe), ETS -62 % (2005), ESR 2023/857 national targets, ETS2 from 2028 | small CSVs of targets → UC right-hand sides | S | 1 |
| H3 | Long-term CO2 | `co2_040.dd` (BAU), `co2_100.dd` (NZ) | — | 2040 -90 % net (85 % domestic), 2050 net zero; BAU = current policies | UC RHS | S | 1 |
| H4 | Transport standards and EV sales | `tra_co2_target.dd`, `tra_evphev_newsalesbase.dd`, `tra_scenarios.dd` | 2019 car standards | cars/vans 2023/851 (as amended: **[D6]**), trucks/buses 2024/1610 | UC RHS | S | 2 |
| H5 | Coal and nuclear policies | `kill_coalphaseout2030.dd`, `enuc_*.dd`, `enuc40_tlife.dd`, `enfr_extend.dd` | 2019 decisions | Beyond Fossil Fuels coal-exit dates (Sept 2026), current nuclear decisions (DE closed 2023, BE extension, new builds), the Nuclear Illustrative Programme 2026 | small CSVs → CAP_BND/NCAP_BND | S | 1 |
| H6 | 2020 RES target | `eu-ren_target2020.dd` (104,000 records) | historic now | replace by calibration to the 2020 statistics (B1) | — | S | 1 |
| H7 | Other UCs (SET plan "ZIET" assumptions, heat-pump caps, storage, coal limits) | `zietassumptions.dd`, `uc_heatpumps_*.dd`, `uc_storage.dd`, `uc_limitcoal.dd`, `uc-elc.dd`, `uc_rsd-com.dd`, `uc-biofuel.dd`... | v3 relaxed 45-66 of them where they could not be met | review one by one: keep, update or drop; the checks gain one per UC family (feasibility in the base years) | review | M | 2 |

### I. What the corrections v2-v4 become

C1 (UC slack cost), C2 (no production floors), C4 (CHP efficiencies), C6/C8 (stocks and demands) are data fixes:
in the new pipeline they disappear as such, because the data they fix are regenerated (B1, B3, B5, B6); the
pre-run checks C01-C10 stay, as tests that every v5 scenario must pass (C01, C02 errors: zero; C03, C06, C07:
zero or explained).

## 4. Phases

| Phase | Content | Done when |
|---|---|---|
| 0 *(in progress: `docs/data/phase0.md`)* | (a) The workbooks as text: the 148 Veda workbooks to CSV in git, per VedaTL table; (b) xl2times regenerates the published DD files from them (or our converter for what it does not read); (c) pipeline skeleton: Snakemake, fetchers for Eurostat (done), JRC-IDEES 2023, SFOE, DESNZ, World Bank, pypsa-wal data reuse; provenance; (d) `datapipe/validate.py` (model vs statistics, B1 definitions) | the regenerated published BAU and NetZero give the same DD content and objective as today; `snakemake data` rebuilds `data/sources/` from nothing |
| 1 | Base year 2019: the base-year templates (`VT_EUReg_*`) rebuilt from 2019 statistics — balances (B1, B2), power fleet (B3), buildings (B4, B5), industry (B6), transport (B7), supply (B8) — with the milestones 2023 (detailed) and 2025 (on 2024's totals until 2025 is published) calibrated (D12); driver-based demands (C1-C3); prices (G1); 2030/2040/2050 policy (H2, H3, H5, H6) → scenarios `v5` BAU and NetZero | 2019 and 2023 within a few % of the statistics (2025 against 2024's totals; D12) by sector, fuel and country; checks clean; BAU and NZ solved without dummies or penalties |
| 2 | Technologies (D1-D9: technology-data + DEA), potentials (E1-E5), trade and grid (G3, G4), transport standards (H4), the other UCs (H7) | each item's change run and explained |
| 3 | Time resolution and VRES integration (strategy to be decided, as agreed), from the hourly data prepared in F1-F3 | — |
## 5. Validation

- Backcast: model 2016/2020/2023 vs Eurostat by sector × fuel × country (the table of section 1, automated:
  `datapipe/validate.py`, a page of the dashboard), with the definitions of B1.
- The pre-run checks of the studio on every scenario; the Sankey's balance (no energy from nowhere); the
  dummy-import and UC-slack use of every run (v4 standards: none, or listed).
- Each item's effect on the results, item by item (phase 1-2 chain).

## 6. Side tracks

- **TIMES_PyPSA** (`/sylvain/git/TIMES_PyPSA`): its `.vd` reader and annualisation could feed the validation; its
  soft-link (TIMES demands into PyPSA) is one of the options for phase 3.
- **A one-off Veda import** of the CSV-regenerated workbooks, if a Veda licence is at hand: a second check of phase 0.
## 7. Decisions (all taken on 28 November 2026)

| # | Decision | Options | Status |
|---|---|---|---|
| D1 | Base year | keep 2010 and recalibrate / move to 2019 / move to 2023 | **decided: 2019** |
| D2 | Build route | overlays on the published DD / rebuild from the Veda workbooks (xl2times) / both | **decided: rebuild from the workbooks** |
| D3 | Demand projections | EU RS 2020 rescaled / own driver-based / 2040 impact assessment | **decided: own driver-based** (EUROPOP2023, GDP, elasticities; RS 2020 as a cross-check) |
| D4 | Technology data | technology-data (+DEA) / DEA only / keep JRC and fix outliers | **decided: technology-data + DEA** |
| D5 | Fuel prices | RS 2020 / IEA WEO (paid) / futures to 2030 then RS 2020 | **decided: World Bank history, TTF/Brent futures to ~2030, RS 2020 trends after; a high-price variant** |
| D6 | Policy definitions | which instruments are in BAU (current policies) and in NZ: car standards as amended?, ETS2 from 2028?, Russian gas excluded? | **decided: BAU = laws in force at a cut-off date** (Fit for 55, ETS2 from 2028, HDV standards, car standards as in force then, REPowerEU: no Russian gas); NZ adds -90 % 2040 and net zero 2050 |
| D7 | Discount rates | JRC hurdle rates / country WACC / one social rate | **decided: keep JRC's hurdle rates in phase 1**, revisit in phase 2 |
| D8 | Weather years | one, several, or a long series (ERA5 1941-2023) | default taken (no objection): 30 years for degree days, 2010 + 2013 for profiles until phase 3 |
| D9 | UK and CH sources | DESNZ and SFOE / keep the old data | default taken (no objection): DESNZ and SFOE (Eurostat covers the UK in 2019, the new base year) |
| D10 | Milestone years | e.g. 2019, 2020, 2023, 2025, 2030, 2035, 2040, 2045, 2050, 2060 | **decided: 2019, 2020, 2023 (calibrated), 2025, 2030, 2035, 2040, 2045, 2050, 2060** (10 periods); **revised by D12 (12 Dec 2026): 2019, 2023, 2025, 2030, 2035, 2040, 2045, 2050, 2060** (9 periods, 2020 dropped) |
| D12 | Calibration years (the user, 12 Dec 2026) | 2019-2023 all / 2019 + 2024 only / 2019, 2023 and 2025 on 2024 / 2020 on actuals or on a trend | **decided: 2019 the detailed base (JRC-IDEES and Eurostat); 2023 the detailed check (JRC-IDEES 2023 and Eurostat); the 2025 milestone held to Eurostat's 2024 totals (sector x fuel x country) until Eurostat's 2025 balance is published (expected around February 2027), then to 2025's; 2020 dropped as a milestone** (a COVID year: on its actuals it distorts what the model optimises, on a trend it is fiction; Eurostat's 2024 is as complete as 2023, 29 countries, but has JRC-IDEES detail neither; 2023 is a crisis year but the latest with detail). Phase 1's gate: 2019 and 2023 within a few % by sector, fuel and country, 2025 against 2024's totals; the 2020-2024 investments to be fixed to history (power fleet, heaters, vehicles). docs/data/phase1.md section 126 |
| D11 | Form of the updated model (the user, 30 Nov 2026) | Excel templates recalculated / CSV + Python | **decided: CSV + Python only**. The final model's tables are CSV written by Python builders from the sources; no Excel or LibreOffice in its build. Recalculating the original templates with LibreOffice (`datapipe/build/evaluate.py`) is for comparison only: a reference for porting each template's formulas to Python, and for checking the ports |
## 8. Sources and versions (checked 28 November 2026)

| Source | Latest | Access | Licence | Already here |
|---|---|---|---|---|
| Eurostat energy balances `nrg_bal_c` and related (`nrg_bal_peh`, `nrg_inf_epc`, `nrg_d_hhq`, `nrg_chdd_a`, `env_air_gge`, `road_eqs_carpda`, `sts_inpr_a`, `demo_pjan`, `proj_23np`, `nama_10_gdp`) | balances 2024 (June 2026); demography, GDP, degree days 2025 | dissemination API, JSON-stat, no key (large datasets by country and year) | free reuse with credit | 8 datasets in `data/sources/eurostat/` (no CH; UK to 2019) |
| JRC-IDEES-2023 | 2000-2023, Nov 2025 (EU-27); aviation/maritime extension 2024 | JRC FTP, CC BY 4.0 | CC BY 4.0 | in pypsa-wal (`data/jrc_idees/archive/2023-v1`, 800 MB) |
| SFOE Swiss energy statistics | 2024 (Oct 2025) | pypsa-wal rule | open by ask | in pypsa-wal |
| DESNZ (DUKES, ECUK) | yearly | xlsx downloads | OGL | — |
| EU Reference Scenario 2020 | July 2021, the latest | 7 Excel files (Circabc) | not stated | — |
| PyPSA technology-data | v0.16.0 (Nov 2026) | GitHub, Zenodo | CC BY (sources vary) | v0.14.0 in pypsa-wal |
| DEA technology catalogues | 2024-2026 by catalogue | Excel + PDF | free | — |
| powerplantmatching | 0.9.1 (Oct 2026) | GitHub/PyPI | CC BY | 0.8.1 in pypsa-wal |
| ENSPRESO | wind 2nd ed. Feb 2026 (report); biomass 2019 | JRC catalogue | CC BY | biomass in pypsa-wal |
| Copernicus C3S energy (ERA5-based) | 1979-present, monthly | CDS (account) | CC BY | — (ERA5 cutouts 2010, 2013 in pypsa-wal) |
| ENTSO-E transparency, TYNDP 2024, ERAA | live; TYNDP 2024 Jan 2025; TYNDP 2026 draft | API with token; ZIP/XLSX | CC BY 4.0 (TYNDP) | load data in pypsa-wal |
| World Bank commodity prices (CMO) | monthly | xlsx | CC BY | — (pypsa-wal rule) |
| CO2StoP | Aug 2020 | open ZIP | EC reuse | in pypsa-wal |
| Policy texts | RED III 2023/2413, EED 2023/1791, ESR 2023/857, Climate Law 2021/1119 as amended by 2026/667 (-90 % 2040), ETS2 2023/959 (start 2028), HDV 2024/1610, cars 2023/851 (revision pending) | EUR-Lex | — | — |

The versions and figures come from a web survey of 28 November 2026 (official pages where they could be read).
Some rest on secondary sources only and must be checked in the primary text before they enter the model: the
binding EED cap (primary 992.5 vs final 763 Mtoe), the state of the car CO2 revision, the offshore goals per sea
basin, the rooftop-PV potential (Nature Energy 2026), the CO2 storage volumes for 2040, IEA's electrolyser costs.

Not found or not free: a Commission reference scenario newer than 2020; a successor to ETRI 2014 and to EMHIRES;
free fossil-fuel price projections (IEA's are in the paid extended dataset); TRACCS; free country tonnage of cement
and aluminium.

## 9. What is already downloaded, and the scripts kept

- `datapipe/eurostat.py`: Eurostat dissemination API (JSON-stat decoded to tidy tables, per country and per year
  for large datasets, raw answers cached in `data/raw/eurostat/`, provenance in `data/sources/eurostat/<dataset>.json`).
  Fetched: `nrg_bal_c` (TJ, 2010-2024, 2.4 million values), `nrg_bal_peh` (GWh, 2010-2024), `nrg_inf_epc`,
  `nrg_d_hhq` (TJ), `nrg_chdd_a`, `demo_pjan`, `proj_23np`, `nama_10_gdp` (CLV2020).
- `scripts/data_inventory.py` → `docs/data/inventory_JRC_BAU.csv`: what each DD file sets (parameter, records,
  regions, years).
- The comparison of section 1 (model vs Eurostat by sector), to be turned into `datapipe/validate.py` (phase 0).
