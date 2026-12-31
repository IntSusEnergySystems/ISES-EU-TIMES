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

## 3. VT_EUReg_SUP

`datapipe/build/sup.py` rebuilds the template's three balance-driven tables from a long table of balances (sector,
product, country, year, PJ), in the logic of its "Copied Pivots" and "VEDA Tables" sheets (averages over a span of
years, 2010-2014 in the template):

| Table | Value per country | Default (all regions) |
|---|---|---|
| SPRICOH100, SPRICOL100 (coal and lignite mining) INPUT of SUPCOA/RPP/GAS/HTH/ELC | energy used in coal mines, by product group / primary production of solid fuels | mean of the countries |
| SPRIGAS100, SPRIOIL100 (gas and oil extraction) INPUT | energy used in oil and gas extraction / primary production of oil and gas | mean of the countries |
| SSCDCOKE00 (coke ovens) INPUT; Share-O of COAHAR | energy used in coke ovens / their total output; their solid output / total | — |
| SPIPGAS100, SPIPOIL100 (pipelines) INPUT of SUPRPP/GAS/ELC | energy used for pipeline transport / primary production + imports of oil and gas | mean of the countries |
| SSCDRFLX00 (flexible refinery) Share-O UP and LO by output commodity | MIN(sum of its products' max / min shares in the country's refinery output, 1) | UP: mean of the countries |

Step 1, reproduction (`tests/test_datapipe.py`): from the template's own dump (old nrg_100a-110a, 2009-2014), the
builder gives all 55 coal-mining, the oil-and-gas extraction, the 90 coke-oven and the refinery's UP and LO
values of the template (its max/min share blocks, 1990-2014), and 104 of its 114 pipeline values.

**Template bug**: the 10 others are Lithuania's and Latvia's pipeline inputs and the defaults that average them.
The template divides them by Moldova's oil and gas supply: its `MATCH(country, header)` has no exact-match flag,
and Excel's binary search meets the pivot's unsorted, commented-out `\I:MD` column. Lithuania's gas input for
pipelines is 0.0090 in the published model, 0.0019 with its own supply. The builder uses each country's own.

Step 2, the current balances: `sup.nrg_bal_c()` reads `nrg_bal_c` (TJ) as the template's sectors (PPRD, IMP,
NRG_CM_E, NRG_OIL_NG_E, NRG_CO_E, TO_CO, FC_TRA_PIPE_E) and product groups (solid fuels: C0000X0350-0370 + P1000 +
S2000; oil: O4000XBIO; gas: G3000 + C0350-0370; heat: H8000; electricity: E7000). On 2010-2014 the new balances
give the old dump's values within 1-2 % (median; 90th percentile 9 % for the coke ovens, 44 % coal mining, 67 %
pipelines: Eurostat's 2019 revision of the energy sector's own use). The base-year coefficients will be the
2015-2019 averages (the template's five years, ending in the base year): `python -m datapipe.build.sup`.

Where the updated model lives: `model/veda/` stays the published model (the phase-0 reference); the 2019 model is
an overlay, `model/v5/` (README there): only the sheets the builders change, the template's replaced tables switched
off and the built ones in a `Builder` sheet (`datapipe/build/vedatable.py`: read, write, assemble; tests). Written so
far: `python -m datapipe.build.sup --write` (the three SUP tables from Eurostat 2015-2019, extended to the regions
with data; blanks where a ratio has no denominator, as the template's IFERROR). Two departures from the template,
both improvements: the all-region default is the ratio of the totals (use summed / production summed), not the mean
of the countries' ratios (Italy's coal mines, 0.67 MJ of electricity per MJ of coal on almost no production, made
the mean 0.059; the ratio of totals is 0.0072); each country divided by its own supply (the LT/LV bug). The
Balkan regions (not in the downloaded balances, inactive in the model) keep the template's values. The refinery's
shares: the widest of the template's 1990-2014 range and 2015-2023 (`nrg_bal_c` TO_RPI_RO by product).

## 4. VT_EUReg_ELC

Its only balance-driven table is district heating, `Dist Heat` → `~FI_T: Share-I~UP` (process EEHP_DistHeating,
output HETHTH), fed by `distHeat for VEDA` (a pivot of the template's `DistHeat-Eurostat dump`: heat-only plants'
inputs by fuel and output, nrg_100a, 2010-2014):

- EFF per country: MIN(cap, the mean of the yearly efficiencies 2010-2014) (`distHeat for VEDA`!AJ14...);
- ACT_BND LO per year 2010-2014: the heat produced (values typed in);
- PASTI 2010: MAX(ACT_BND LO) / AFA (0.3) / 31.536 (capacity from the peak year);
- Share-I~UP per input commodity (ELCGAS, ELCCOH, ELCHFO, ELCMUN, ELCWOO, ELCGEO...): the fuels' shares of the
  input (rows 32-74 ← `distHeat for VEDA`!AG:AK).

`datapipe/build/elc.py` reproduces the table from the template's own dump: all 1,107 values (the heat output
as typed, to two decimals), the EFF default exactly (`tests/test_datapipe.py`). For v5 (`--write`): `nrg_bal_c`
heat-only plants (TI_EHG_MAPH_E + TI_EHG_APH_E in, TO_EHG_MAPH + TO_EHG_APH out; the renewables' siec summed
into the template's "Biomass and renewable wastes"), EFF from 2015-2019, heat output (ACT_BND LO) and fuel shares
of the calibration years 2019-2023 in place of 2010-2014, PASTI 2019 from their peak; the 2030 rows kept.
`ELC_ExistingStock` (values) is the power fleet: item B3 (JRC-IDEES 2023 power module, powerplantmatching).

## 5. JRC-IDEES 2023 and VT_EUReg_AGR

`datapipe/jrc_idees.py` reads the JRC-IDEES 2023 sector workbooks (EU-27, 2000-2023; Residential, Tertiary with
agriculture, Transport, Industry, EnergyBalance) into long tables `data/sources/jrc_idees/<sector>.parquet`
(country, sheet, row, label, JRC code, year, value; in the Snakefile). The UK, Switzerland, Norway and Iceland are
not in JRC-IDEES: DESNZ (UK, `datapipe/desnz.py`), SFOE (CH, pypsa-wal), Eurostat (NO, IS) will stand in.

VT_EUReg_AGR: its two `~FI_T: FLO_SHAR~LO` tables (sheet AGR) give each end use's output (AGR + the end use's
name) a lower bound share: the end use's final energy / agriculture's total × 0.999, from its IDEES sheet (JRC-IDEES
2015 in PJ: farming machine drives, lighting, low enthalpy heat by fuel, motor drives, pumping devices diesel and
electric, specific electricity uses, specific heat uses by fuel, ventilation; the fuel commodities AGRDST, AGRELC,
AGRHET, AGRGAS, AGRGEO, AGRSOL, AGRBIO, AGROIL, AGRLPG, AGRCOA). The 2023 equivalent is the sheet `AGR_fec` (ktoe;
its rows: Lighting, Ventilation, Motor drives, Low enthalpy heat by fuel, Farming machine drives, Specific heat
uses by fuel, Pumping devices...), mapped row by row to the template's.

`datapipe/build/agr.py` reproduces both tables from the template's own inputs: all 844 values (the typed shares
normalised × 0.999; the fuel splits; two hand-typed fixes, Malta's low enthalpy heat and Germany's specific heat
on diesel where the data had no fuel, kept as an explicit list that applies only while the data have none). For
v5 (`--write`): JRC-IDEES 2023 `AGR_fec` 2019 by its codes (end use: LIGHT, FANS, MOTOR, LOW_ENTH, FARM_DRIVES,
HEAT_USE, FARM_PUMP, FARM_PUMP_ELEC, GENERIC; fuel: the code's last part; solar-and-geothermal to solar in low
enthalpy heat and to geothermal in specific heat, as the template's rows; ambient heat left out), for the EU-27;
the UK, CH, NO, IS and the Balkans keep the template's values until their sources are in.

## 6. The formula-heavy templates: evaluated, not rewritten

VT_EUReg_RSD and VT_EUReg_COM hold ~28,000 formula cells chaining VLOOKUPs across their stock, IDEES 2015 and degree-
day sheets. Rather than re-implement them, `datapipe/build/evaluate.py` runs the template's own formulas: the workbook
is copied with its input cells overwritten by the new data (openpyxl: formulas kept, no stored results), the copy is
recalculated by LibreOffice (headless, every formula on load, ~10 s for RSD), and the Veda tables' cells are written
into the overlay's copies of the sheets at the same positions. Excel is only the calculator here: what enters the
model is CSV (`model/v5/`), as every other table. This is an interim step and a reference (decision D11 of
`plan.md`): the final model is built by Python alone, so each template's formulas are ported to Python (as SUP, ELC and
AGR already are), and the recalculated tables check the port value by value.

The engine is checked on the templates themselves, from a copy without stored results (a full recalculation):
`python -m datapipe.build.evaluate check <workbook>` gives every Veda-table formula cell equal to Excel's stored value
for RSD (15,859), COM (14,358), IND (12,424), ELC (1,272) and AGR (999, of which 39 use the workbook's VBA functions
and keep their stored value). SUP differs in 10 cells, the pipelines of LT and LV: an approximate MATCH on an
unsorted list, which Excel and LibreOffice resolve differently (the template bug of section 3; the SUP builder does
not use this path). TRA (an .xlsm) has 235 cells on VBA functions and 145 different (vehicle stocks summed by
SUMIF over those): to be handled when TRA is built.

pycel (a Python Excel engine) was used first and dropped: it does not follow OFFSET's target as a dependency, so on a
copy without stored results the RSD template's dwelling stocks came out empty and `OFFSET(...)*x` as #VALUE!; its
checks had passed only because it read Excel's stored results. It also produced a false circular reference: All
Stock's scale factors (row 23) read the unscaled dwelling stocks (Dwelling stock rows 122-144, through OFFSET),
which the factors then scale in G46:AQ63; there is no cycle. A failing pycel run logged a traceback per nested cell
(55 GB, 30 Nov) and took the machine into swap.

### VT_EUReg_RSD: its inputs and their 2023 equivalents (in progress)

The formulas read, besides their own sheets, JRC-IDEES 2015 for 2010 in two sheets:

- `IDEES okt 2017` (values per country, columns C onwards, row 2 the country codes): `RES_hh_num` space heating
  by system (rows 6-15: Solids, LPG, GDO, Gases, Biomass, Geothermal, Derived heat, Advanced and Conventional
  electric heating), `RES_hh_fec` (rows 35-46, ktoe, with electricity in circulation), `RES_hh_tes` (rows 63-74),
  `RES_hh_eff` (rows 77-88);
- `IDEES okt 2017 template` (typed, ktoe 2010): final energy of cooking, cooling, water heating by fuel and
  lighting and appliances (rows 4-31), and their useful energy (rows 37-63); space heating linked to the sheet above.

JRC-IDEES 2023 has the same sheets (`RES_hh_num`, `RES_hh_fec`, `RES_hh_tes`, `RES_hh_eff`), keyed by codes
`<FEC|TES|NUM>.<unit>.<country>.Res.HH.Thermal.<SH|SC|WH|CO>.<system>.<fuel>`: the 2015 labels map to the code's
system part (GDO → Oil, Gases incl. biogas → Gas, Biomass and wastes → Biomass, Geothermal → Geo, Derived heat →
DistrHeat, Advanced/Conventional electric heating → AdvElc/ConvElc, electricity in circulation →
TotalCirculation, Solar → TotalSolar/Solar, Electricity → Elc); lighting and appliances are the sum of the sheets
RES_LI, RES_RF, RES_WM, RES_DW, RES_DR, RES_TV, RES_IT, RES_OA. `RES_summary` adds households, floor area and
heating degree days (for `Dwelling stock`, `HDD-by Country`). `datapipe/build/rsd.py` writes these 2019 values into
the 1,863 input cells (69 per EU-27 country; the others keep the template's) and recalculates the template: all
15,859 Veda-table cells evaluated, 7,794 of the 32,445 numbers of the written sheets changed (new/old median 1.01,
80 % within 0.62-1.55), in `model/v5/VT_EUReg_RSD_V2p0`.

B4, first part (`rsd.stock_overrides`): the dwelling stock (ENTRANZE, ~2008, thousand dwellings by construction period)
grown by JRC-IDEES's households from 2008 to 2019 (AT +11 %; age shares kept: no construction period after 2008
yet), and the degree days of `HDD-by Country`: "Adjusted" = JRC-IDEES's mean of 2000-2020, the template's "HDD 2010"
column = 2019's actual degree days, so that its factor still brings 2019's consumption to a normal climate. The
heat-pump stock (HP-Stock: EHPA units by type, "stock 2010") grown by JRC-IDEES's dwellings heated by heat pumps from
2010 to 2019 (x2.7 to x7.4: IE 2.7, CZ 3.0, BE 4.3, PL 4.4, NL 5.2, HU 6.8, SK 7.4), the type split kept; UK, CH, NO
keep theirs. Still to do: a 2009-2019 construction period.

### VT_EUReg_COM: its inputs and their 2023 equivalents

The tertiary template reads JRC-IDEES 2015 (2010) in two sheets, countries in columns: `IDEES`, final energy
(rows 4-32, ktoe) and useful energy (rows 38-64) of the thermal uses (catering, cooling, hot water, space heating)
by fuel, with the specific electricity uses and the total; `IDEES(ELC)`, specific electricity by appliance type
(rows 4-10) and the appliance stocks (rows 31-36). Everything else (efficiencies, the split by building type, the
Veda tables) is formulas. JRC-IDEES 2023 has the same content under codes
`<FEC|TES>.ktoe.<country>.Ser.Bld.Thermal.<SH|SC|HW|CA>.<system>.<fuel>` (`SER_hh_fec`, `SER_hh_tes`) and
`FEC.ktoe.<country>.Ser.SEU.<BL|BT|IT|CR|SL|VE>`, `NUM.<unit>.<country>.Ser.SEU.<...>` (`SER_se-appl`). The 2015
fuels are sums of 2023 systems: gas = gas boilers + gas heat pumps (GasTH, GasHP; cooling: GasHP), space heating's
electricity = advanced + conventional + circulation, cooling's electricity = AC. Building lighting's stock was
serviced floor area in 2015 (million m2) and is a lamp count in 2023: the floor area stands for it (AT: 157.9
serviced in 2010, 163.2 floor area in 2019).

`datapipe/build/com.py` writes the 2019 values into the 1,863 input cells (69 per EU-27 country; each end use's
fuels add up to its total: test) and recalculates: all 14,358 Veda-table cells evaluated, 9,726 of the 31,548 numbers
of the written sheets changed (new/old median 1.11, 80 % within 0.54-2.24), in `model/v5/VT_EUReg_COM_V2p0`. Still
2010 data: the building stock and floor areas by building type (`Building stock`, `Areas_Entranze_BPIE`,
`Breakdown of cons by bldg type`) and the non-EU countries' balances (`Eurostat`: IS, ME, MK, NO).

### VT_EUReg_IND: the 2010 Eurostat balance and the physical outputs

The industry template's formulas read the industry part of Eurostat's 2010 energy balance in the old codes (sheet
`EUROSTAT_VBE_IND_2010`: indic_nrg `B_1018xx` by subsector, blast furnaces `B_101006/101106/101315`, non-energy use
`B_101605`; 51 products `2121 [Coke Oven Coke]`...; TJ), IEA balances for AL, BA, KS, CH, the autoproducers' inputs and
outputs, and physical outputs (`Demands_Sources`: JRC-IDEES 2015 for steel, aluminium, other non-ferrous metals,
cement, ceramics, glass, paper, pulp, printing; USGS and others elsewhere). `datapipe/build/ind.py` maps the 18
indicators to nrg_bal_c's (`B_101805` → `FC_IND_IS_E`...) and the 51 products to SIEC codes, for every country
nrg_bal_c has in the year (EU-27, IS, NO, UK... in 2019), and the outputs to JRC-IDEES 2023's
`OUTPUT.kt.<country>.<subsector>.<process>` (EU-27; steel = BF-BOF + EAF, aluminium = primary + secondary).

The 2019 balance methodology counts everything a blast furnace takes in (coke, injected coal) as transformation
input and the gases it burns as energy-sector use; the old balances counted as input only the coke matching the
gases produced, the rest in iron and steel's final consumption. On 2010 data, iron and steel is 1,212 PJ in the new
convention and 2,205 PJ in the old (EU+), so the builder converts back: blast furnaces' coke input = their gas
output, the rest of their input and their own use (outside the template's B_101315 rows) into iron and steel and the
industry total. Rebuilt for 2010, the balance then matches the template's: iron and steel 2,211 PJ (2,205), blast
furnaces 557 (554), industry 12,593 (12,481); what remains are Eurostat's revisions of 2010 and the chemical
industry's feedstock reclassification (test). The physical outputs of 2010 match exactly for steel, cement, glass,
paper and pulp; ceramics, printing and other non-ferrous metals were redefined in the 2023 release (taken as they
are, consistent with its energy data).

Written for 2019: 21,973 input cells (21,750 balance, 223 outputs), all 12,424 Veda-table cells recalculated, 3,924
of 69,197 numbers changed (new/old median 1.006, 80 % within 0.39-1.88), in `model/v5/VT_EUReg_IND_V2p0`. Still
2010: the autoproducers' inputs and outputs (their outputs need nrg_bal_peh; inputs and outputs change together), the
IEA balances of AL, BA, KS, CH, and the non-IDEES physical outputs (USGS...).

## 7. VT_EUReg_TRA: road transport, built in Python

The transport template holds values more than formulas (TRACCS/TREMOVE 2010: stocks, mileages, efficiencies,
occupancies, demands; its 235 VBA-function cells only check them), so `datapipe/build/tra.py` writes its road tables
directly (decision D11), from JRC-IDEES 2023 (`TrRoad_act`, `TrRoad_ene`, EU-27): each vehicle type by powertrain
with stock, vehicle-km, passenger- or tonne-km and energy (incl. blended biofuels). The template's own units are
kept: stock in thousand vehicles, mileage (AF) in thousand km per vehicle (activity in million vehicle-km),
efficiency (EFF) in million vehicle-km per TJ, occupancy or load (ACTFLO) per vehicle-km, demand in billion pkm/tkm.

The template is finer than JRC-IDEES: cars in four size classes, buses in coaches and urban buses, two-wheelers in
mopeds and motorcycles. A type-fuel total is spread over its classes with the country's 2010 profile (stock shares,
mileage and efficiency relative to the class average; the mean of the other countries' profiles where the country
had none), normalised so that the classes add up to JRC-IDEES's stock, vehicle-km, energy and pkm exactly (test,
per country). Plug-in hybrids go with gasoline cars (their electricity is 0.03 % of road energy); battery-electric
cars, buses and vans get base-year processes of their own (`TRA_Car_Bev`, `TRA_Bus_Bev_Urb`, `TRA_Lcv_Bev`, TRAELC
in; 641,000 cars in the EU-27 in 2019); JRC-IDEES has no flexi-fuel or "other" cars and no gasoline heavy trucks
(stock 0). EU-27 road energy 2019: 11,325 PJ.

On 2010 data, JRC-IDEES 2023 and the template agree on stocks (median ratio 0.99) and occupancies (1.00); mileages
and efficiencies are ~20 % lower in JRC-IDEES (more energy per vehicle-km: it is calibrated to Eurostat's energy),
and its demands too: cars -10 %, buses -29 %, heavy trucks -32 %, light commercial vehicles -62 % (JRC-IDEES loads
vans with 0.07 t per vehicle-km, the template with 0.5). The model's demands are therefore JRC-IDEES's, in its
definitions, and their projections (C1-C3) start from them.

Rail, aviation, inland and coastal navigation and maritime bunkers come from the same release (`TrRail`, `TrAvia`,
`TrNavi`, `MBunk`): efficiencies (billion pkm or tkm per PJ) of diesel and electric freight and conventional trains,
high-speed trains and metros, the electric shares of rail (FLO_MARK), the five aviation markets (domestic, intra- and
extra-EEA incl. CH and UK, passengers and freight), navigation's diesel and fuel-oil inputs per tkm, bunkers'
tkm per PJ and fuel shares, and all their demands. The template had aviation freight's intra- and extra-EU swapped
(its "Extra-EU" process carried the intra-EU tonne-km and efficiency, in both tables): mapped by name now. JRC-IDEES
2023 has no gasoline in navigation (the template had some in FI, FR, NO); biofuels go with diesel.

Not yet updated: the non-EU countries (template values, 2010).

## 8. The base-year switch (D1, D10)

`datapipe/build/settings.py` writes SysSettings' TimePeriods into the overlay: start year 2019, and the milestones
2019, 2020, 2023, 2025, 2030, 2035, 2040, 2045, 2050, 2060 as a `~Milestoneyears` list made active (`msy10_2019`).
Period lengths alone cannot give these (2023 and 2025 cannot both be period midpoints); the xl2times fork now reads
milestone lists (1914006), and TIMES, given milestones that are not midpoints, puts the period boundaries halfway
between them (ppmain's ALTOBJ, as for the published model): 2019, 2020-21, 2022-24, 2025-27, 2028-32, ... 2056-65.

`datapipe/veda/build_v5.sh <case> [regions]` assembles the overlay over `model/veda/`, rebuilds the workbooks, runs
the fork on the case's workbooks (the published run file's DD list) and builds the run folder. First smoke test:
JRC_BAU's scenario list on AT, BE, NO (`scenarios/JRC_BAU_v5_AT_BE_NO.toml`). Expected gaps before a meaningful
solve: the demand projections are still the old ones (Scen_DEMAND_REF2016: 2020 onwards from 2010 data, C1-C3),
calibration constraints of 2010-2016 now fall before the start year, and the non-EU countries keep 2010 values.

## 9. Demand projections, interim (C1)

`datapipe/build/demand.py` rescales the published projection (Scen_20_Demand_REF2016: COM_PROJ of 2010-2050, EU
Reference Scenario 2016) so that each demand's trajectory passes through the new 2019 base-year demand: new(t) =
old(t) x base_2019 / old_2019 (old_2019 between 2015 and 2020); years before 2019 dropped. The growth paths stay the
2016 Reference's until the driver-based projection (D3); the levels become the 2019 data's. The 2019 demands come from
the base-year workbooks through xl2times (`datapipe/veda/base_v5.sh`, all regions, ~2 min). Factors
(`docs/data/phase1_demand_factors.csv`, 2019 new / old, median by demand): residential appliances and industry ~1;
cars 0.93, buses 0.71, two-wheelers 0.75, heavy trucks 0.57, vans 0.29 (JRC-IDEES's definitions, section 7); aviation
freight extra-EU 1.95 and intra-EU 0.56 (the template's swap undone); tertiary ICT 3.8 and street lighting 2.4
(JRC-IDEES 2023 counts more units). Agriculture keeps its published projection (no COM_PROJ in its base year).

The COM builder had taken the appliances' penetration rates (`NUM.number_per_capita...`, the same code depth) for
their stocks: ICT demand 0.40 instead of 3,583 thousand units for AT. Fixed, with a check in the test.

The first v5 smoke tests (AT, BE, NO) "solved" to 1,125,240 before and after the demand rescaling: the run file
kept the published `SET MILESTONYR /2010,2012,2016,.../`, which overrides the DD's, so the 2019 data ran on the old
periods (imports and export revenues of 1e11 cancelling out). `run_folder.py` now writes the generated milestones
into the run file (test).

With the generated milestones, the smoke test (AT, BE, NO) solves to 619,126 but is not yet a model of 2019: dummy
imports cover base-year shortfalls (electricity, heat, some fuels: the supply side is still 2010's), and an
arbitrage loop imports oil products and EV electricity (through TRABAT_Output, fed by the dummy import) and sells
them with revenues of ~1e11 per period: the fuel prices and the trade and calibration bounds were defined for
2010-2016 and no longer hold in 2019. Next, in this order: fuel prices from 2019 (G1, decision D5: World Bank history
and futures), trade and import/export bounds of 2019 (Eurostat), the power sector's 2019 capacities and the
retirement schedule (Power_from_JRC-IDEES-2015, B3), then the remaining base-year data (B4 stocks).

## 10. Fuel prices from 2019, interim (G1)

`datapipe/worldbank_cmo.py` reads the World Bank's Commodity Markets annual prices (real, constant 2010 US$,
1960-2025; the workbook's link is taken from the Commodity Markets page; Snakemake rule `worldbank_cmo`).
`datapipe/build/prices.py` gives Scen_FuelPrices_REF2016's import and export prices (COST of IMP*/EXP*, EUR2010/GJ,
country factors kept, exports 1 % below imports) the history: the rows of 2010 and 2015 become 2019 and 2023, those of
2020 and 2025 keep their years, all with the 2015 price times the real price index from 2015 (Brent for crude and
oil products, European gas for gas and LNG, Australian/South African coal for coal; 2019: oil 1.20, gas 0.69, coal
1.28; 2023: 1.35, 1.65, 2.17; 2025: 1.11, 1.48, 1.48). 2030-2050 stay the 2016 Reference's (D5's futures and
trends next); the US$-based index ignores the euro's real exchange rate (to refine). A test checks that no export
price exceeds its import price.

With the prices, the smoke test (AT, BE, NO) solves to 2,149,437 without the arbitrage. What it still leans on:
- demand dummies (IMPDEMZ, 1.54 M of the objective): a few demands not met, growing from 2020: AT residential
  other electric uses (13.5 PJ by 2050), NO vans, AT paper and pulp (IPL, IPH; NO and BE IPH too), AT mopeds,
  aluminium, chlorine, copper, AT cars after 2045. Capacity that cannot be replaced or expanded after the base year:
  new technologies' start years, availability or growth bounds written for 2010 (to look at one by one);
- UC slack (IMPDUCZ) in every period for UC_VAR4_IMP and the 2030 CO2 targets (all sectors, ETS): constraints
  calibrated on 2010 emissions or imports that the 2019 base year exceeds (to re-base on 2019);
- the power sector is still 2010's (JRC-IDEES 2015): JRC-IDEES 2023's PowerGen workbooks are now read
  (`data/sources/jrc_idees/powergen.parquet`, 41 sheets) for the B3 builder.

## 11. Power and CHP fleet (B3)

Scen_Power_from_JRC-IDEES-2015 gives the existing electricity-only (`EEPP_*`) and CHP (`ECHP_*`) plants per country
and technology (MatchingDictionary: IDEES's coal/lignite IGCC, supercritical, fluidised-bed and steam turbines, gas
combined cycle, gas turbine, steam turbine, derived and refinery gas, diesel, fuel oil, biomass, wind on/offshore, PV,
CSP, geothermal, tide and wave; hydro and nuclear elsewhere) as `~TFM_DINS-TS` tables (ELE_VEDA, CHP_VEDA): NCAP_PASTI
(GW) at 1970, 1980, 1990, 2000 (the pre-2001 stock split in four), 2010, 2015, 2018 (new net capacity of 2001-10,
2011-15, 2016-18) and CAP_BND FX at 2010, 2015, 2018 (net capacity). JRC-IDEES 2023's PowerGen (read: 2000-2070, by
technology and size) has the same quantities (`CapNet.MW.<c>.PG.ConvThermal.<ElecOnly|CHP>.<fuel>.<tech>`,
`CapNewNet...`, `CapOutNet...`, wind and solar as `PG.Wind.Onshore`, `PG.Solar...`), so the builder (`powerplants.py`)
maps the 2023 codes through the same dictionary and writes, for the EU-27: PASTI at 1970-2000 (stock of 2000), 2010,
2015, 2019 (new capacity 2016-19) and CAP_BND FX at 2019, 2020, 2023 (history; milestones of D10); CH, IS, NO and the
Balkans keep ENTSO-E's. Checks: the 2019 capacities against Eurostat `nrg_inf_epc`, CHP vintages within 100 % (C4).

Built (`datapipe/build/powerplants.py`): only the PASTI tables are written (the template's CAP_BND block beside them
has no tag and never reached the model). EU-27 2019 net capacities through the mapping: wind onshore 155 GW, offshore
12, PV 110, CSP 2.3, coal 40 + CHP 37, lignite 39 + CHP 17, gas CCGT 75 + CHP 60, OCGT 7 + CHP 13, gas steam 14 + CHP
13, biomass 7 + CHP 18, oil 20 + CHP 8. 432 electricity-only and 216 CHP rows; vintages add up to the 2000 stock and
the new capacity of 2001-19 (test). Still from the published model: hydro, nuclear (elsewhere), the retirement switches
(Retirements: RCAP_BND), CH, IS, NO (ENTSO-E 2018) and the Balkans.

## 12. The full v5 model: first runs

The first 31-region run stopped in TIMES's QA check (vans' zero PRC_ACTFLO in BG, EE, IE: `tra.py` fixed); the second
was infeasible. Gurobi's feasibility relaxation of its matrix (`datapipe/veda/slurm/diag_feasrelax_v5_nic5.sbatch`,
total violation 0.52) named one conflict: Iceland's tertiary cooking processes (C_ES-CK-*) with a negative
PRC_CAPACT (-0.032), so a positive residual capacity allowed a negative activity; the rest was numerical noise
(1e-5). The tertiary template derives the countries outside JRC-IDEES from 2010 Eurostat totals minus uses computed
with EU averages, which the 2019 data moved. RSD and COM now write recalculated values for the EU-27 columns only
(`evaluate.eu_only`); the other countries keep their published values until their sources are in (test). IND is not
restricted: its non-EU countries' balances are Eurostat's 2019 ones.

With that fix the full v5 model (31 regions, base year 2019, BAU's scenario list) solves (nic6, barrier near-optimal
at 0.07 %: 23.7 M; rerunning with BarHomogeneous=1). Dummy imports are 2 % of the objective (467,000): unmet
residential space cooling (R_ES-DH/SD/FL-SPCOOL, 98 PJ over the periods: the near-zero availability factors of the
cooling devices, C3/C7), maritime bunkers (TBUNK 12.7), small amounts of aluminium and copper materials, domestic
aviation and navigation. The start year's UC slack (free, 2019 only) carries the constraints calibrated on 2010: the
car CO2 standard (UC_CO2_CARS), the 2030 CO2 targets (all sectors, ETS, ESR), electricity imports (UC_VAR4_IMP),
system adequacy, refinery limits, DAC and synthetic-fuel caps. Next: re-base these on 2019, the cooling devices'
availability (C3), the bunkers' and materials' supply.


## 13. Residential air conditioners (B5, C7)

The unmet residential cooling of the first v5 solve (about 14 PJ a year from 2030, in UK, RO, HU, FI, PL) has one
cause: the template (VT_EUReg_RSD, TechCool-RES) gives every dwelling an air conditioner (2 kW per flat, 5 kW per
house), so the availability that reproduces the base year's useful cooling (NCAP_AFA UP = useful / (capacity x
31.536)) is 2-7 full-load hours a year in the cold countries, and SubRES_30's `~TFM_UPD` (INS-UPD_SpCool) gives the
2010 value to every `R_ES-SC-*` cooler, the base-year ones and the new ones (`_ELC01`..`_ELC08`). A PJ of new
cooling then costs as much as the dummy import. In v5 the UPD also overrode the recalculated base-year availability,
so 2019's useful cooling (JRC-IDEES 2023: 3.6 PJ in RO against 0.3 PJ in 2010) did not fit the base-year stock.

`datapipe/build/cooling.py` (called at the end of `rsd.write_v5`) rebuilds the coolers from JRC-IDEES 2023:

- EU-27: capacity = households with space cooling (`RES_hh_num`, 2019) x the template's mix of dwelling types x its
  kW per dwelling; availability = 2019 useful cooling (thermal energy service) / capacity: 34 (AT) to 1,700 (EL)
  full-load hours, 226 in RO, 234 in PL, 303 in HU, 400 in FI.
- CH, UK, NO, IS (no JRC-IDEES): the mean availability of neighbours (CH: AT, DE, FR, IT; UK: IE, FR, BE, NL; NO and
  IS: SE, FI, DK) when above their own (UK: 259 h), the capacity following from their template's useful cooling; the
  western Balkans keep theirs (200-570 h).
- The same availability goes to TechCool-RES (base year) and the UPD row (all coolers); the reversible heat pumps'
  cooling output (RSD_SpCool: NCAP_AFC of `R_ES_SH*` on `R_ES-*-SpCool`, published at about 0.15 of the coolers')
  is scaled by the same factor.

It reads only the published template and JRC-IDEES, so it can run again (test
`test_cooling_capacity_from_cooled_households`: the useful cooling is kept, hours in 20-5,000, the three tables agree).
The commercial coolers (TechCool-COM) did not leave demand unmet and are unchanged.

## 14. The UC slack's price

The first v5 solution used the UC slack (`IMPDUCZ`) in every period, not only in the start year: like the published
cases (README section 4.1), the settings price the other dummies (`IMPNRGZ`, `IMPMATZ` 2222, `IMPDEMZ` 5555) but not
this one, so every user constraint could be violated for free (the car CO2 standard by 75 million units, the 2030 CO2
targets, refinery limits, heat-pump capacity floors...). The list of "violated" UCs therefore said nothing about which
ones the 2019 data contradict. `datapipe/build/settings.py` now writes `ACTCOST 2222` for `IMPDUCZ` into the overlay's
`SysSettings/Interpolation_etc` (test `test_uc_slack_has_a_price`): what the slack still carries at that price is
what has to be re-based.

## 15. The calibration corridors (Scen_ZATEMP_Calibration): analysis, re-base prepared

`Calibration 2015-2050` bounds the production of the sectors' final-energy aggregates (COM_BNDPRD of INDFINSOLID,
INDFINGAS, TRAFINOIL, RSD/COM FINOIL, GAS, HET, BIO, RSDCOA) with Eurostat's 2015 final consumption (nrg_110a)
times factors: 0.95-1.05 in 2015 (bio 0.9), 0.5-2 in 2030 and 2050. LO has interpolation option 1 (the data years
only: 2030 in v5), UP option 5 (interpolated, extrapolated forward): in 2019 the cap is about 1.17 x the 2015 value.
Findings:

- On the first v5 solve the TRAFINOIL cap binds in CY, PL and MT (production equal to the cap): transport oil grew
  from 2015 to 2019 (PL +25 %), and the model's TRAFINOIL counts the maritime bunkers' diesel (TRADST), which
  Eurostat's final consumption never contained; Malta's new bunker demand (JRC-IDEES 2019) is where it showed, as
  unmet TBUNK (12.6 units, 2019-2025).
- The template's residential solid-fuel UP block is labelled INDFINSOLID (households' values under industry's
  commodity); the DD keeps industry's values, so it has no effect.
- `datapipe/build/calibration.py` re-bases the corridor on Eurostat 2019 (nrg_bal_c in the old definitions:
  industry in the old blast-furnace convention via `ind.balance`, transport with international aviation as the old
  balances and the model's aviation demands have it, plus the bunkers' non-fuel-oil part; products mapped to the old
  groups). On 2015 it reproduces the template's EU totals within 1-5 % (transport oil +2.4 %: the bunkers' diesel).
- Not applied: the first v5 solve's 2019 aggregates differ from Eurostat 2019 by more than 5 % in 253 of 304
  (region, aggregate) pairs (median ratio 0.99; from 0.05 to 8). A 2019 point at +-5 % would contradict the base year
  (hard bounds, no slack). It goes in once the base year is calibrated to Eurostat by sector and fuel, which is the
  phase-1 gate anyway; until then the 2015 corridor stays, and where it binds is read from the solutions.

## 16. Base-year battery-electric vehicles: capacity unit (bug)

The first v5 solve ran 2019's cars largely on the new base-year battery-electric cars (`TRA_Car_Bev`, added by
`tra.py`): in Spain 150 billion vkm from 26,800 vehicles, while 4 million gasoline cars stood idle (transport
electricity 111 PJ in Spain, 188 PJ in Germany). The mileage table (`~FI_T: AF`, kmPerVeh) carries CAP2ACT = 0.001
(thousand vehicles to billion vkm) in a column of its own; the new rows left it empty, so TIMES took 1 and each BEV
could drive 1,000 times its mileage. `tra.py` now gives new rows the table's CAP2ACT (test
`test_new_vehicles_have_the_capacity_unit`). The same applies to the BEV buses and vans.

## 17. No new technology in the base year

The published model's base year 2010 came before every SubRES technology (NCAP_START 2011; first periods 2010,
2012). With the start year 2019 those technologies (29,407 process-region pairs with START 2011-2019) could be built in
the base year itself, and the first v5 solve built 936 of them in 2019 (162,000 capacity units): new LPG stoves of 28 %
efficiency in services (109 PJ of LPG in Germany: a surplus of refinery LPG, negative marginal value, burnt where the
existing electric stoves stood idle), heating devices, power plants. The base year is meant to be its stocks
(PRC_RESID, NCAP_PASTI up to 2019). `datapipe/veda/run_folder.py` now writes, for a case whose start year moved,
`base_year.dd` (read after output.dd) with NCAP_BND = 0 in the start year for every process whose NCAP_START is at or
before it; bounds are not interpolated by default (only migrated to their period's milestone), so the bound stays in
2019 (test `test_run_folder_no_new_technology_in_the_base_year`). Base-year processes without NCAP_START (delivery
processes, base-year devices, grid links) keep their 2019 investments. Where the base-year stock cannot meet 2019's
demand, dummy imports show it: that is the calibration gap to close.

## 18. The gate's measure: final energy by country, sector and carrier

`datapipe.validate <case> --carriers --year 2019` compares the model's final energy (the system Sankey's flows into
the end-use sectors) with Eurostat by country, sector and carrier (electricity E7000, heat H8000, natural gas
G3000, coal with the manufactured gases (the model names the steel works' gases coal), oil products O4000XBIO, bioenergy BIOE, solar thermal, ambient heat, geothermal);
transport now includes international aviation and maritime bunkers, as the model's demands do. It counts the
(country, sector, carrier) cells above 1 TWh within 5 %. On the first v5 solve (BEV and base-year-investment bugs
still in): 78 of 573. Residential is close in total (gas 0.99, electricity 1.03, oil 1.07, heat 1.05, biomass 0.80,
coal 1.39); transport electricity 4.5 (the BEV bug), oil 0.84; industry coal 2.1, heat 2.4, gas 0.65, bioenergy 0.04;
services bioenergy 0.03 and ambient heat 0: part of these are how carriers are named (biofuels blended into diesel and
gasoline count as oil products in the model), part are calibration gaps. To be read again on each v5 solve.

## 19. Investments fixed before the base year

The published model enters some existing capacity as investments fixed in its first periods (NCAP_BND FX or LO):
pumped storage P_ESTHYDPS101 in 2010 (49 GW in 29 regions), LNG terminals and storage (2006-2016), biofuel plants
(2005-2010), and two nuclear new builds (Olkiluoto 3 in 2013, Flamanville 3 in 2018 in the data). Bounds before the
horizon are dropped by TIMES, so v5 (from 2019) had none of this capacity. `run_folder.py` adds them to
`base_year.dd` as past investments (NCAP_PASTI of the bound's year, added to an existing one): 126 values (test in
`test_run_folder_no_new_technology_in_the_base_year`). Olkiluoto 3 (in operation 2023) and Flamanville 3 (connected
2024) enter the 2019 stock this way, 4-5 years early, until the nuclear plans are updated (their dates are spread
over SubRES_00_Nuc-EU, its Updates and Scen_ENUC_PlannedKilled).

## 20. The second v5 solve: infeasible (E85), and values without a year

With the four fixes of sections 13-17 the v5 BAU was infeasible (Gurobi's presolve, 2 s). The feasibility
relaxation (`datapipe/veda/slurm/diag_feasrelax_v5_nic5.sbatch`, total violation 3.72, 175 rows and bounds, all but
one kind numerical noise) named the E85 balance (TRAGSLE85, an equality balance) of 2019 in all 31 regions: the
blender BLDGSLE85 has an activity floor of 0.12 PJ in 2019, and no base-year vehicle burns E85 (the flex-fuel cars
are new technologies, not allowed in the base year any more). The floor comes from SubRES_22's SUP_Blending row
BNDACT~LO = 0.12 with BNDACT~LO~2010 = 0 and ~2030 = 0: the year-less value goes to the start year, which in the
published model is 2010, where the explicit 0 overrode it; it never applied. With the start year 2019 it does.

`datapipe/build/legacy.py`: for bound attributes, a year-less value that the same row overrides at 2010 takes the
2010 value (test `test_dead_yearless_bounds_stay_dead`); one row in the model. Other attributes keep Veda's
meaning: the nuclear plants' year-less availability (AFA, a long-run value; 189 rows in SubRES_00_Nuc-EU and
Scen_ENFR_extend) now applies from 2019, where the published model extrapolated 2010's actual availability.

Open: the same shift across tables. In the v5 DD, 3,246 values differ between 2010 and 2019 for the same key
(ACT_EFF 1,363, VDA_FLOP 791, ACT_COST 610, NCAP_CHPR 162, NCAP_AFA 143, NCAP_PASTI 102, PRC_RESID 28, NCAP_TLIFE
15): part are the builders' 2019 data (stocks, vintages, base-year efficiencies), part are year-less values of one
table that a 2010 value of another table overrode in the published model (e.g. the CHP plants' power-to-heat ratio
NCAP_CHPR: 1.2 in 2019 against calibrated 1.99-2.87 in 2010). To be sorted by source.

`datapipe/build/all.py` runs every builder in order (the overlay's CSV files are their outputs).

## 21. The year shift sorted by source

The 3,246 values of the v5 DD that differ between 2010 and 2019 for the same key, by origin:

- the builders' 2019 data, intended: base-year vehicle efficiencies (tra.py: TRA_CAR, TRA_RAI, TRA_AVI, TRA_BUS...),
  industry's flows (ind.py: IPP*, IIS*), stocks and vintages (PRC_RESID, NCAP_PASTI, ELE/CHP vintages moved from
  2018 to 2019 with their ACT_COST);
- the existing power fleet's calibration (Scen_Power_from_JRC-IDEES-2015, Other_charact: AFA FX, EFF FX, CHPR FX by
  fuel for ECHP*/EEPP*, all for 2010): before the horizon, SubRES's year-less defaults won from 2019 (CHPR 1.2 for
  every CHP plant instead of 0.5-3.6 by region and fuel). powerplants.py now moves the table to 2019 with the values
  kept (test in `test_powerplants_vintages`); a 2019 recalibration from JRC-IDEES PowerGen (generation, CHP heat,
  fuel input, rate of use by fuel) is a step of its own: JRC-IDEES 2023 does not reproduce the template's 2010
  values with plain definitions (AT coal CHP: CHPR 2.87 in the template, heat/electricity 1.76 in JRC-IDEES 2023);
- the E85 blender's dead floor (section 20);
- minor: new technologies whose SubRES value without a year now sits at 2019 while a scenario gives 2010 and later
  points (second-generation biorefineries BRF2: input 5 at 2019, 6.1 at 2010): only the interpolation before the
  scenario's next point moves, for technologies that start in 2020-2030; green certificates' ACT_COST likewise.

## 22. The third v5 solve: feasible, the base year on dummies

With the E85 floor, the past investments and the fleet calibration fixed, the v5 BAU solves (nic6, 1,397 s):
82,853,825, of which dummies (discounted) IMPNRGZ 9.7 M, IMPDEMZ 12.7 M, IMPMATZ 0.1 M and UC slack (IMPDUCZ) 14.6 M
(`docs/data/v5_diagnose.md`). Almost all of it is in 2019 alone:

- dummy energy and demand in 2019: wood (BIOWOO 1,442 PJ, 27 regions), the dwelling stock (R_SDETH 1,370, R_FLAT
  701, R_DETH 541 thousand dwellings in 8 regions), power from wood, biogas, residential and services biomass,
  services oil, ambient-heat sources, vans;
- UC slack in 2019: minimum capacities of air and ground heat pumps (UC_RSD_MINCAP-AHP/GHP_HIGH), the power plants'
  activity calibration (UC_VARU_ACT_EEPP_*), car and fuel-mix calibrations (TUC_TRA_CAR-GSL...), system adequacy.

Reading: the rule of section 17 (no new technology in the base year) also blocks what the published model built in
2011-2016 and what existed in 2019 without being in the base-year templates' stocks: the dwellings built since 2010
(RDW_*-NEW), biomass supply, heat pumps, part of the power sector's calibration. Those are stocks to give as past
investments from statistics (dwellings by construction year, heat pumps from JRC-IDEES, biomass supply), or base-year
investments to allow. An experiment runs the same model with investment allowed in 2019 (`JRC_BAU_v5_inv`, past
investments kept), to see what the model builds in 2019 now that the UC slack has a price.

The gate's table on this solve (`datapipe.validate JRC_BAU_v5 --carriers --year 2019`, `docs/data/v5_gap_2019.csv`):
119 of 556 (country, sector, carrier) cells above 1 TWh within 5 % (78 of 573 before). EU totals: transport oil 1.00,
electricity 0.92 (4.5 before: the BEV bug); services electricity 1.01, heat 1.00, gas 0.99, oil 0.97; residential gas
1.09, oil 1.02, electricity 0.89, biomass 0.68; industry coal 1.06, electricity 0.88, gas 0.66, oil 0.59, heat 2.29,
bioenergy 0.01. Industry's heat and fuels are partly a definition: the model delivers the autoproducers' CHP heat
to industry as heat, Eurostat keeps the fuels burnt for heat used on site in industry's final consumption.

The rule of section 17 is narrowed: only processes with an investment cost (26,057 of 29,407) are bounded in 2019.
The other 3,350 (biomass supply MINBIO*, feed-in tariffs and subsidies, LOWAF accounting, sinks, storage accounts,
bio trade) have no stock but an accounting capacity: bounded, they could not run in 2019, which is where the 1,442 PJ
of dummy wood came from (test updated). Solving: `JRC_BAU_v5-20261201-000302` (nic6), beside the experiment.

The experiment with investment allowed in 2019 (`JRC_BAU_v5_inv`, `docs/data/v5_inv_diagnose.md`) solves to
48,956,343 with almost no dummies (discounted: energy 0.36 M, demand 0.14 M; UC slack 2.9 M), by building in 2019 57.7
million cars (23.9 million small diesel cars alone; EU sales were about 15 million in 2019) and 10,100 units of
residential heating. Those purchases serve the calibration UCs of the near term, written for the 2010 fleet (car
size and fuel shares TUC_TRA_CAR_SMA, TUC_TRA_CAR-GSL; heat-pump minimum capacities UC_RSD_MINCAP-*), which the 2019
stocks from JRC-IDEES do not meet. Allowing base-year investment hides the conflict at a cost no statistic supports;
the base-year rule stays, and the UCs that act in 2019-2020 are the next step (re-based on 2019 or dropped where they
only calibrated the 2010-2015 transition).

## 23. The fourth v5 solve and the building demands

With the narrowed base-year rule the v5 BAU solves to 68,206,119 (`docs/data/v5_diagnose.md`): no more dummy wood;
discounted dummies: energy 1.2 M, demand 12.4 M, materials 0.06 M; UC slack 9.2 M. The demand dummy is almost all the
dwelling stock of 2019 (2.6 million dwellings in CH, NO, IS, UK, BE, CY, EL, HR) and 155 PJ of service-building
space heat: both demands (Scen_NewHouses_and_retrofits: dwellings by type, Stock.csv; service-building floor area,
ServBldg_Projection.csv) ran from the published 2010 stock to 2050/2060, so their 2019 value was interpolated above
the base-year stock (Belgium's semi-detached houses: 1,762 against 1,687 thousand), and new buildings cannot be
built in the base year. `datapipe/build/dwellings.py` (after rsd in `build.all`): the dwellings' 2010 point becomes
2019 at the base-year stock (RSD's Dwelling stock, the PASTI vintages summed by type; every vintage alive), the
service buildings' 2010 point becomes 2019 at the same value (their NCAP_PASTI at the start year is that value; test
`test_building_demands_start_from_the_base_year_stock`). The non-EU countries' dwelling stock is still the published
2010 one, now in 2019, and their demand follows it: their 2010-2019 growth is to be added with their sources.

## 24. Re-basing the user constraints

53 UCs of the v5 DD have right-hand-side points before and after 2019. Most are harmless (potentials grown from 2006
to 2050, district-heat caps from 2015); a few calibrated the published model's transition from 2010 and now bind
the 2019 base year against its stocks. They are re-based one family at a time in `model/v5/uc_rebase.csv` (UC,
action, reason), which `datapipe/veda/run_folder.py` applies to the generated DD of a model with a moved start year
(log `uc_rebase.log` in the case; test `test_uc_rebase_drops_history_points`). Actions: `drop_before_start` (the
values of years before the start year: history the base year now gives; unlike bounds, UC values interpolate into
2019) and `drop` (the whole RHS). A DD-level table rather than edits of the scenario workbooks: the UCs are spread
over many tables of different layouts; the table is data, versioned, and each row says why. First rows: the
heat-pump minimum capacities (UC_RSD_MINCAP-AHP_HIGH, -GHP_HIGH: their 2014 EHPA stock) and the gasoline cars' share of car-km (TUC_TRA_CAR-GSL: 0.72 in 2011-2015 for Germany, 0.36 in 2025; the 2025-2050 path stays). drop_before_start applies to the coefficients too, but only where the same entry also has a value at or after the start year (the gasoline cars' flow terms are given for 2011 only and stay): 1,468 values. The size-class minimum shares (TUC_TRA_Car_Exe/Lom/Sma/Upm in Scen_UC_TRA/TypeUC: 0.99 x the 2010 mix, constant; Germany's small cars 0.395 against 0.33 in 2019) are rewritten by tra.py from the 2019 fleet (stock x mileage of its classes; test `test_car_size_shares_from_the_base_year_fleet`); in the next regeneration.

Next families, from the fourth solve's 2019 slack: the car fleet's fuel and size shares (TUC_TRA_CAR-GSL,
TUC_TRA_CAR_SMA, TUC_TRA_CAR-LPG, TUC_TRA_BUS-CNG), the power system's dispatch and adequacy (UC_VARI_MINDISP,
UC_VARI_CAP_SYSTEMADEQUACY, UC_VARU_CAP_EEPP_*), electricity trade calibration (UCE_BASE-*-CALIB-*), the old
dwelling stock's path (UCR_OLDSTOCK-*, CY and EL), district heat in services (RCUC-LO_C_ES-SH-*_HET: the v4
correction C3 found them infeasible already), pumped-storage discharge (UC_PHS-STG_DISCHLIMIT).

A third action, `skip_start_year`, makes a UC apply from the period after the start year: `run_folder` lists its
periods (UC_T_EACH, without 2019) in the regions where it is on; without UC_T_EACH a UC applies to every period. For
the forward-looking requirements of the power system, which bound the historical fleet of 2019 (given as stock, not
adaptable): system adequacy (UC_VARI_CAP_SYSTEMADEQUACY, 113 units of slack in 19 regions) and the minimum share of
dispatchable generation (UC_VARI_MINDISP, 132 in 5 regions); test `test_uc_skip_start_year_lists_the_later_periods`.

## 25. District heat's share of space heating, from 2019

Scen_UC_RSD-COM (UC1) pins the base-year heating mix with share UCs: district heat's useful space heat in each
service-building type (RCUC-Lo/Up_C_ES-SH-<type>_HET) and dwelling type (RCUC-Lo_R_ES-SH-<type>_HET) is at least,
and in 2015 at most, the base-year share S, and at most 1.3 S in 2050. S was the published template's own base-year
share (Germany's offices 0.18), which neither JRC-IDEES 2015 (0.104) nor the v5 base year (JRC-IDEES 2019 through
com.py: 0.133) matches: the floors took UC slack in 18 regions in every period (the v4 correction C3 had dropped some
for the same reason). `datapipe/build/shares.py` (in `build.all` after com) writes S from JRC-IDEES 2019 (district
heat's share of the sector's thermal energy service for space heating, EU-27) with the template's structure, floor
0.98 S, base-year cap 1.02 S, 2050 cap 1.3 S, and moves the tables from 2015 to 2019 (test
`test_district_heat_shares_from_2019`). The electricity floors of the same workbook (RCUC-Lo_*_ELC) use a definition
that JRC-IDEES does not reproduce directly (Germany's services: 0.10 in the template, 0.05 in JRC-IDEES): unchanged
until the fourth-solve-after reading shows whether they bind.

## 26. The fifth v5 solve; the corridor on the base year; policy targets from 2020

With the building demands and the first UC re-base the v5 BAU solves to 55,146,394 (nic6; 68.2 M before):
discounted dummies energy 1.1 M, demand 0.6 M, materials 0.08 M, UC slack 3.6 M; gate table 122 of 555 cells within
5 %. What it still leans on, and the changes for the next regeneration:

- Services oil (COMFINOIL, 125 PJ of dummy in 10 regions in 2019): the calibration corridor's floor, interpolated
  between its 2015 and 2030 points (option 1 interpolates without extrapolating), was 252 PJ for Germany against
  139 PJ in the base year (old Eurostat 2015, 266 PJ, on another definition); the dummy produced the aggregate
  directly. `calibration.py` now anchors the corridor on the model's own base year (section 15 amended): 2019 band
  0.9-1.1 B, 2030/2050 the template's factors times B, B from the last solve without the dummies (test
  `test_calibration_corridor_on_the_base_year`). Rerun it when the base year changes much.
- Vans (TLCV, dummy in 26 regions): the existing vans ran at zero, their reduced cost 825 per billion vkm (8,700 per
  billion tkm, above the dummy's 5,555): the EU biofuel target (TUC_EU-BIOFUELTARGET, 9.6 % interpolated into 2019)
  is binding on the base year's biofuel plants (the 2005-2010 vintages; Belgium makes 288 PJ of ETBE and 174 PJ of
  ethanol to meet it) and charges every PJ of diesel. Policy targets steer decisions; the base year is history given
  as stock: the biofuel, renewable and transport-electricity targets and the three 2030 CO2 paths apply from 2020
  (`skip_start_year`, which now also reads the UCs summed over regions, UC_R_SUM; 2,628 period entries).
- District heat's share UCs re-based (section 25), car size shares (section 24): in this regeneration.
- Left: geothermal supply (RENGEO, ELCGEO in AT, FR, HU, IS, 2019-2023), small residential and services heat
  dummies, the old dwelling stock's path (UCR_OLDSTOCK-*, CY and EL), coal and lignite plants' capacity UCs,
  pumped-storage discharge, LPG and CNG vehicle shares, Romania's trade calibration, non-EU car size shares.

The old dwellings' demolition path (UCR_OldStock-*, Stock.csv: each existing dwelling type's capacity fixed every
second year from 2012, from the 2010 stock) is rescaled by `dwellings.py` per region through the 2019 stock at the
same rate: from the 2010 path, the grown 2019 stock had to be demolished early where larger (Austria's flats: 1,816
against 1,439 thousand in 2020) and could not follow where smaller (UC slack in Cyprus and Greece from 2020); test
`test_old_dwelling_stock_path_through_2019`. In the next regeneration.

Noted, not changed yet: the power plants' low-availability companions (UC_VARU_CAP_EEPP_COAL_TH, _LIGNITE_TH...:
cap(EEPP_<fuel>) - cap(LOWAF_EEPP_<fuel>) = 0 from 2015) cannot follow the plants' retirements, as the companions
(no investment cost, life 200) cannot retire: slack of about 58 units over the horizon in BG, DE, HR, HU, which the
published model's free UC slack hid. powerplants.py now gives the existing plants' companions (LowAF_EEPP_* in
SubRES_12) a life of one year, so their capacity is chosen again every period (test
`test_lowaf_companions_can_follow_the_plants`); in the regeneration after the seventh solve.

## 27. The sixth v5 solve; share UCs on the model's base year; vehicle fuel caps from 2019

The sixth v5 solve (corridor on the base year, policy targets from 2020, district heat and car sizes from 2019): 53,100,613
(nic5, 2,504 s); discounted dummies energy 0.67 M, demand 0.18 M, materials 0.02 M; UC slack 2.5 M; gate table 151 of
558 cells within 5 % (122 before). The services-oil, district-heat and policy-target slack are gone, the vans' dummy
down to 9.7. Changes for the next regeneration:

- Share UCs of Scen_UC_RSD-COM: the electricity floors (RCUC-Lo_*_ELC: heating, water heating, cooking, by building
  and dwelling type) took slack in up to 19 regions; their values are the template's own allocation by building type,
  which JRC-IDEES does not reproduce (Germany's offices: 0.10 against 0.06 in the v5 base year). `shares.py` now
  anchors every RCUC row (district heat and electricity) on the model's base year: S is the share of the UC's
  commodity supplied by the processes that take its input commodity, in the last solve's 2019, without the dummies;
  floor 0.98 S, base-year cap 1.02 S, 2050 cap 1.3 S. The district-heat shares agree with JRC-IDEES (0.133).
- Scen_UC_TRA's caps on the CNG and LPG shares of cars, buses and vans (FuelUC, UP, 2011: Germany's LPG cars 0.0098)
  against the 2019 fleet (Poland's LPG cars 0.16): `tra.py` writes 1.02 x the 2019 share (stock x mileage x occupancy
  of the fuel class) and moves the table to 2019 (test `test_vehicle_fuel_caps_from_the_base_year_fleet`).
- The old dwellings' paths (section 26 note) are in this regeneration too.

## 28. The seventh v5 solve

With the share UCs on the model's base year, the vehicle fuel caps from 2019 and the old dwellings' paths through
2019, the v5 BAU solves to 41,056,833 (nic5, 2,450 s; 53.1 M before): discounted dummies energy 1.0 M, demand 0.19 M,
materials 0.02 M; UC slack 1.27 M; gate table 148 of 558 cells within 5 %. The largest dummy left is Sweden's
detached-house space heat (about 10 PJ a year from 2030): UC_FORECASTHEAT fixes delivered district heat to the 2016
Reference's forecast from 2030 (Sweden 153.8 PJ, 129.9 in 2050), which Sweden cannot meet with 2019's heating mix and
the district-heat share floors (UC slack 17 PJ in 2030; the floor's marginal 63-71). `uc_rebase.csv` has a `regions`
column now (empty: all regions), and the forecast is dropped for Sweden only (test `test_uc_rebase_regions_column`).
In the next regeneration with the LOWAF companions' life (section 26 note).

Pumped storage's coupling (UC_PHS-STG_DischLimit: cap(P_ESTHYDPS101) = 1/6 cap(ESTHYDPS101), FX): the power part is
fixed in 2010 from JRC-IDEES (Scen_UC_STORAGE), which run_folder makes past capacity (section 19); the storage part
was built in 2010 by the published model to meet the coupling and, without a fixed investment of its own, had no
capacity in v5 (UC slack in 21 regions in 2019). `powerplants.py` adds its fixed 2010 investment, 6 x the power part
(test `test_pumped_storage_has_its_storage_part`); in the regeneration after the next solve.

## 29. The eighth v5 solve

With the LOWAF companions' life and Sweden's district-heat forecast dropped: 39,717,714 (nic5, 2,265 s; 41.06 M
before); discounted dummies energy 0.60 M, demand 0.18 M, materials 0.01 M; UC slack 0.64 M; gate table 148 of 557
cells within 5 %. Changes for the next regeneration:

- the pumped-storage coupling (storage part, section 28 note);
- `skip_until:<year>`, a fourth action of uc_rebase.csv: the UC applies after that year. The coal capacity without
  CCS (UC_AUCOALWITHOUTCCS, capped on the 2016 Reference path) is below the 2019 fleet in 10 regions, which cannot
  retire early (slack 2019-2020): from 2023;
- the electricity trade calibration (UCE_BASE-IMP/EXP-CALIB-MAX/MIN: 2010-2014 statistics and a 2020 point, nothing
  after) dropped: history, which a trade calibration on 2019-2023 is to replace (Romania took slack);
- the non-EU countries' car size shares (no JRC-IDEES fleet to re-base on) from 2020 (`regions` CH, IS, NO, UK);
- the pumped-storage potential (Scen_UC_ElcPot, AU_ELC_HYPCAP) at least the existing capacity (Scen_UC_STORAGE's,
  from JRC-IDEES): Norway's potential was below its stations (slack in 5 regions in every period); powerplants.py,
  33 values (test `test_uc_skip_until_and_hydro_potential`).
- the gasoline cars' minimum share (TUC_TRA_Car-Gsl, LO, 2011-2050) re-based by `tra.py` on the 2019 fleet: the path
  scaled through 0.98 x the 2019 share (Germany 0.47, then 0.29 in 2025 and 0.03 in 2050), the 2011 row becoming 2019
  and the 2015 row emptied; the uc_rebase row for it removed (test `test_gasoline_share_path_from_the_base_year_fleet`).

## 30. The ninth v5 solve

39,254,969 (nic5, 2,220 s; 39.72 M before): discounted dummies energy 0.58 M, demand 0.17 M, materials 0.01 M; UC
slack 0.27 M; gate table 147 of 557 cells within 5 %. EU totals by sector and carrier: services electricity 1.03,
gas 0.99, oil 0.98, heat 0.97; residential electricity 0.99, heat 1.01, gas 1.09, oil 1.20, coal 1.39, biomass 0.88;
transport oil 1.02, electricity 0.96; industry electricity 1.02, coal 1.26, gas 0.67, oil 0.57, heat 2.46, bioenergy
0.09. Definitions apart (biofuels blended into oil products, ambient heat, industry's autoproducer heat), the gaps
are now the base year's own calibration (the phase-1 gate), part of it the non-EU countries' 2010 templates. The
last notable UC slack, the gasoline cars' share in CH, IS, NO and UK (no JRC-IDEES fleet), applies from 2023
(`skip_until:2020`). Next: a v5 NetZero, to check the base-year rules under its CO2 caps.

The gate's measure, aligned on industry: the model's industrial boilers and CHP autoproducers are "Power and heat"
processes delivering process heat, so the fuel they burn never reached industry in the comparison (Finland's
industrial biomass: 0 against 63 TWh); Eurostat counts the fuel for heat used on site in industry's final
consumption. `validate.autoproducer_heat_fuel` gives industry their fuel in proportion to heat over heat plus
electricity (test `test_validate_counts_industrial_autoproducer_fuel`). EU industry now: bioenergy 0.40 (0.09
before), gas 0.76 (0.67), oil 0.69 (0.57), coal 1.40, electricity 1.02; derived heat 2.46 (470 against 191 TWh): the
IND template's purchased heat, a real gap to look into, as is the biomass (black liquor in pulp and paper).

## 31. Calibrating 2019-2023: heat and gas

The industry's purchased heat (470 TWh against Eurostat's 191) has a cause: Scen_ZATEMP_Calibration's annual bounds
(Heat_Calibration: derived heat into each sector's fuel techs, FLO_BND UP; Gas_Calibration: residential, services and
transport gas, COM_BNDPRD UP; 1.05 x Eurostat in 2010-2014) are before v5's horizon, so nothing capped what industry
buys from the public CHP plants (INDHTH00: 374 PJ in Germany's 2019, Eurostat 179); its fuels went missing in turn
(gas 0.76, biomass 0.40 of Eurostat). `calibration.py` now writes them as bounds of 2019, 2020 and 2023 from Eurostat
(nrg_bal_c: H8000, and G3000 with the manufactured gases, by sector; 1.05 x), the 2013-2014 columns emptied: industry's
heat from 2019 (it is not fixed by any stock), the others from 2020 (the base year is its stocks) - the first piece of
"2020-2023 calibrated" (test `test_heat_and_gas_calibration_on_2019_2023`). In the next BAU regeneration.

The first BAU regeneration with the heat calibration was infeasible. The first suspect was the existing fleet's
availabilities (Other_charact, AFA FX by fuel for ECHP* and EEPP*, the 2010 calibration moved to 2019, section 21),
which fixed the CHP plants' output and with it their heat (about 540 PJ in Germany), so far absorbed by industry's
uncapped heat purchases (the 2.5 x Eurostat). powerplants.py now writes those availabilities as upper bounds
(efficiencies and power-to-heat ratios stay fixed); 2010's capacity factors no longer pin 2019's generation (test in
`test_powerplants_vintages`). This was a correction, but not the cause: derived heat (HETHTH) is an energy carrier
with TIMES's default balance, production >= consumption, so surplus heat is dumped, and the regeneration with upper
bounds was infeasible as well. The cause was the gas side of the same calibration (section 33).

## 32. The first v5 NetZero

The published JRC_NetZero's scenario list on the v5 model (`scenarios/JRC_NetZero_v5.toml`, same chain) solves:
44,676,290 (nic5, 3,513 s; not comparable with the published 54.58 M on the 2010 base year); discounted dummies
energy 0.48 M, demand 0.17 M, materials 0.02 M (the BAU's small 2019 items); UC slack 1.05 M: the electrolyser
capacity floors in 2019-2020 (UC_VARI_CAP_ELECTROL_1, _2: no electrolysers then; now from 2023, `skip_until:2020`)
and the services' district-heat floors (RCUC-LO_C_ES-SH-*_HET, 0.98 x the 2019 share in every period, against
NetZero's electrification in 20 regions; the published model had the same conflict, which v4's correction C3 met by
dropping 76 of them). The base-year rules hold under NetZero's CO2 caps (`docs/data/v5_netzero_diagnose.md`).

## 33. The corridor's floors under the 2020-2023 statistics

The BAU regenerations with the heat and gas calibration (section 31) stayed infeasible after the fleet's
availabilities became upper bounds. Gurobi's feasibility relaxation ended in numerical trouble (status 12, total
violation 551, no point to read), and a variant without the new heat caps was infeasible too. The DD itself shows
the cause: 32 bounds with a floor above a cap on the same variable. The calibration corridor (section 15) bounds the
production of RSDGAS and COMGAS from below by 0.9 x the model's own 2019 value B, interpolated to 0.5 B in 2030
(option 1), and Gas_Calibration now caps the same COM_BNDPRD at 1.05 x Eurostat in 2020 and 2023. Where the model's
2019 is above the statistics, or where gas use fell after 2021 (the gas crisis), the interpolated floor is above the
cap: Finland's services gas in 2023, floor 1.33 PJ against a cap of 0.59; the Netherlands' households, 220 against
211; Cyprus and Malta, a floor where Eurostat has no services gas. 19 regions, in 2020 and 2023. No dummy can relieve
a bound on the variable itself.

`calibration.py` (`reconcile_floors`) now scales each corridor floor of RSD/COM gas and heat (RSDGAS, COMGAS,
RSDHET, COMHET) down, per region, so that its path stays at or below 0.9 x Eurostat in the years of the annual
calibration (2020 and 2023; the base year is left to its stocks). The whole row is scaled (2019, 2030 and 2050),
so the floor keeps its shape; the caps and the UP side of the corridor keep their values. 75 floors are lowered
(17 RSDGAS, 26 COMGAS, 18 RSDHET, 14 COMHET); the district-heat floors go to 0 where Eurostat has no district heat but
the template's base year has some (Ireland, Spain, Portugal, Cyprus, Luxembourg, Malta). Test
`test_corridor_floors_under_the_annual_statistics`.

The heat caps alone could not make the model infeasible, for two reasons: surplus heat is dumped, and Heat_Calibration
writes its cap as FLO_BND per process (TFM_INS on `RSD*`, `COM*` with the description `Fuel Tech*`). That second point
also makes the households' cap loose: RSDHET00 and RSDHTH01 each get the sector's whole cap, so the sector can buy up
to twice the statistic. This is still open; a cap on the sector's total (COM_BNDPRD of RSDHET, as for gas) would fix
it.

To catch this class of error before a solve, `run_folder.py` (`bound_conflicts`) now reads the bounds (ACT_BND,
CAP_BND, NCAP_BND, FLO_BND, FLO_SHAR, COM_BNDPRD, COM_BNDNET, IRE_BND) of output.dd and base_year.dd at the run's
milestones, following TIMES's interpolation options. It stops the chain when a LO exceeds its UP, writing
bound_conflicts.log. On the infeasible case it lists exactly the 32 conflicts, in 2 s; the v5 NetZero case has none.
Test `test_run_folder_stops_on_a_floor_above_a_cap`.

## 34. Geothermal: the resource cap below the base year's use

The largest dummy import of the ninth BAU solve was geothermal energy (RENGEO 43 and ELCGEO 29 units in Austria,
France, Hungary and Iceland, 2019-2023). The geothermal resource MINRENGEO1 ran at exactly 1.00 PJ in 2019 and 2020
in Austria, France and Hungary: Scen_UC_ElcPot's AU_ELC_GEOMIN (UC_RHSRTS UP on MINRENGEO*'s activity) is 1 PJ in
2006 and 2020 in most regions (Iceland 7 and 19, Germany 13.5 in 2020, Italy 20.8), interpolated to GEOELEC's 2050
potentials. The base year's district-heating plants need more (France 12.9 PJ, from elc.py's Eurostat heat output by
fuel), and Eurostat's primary production of geothermal energy (nrg_bal_c, PPRD RA200) in 2019-2023 is France 18-20
PJ, Germany 14-17, Portugal 7-8, Hungary 6-8, the Netherlands 6-7, Iceland 168-175, Italy 212-226.

`powerplants.py` (`geothermal_potential`) now writes Geoth.csv into the overlay with every AU_ELC_GEOMIN value at
least 1.1 x the largest production of 2019-2023 (25 values raised; higher template values, the 2050 potentials of
most countries, stay; Iceland's and Italy's 2050 values are raised to their current production). Test
`test_geothermal_resource_covers_recent_production`. In the regeneration after the one running.

## 35. The corridor anchored on the model and the statistics

Most of the ninth BAU solve's small 2019 dummies are energy services of the existing buildings: services space
heat in 19 regions (offices 10.8 units, SS 5.5, SL 4.5, HR 4.4, HO 4.2, SR 3.1), residential space and water heat. In
Romania's offices (3.2 PJ of the 10.9 PJ demand imported), every boiler stock runs at its annual availability
(AFA 0.15: gas 1.187 GW x 31.536 x 0.15 = 5.616 PJ, its output), except oil (0.498 GW) and biomass (0.182 GW),
which stand idle; the two would give 3.22 PJ, the dummy. Their fuels are blocked by the calibration corridor: the
UP bound on COMFINOIL and COMBIO is binding (reduced costs -1,419 and -1,475; diesel is worth 14.9 upstream, services
oil 1,434). The 2019 band is 0.9-1.1 x the previous solve's base year B (section 15), so a shortfall in one solve
becomes the next solve's cap; each regeneration moves it by only 10 % + 0.1 PJ. Romania's services bio: B 0.10 PJ,
Eurostat 4.30, cap 0.21.

`calibration.py` now anchors the LO side on min(B, Eurostat 2019) and the UP side on max(B, Eurostat 2019)
(`final_energy`, the template's own definitions; the 2030 and 2050 columns use the same reference times the
template's factors). The base year can settle anywhere between its stock and the statistics without being forced to
either. Regions without the statistic keep B. 316 values change; the largest are where the model's base year is
far from Eurostat (UK households' gas floor 1,162 -> 904 PJ, Spain's industrial gas cap 300 -> 438, Belgium's
household coal floor 74 -> 1.6 PJ: B 82, Eurostat 1.8). The floors under the 2020/2023 statistics (section 33)
apply on top (53 lowered now, 75 before). Test `test_corridor_anchors_on_model_and_statistics`. In the regeneration
after the one running.

## 36. The new nuclear units on their dates

SubRES_00_Nuc-EU (last updated in 2013) gives the units then under construction or committed a fixed investment
(NCAP_BND FX) in a year, with START and END that year; SubRes_00_Nuc-EU_Trans repeats the years among the "plants with
firm commitment". With the base year 2019, run_folder turned the fixed investments before 2019 into past capacity:
Olkiluoto 3 (template 2013), Flamanville 3 (2018) and Mochovce 3-4 (2012-2013), 4 GW, generated from 2019 (the ninth
solve: Olkiluoto 3 46.4 PJ and Flamanville 3 47.3 PJ a year from 2019). Temelin 3-4 (cancelled in 2014) were built
in 2023-2024, and Hinkley Point C and Sizewell C (6.1 GW) in 2023. Scen_ENUC_PlannedKilled, in both cases, kills
Belene and Olkiluoto 4 (and Flamanville 3 at 2016, a year the template does not use).

`datapipe/build/nuclear.py` dates the units from `model/v5/nuclear_plans.csv`, one row per unit with the source of
its date:

| unit | template | v5 | basis |
|---|---|---|---|
| Olkiluoto 3 (FI) | 2013 | 2023 | regular operation since April 2023 |
| Flamanville 3 (FR) | 2018 | 2025 | grid connection December 2024 |
| Mochovce 3 (SK) | 2012 | 2023 | commercial operation October 2023 |
| Mochovce 4 (SK) | 2013 | 2025 | start-up expected 2025-2026 |
| Temelin 3-4 (CZ) | 2023-2024 | cancelled | tender cancelled in 2014 |
| Paks 5-6 (HU) | 2026, 2031 | 2035 | under construction since 2025, operation in the early-to-mid 2030s |
| Hinkley Point C 1-2 (UK) | 2023 | 2030 | EDF: first unit 2029-2031 |
| Sizewell C 1-2 (UK) | 2023 | 2040 | final investment decision July 2025, first power in the late 2030s |

The years are milestones of the v5 periods (an investment at 2025 serves the period 2024-2027). A cancelled unit
loses its fixed investment and starts in 2100 (the template's own way, Olkiluoto 4). The capacity options with an
upper bound only (Dukovany 5, Kozloduy 7, Polish and Italian units...) are left as they are: the model chooses
them. Paks II and Sizewell C are taken at the later end of the operators' ranges, a BAU convention; a scenario can
move them. Test `test_new_nuclear_units_on_their_dates`; `nuclear` runs after `powerplants` in `datapipe.build.all`.

## 37. The existing fleet's heat ratios and efficiencies from 2019

Other_charact (Scen_Power_from_JRC-IDEES-2015) calibrates the existing power and CHP plants by input fuel: AFA (upper
bounds since section 31), EFF FX and CHPR FX, 2010 values moved to 2019 (section 21). How they act in TIMES-OS:
NCAP_CHPR and NCAP_AFA are interpolated and extrapolated over every vintage (`prep/interpolation.py`), so the single
2019 value is the heat-to-power ratio of the whole existing CHP fleet; ACT_EFF has SubRES values by vintage
(1970-2015, e.g. 0.405-0.477 for Germany's gas CCGT CHP), so the 2019 value is the efficiency of the 2016-2019 vintage
only. Compared with JRC-IDEES 2023 (PowerGen, 2005-2019, gross and net), the template's efficiencies match net
electricity / fuel input of 2010 best (median deviation 10 %); its ratios match no heat definition (median 29 % off).

`powerplants.py` (`charact`, `recalibrate`) now writes JRC-IDEES 2019's values into Other_charact: EFF = net
electricity / fuel input by country, fuel and plant type (electricity only, CHP), CHPR = distributed heat / net
electricity of the CHP plants. Only fleets burning at least 1 PJ count, efficiencies within a range by fuel (gas
0.25-0.62, hard coal 0.2-0.47, lignite 0.2-0.45, biomass 0.12-0.45, oil 0.2-0.5), ratios within 0.1-5 and CHP total
efficiency at most 0.92; elsewhere generation and fuel input are attributed inconsistently (Italy's oil plants at
117 %, Finland's gas at 106 %) and the template's value stays. 195 values (61 + 67 efficiencies, 67 ratios), EU-27;
CH, IS, NO and the UK keep theirs. At 2019's CHP electricity the template's ratios imply 1,279 PJ of CHP heat, the
2019 ratios 1,074 PJ (Poland 276 -> 178, France 137 -> 76, Germany 259 -> 240), closer to Eurostat's derived heat now
that consumption is capped by it. The AFA caps are left as they are: one year's capacity factor extrapolated to every
period is a calibration device for the base years only, and replacing it needs its own decision. Test
`test_fleet_heat_ratios_and_efficiencies_from_2019`. In the regeneration after the one running.

## 38. The tenth v5 solve; the share UCs from 2020, the services' district-heat floors dropped

The BAU with sections 33-37 (`JRC_BAU_v5-20261201-144505`, nic6) solves: 38,400,113 (ninth: 39,254,969). The run
folder's bound check found no floor above a cap. Discounted cost of the dummies: energy 204,464 (576,600 before),
demand 46,777 (167,152), materials 4,892, UC slack 213,824 (274,566); the geothermal, Malta's bunkers and the light
commercial vehicles' dummies are gone (sections 34, 35). Left (`docs/data/v5_diagnose.md`): residential space heat
in 5 regions over the horizon (Estonia, Latvia, Lithuania, Portugal...), the base year's residential cooling (9
units in 26 regions), small 2019 items (services' space heat, industrial demands in CH, HR, NO, SE, Croatia's
biomass), and the share UCs' slack. The gate table (`docs/data/v5_gap_2019.csv`): 181 of 557 cells within 5 %
(147); EU totals by sector and carrier: industry's derived heat 1.03 x Eurostat (2.46), gas 0.87 (0.76), oil 0.78
(0.69), bioenergy 0.73 (0.40), coal 1.62 (1.40); services 0.98-1.02 for electricity, heat, gas and oil, bioenergy
0.27; households 0.99-1.06 for electricity, heat, gas and bioenergy, oil 1.19, coal 1.39; transport oil 1.03
(biofuels are counted in the model's blended oil products; ambient heat is not a model carrier).

The share UCs of Scen_UC_RSD-COM (UC1: district heat and electricity in each building type, floors 0.98 and caps
1.02 x the last solve's base-year share, caps rising to 1.3 x by 2050) carry most of the slack left. The base year
is its stocks (no investment in 2019, section 17), so its shares are a result and the floors, re-based on the
previous solve, miss it in 8-15 regions in 2019. The services' district-heat floors (RCUC-Lo_C_ES-SH-*_HET) also
bind in later periods in Estonia, Latvia, Romania, Slovenia and Germany (and in 20 regions of NetZero), against the
district heat now capped by Eurostat. The published model's UC slack was free (section 14), so it never enforced any
of them where they bound; v4's correction C3 dropped 76 of them in NetZero. Decisions (model/v5/uc_rebase.csv, which
now takes patterns, fnmatch; test `test_uc_rebase_wildcards`):

- the services' district-heat floors are dropped (their RHS removed, 372 values); the caps stay, so district heat
  in services can still grow by at most 30 % in share by 2050;
- every share UC (`RCUC-*`) applies from 2020 (UC_T_EACH from the first period after the base year).

UC1 and the corridor are rebuilt on the tenth solve's base year (`shares.py`, `calibration.py`: 52 floors under the
2020/2023 statistics). In the next regeneration.

## 39. The eleventh v5 solve; the residential heat forecast dropped

With the share UCs from 2020 and the services' district-heat floors dropped (section 38), the BAU solves to
38,198,550 (`JRC_BAU_v5-20261201-160452`, nic6): discounted dummies energy 191,681, demand 27,089, materials 4,147;
UC slack 59,585 (213,824 before), what is left being Ireland's interconnector target, the nuclear life extension
and 2019 items. Gate table 171 of 558 cells within 5 % (181): households' derived heat 1.10 x Eurostat (1.03), as
their 2019 mix is no longer held by the share floors and their heat cap starts in 2020; households' oil 1.12 (1.19).

The largest dummy left is residential space heat in Portugal, Estonia, Lithuania and Luxembourg from 2030 (Portugal
2030: 3.6 units for 1970s detached houses, 3.2 for semi-detached; Estonia's flats 0.9-1.8 a year to 2060). From 2030
Portugal's space heat is worth the dummy's price (2,222) while its biomass, gas and oil boilers stand idle with cheap
fuels (residential biomass 16, gas 82): UC_FORECASTHEAT binds them. Scen_ForecastDelHEAT fixes each region's
residential space-heating fuel use (the heaters' inputs weighted by 1/efficiency, all fuels: oil 1.33, biomass 1.54,
gas 1.25, electricity 1) at an external forecast of delivered heat in 2030 and 2050 (Portugal 14.9 and 12.0 PJ),
interpolation option 5, so from 2030. Section 28 dropped it for Sweden, read then as district heat; it is the whole
residential heating. As an equality it pins the residential heating fuel use of every region in 2030-2060 to a
forecast made on other demands; the published model never enforced it (its UC slack was free). It is now dropped in
every region (`uc_rebase.csv`). The run folder applies uc_rebase after xl2times, so the twelfth BAU solve reuses the
eleventh's DD (`JRC_BAU_v5-20261201-163613`, nic6; 87 values removed), and the NetZero regeneration under way takes
the rule at its run-folder step.

## 40. The twelfth v5 solve: dummies in the base year only

Without UC_FORECASTHEAT (section 39) the BAU solves to 37,732,838 (`JRC_BAU_v5-20261201-163613`, nic6; the nic5 copy
of the race cancelled): discounted dummies energy 81,456 (191,681), demand 27,187, materials 4,147, UC slack 61,096;
together 0.46 % of the objective. Every dummy is now in 2019: residential cooling (9 units in 26 regions), services'
space heat and cooking in a few regions (Belgium, Croatia, Romania, Switzerland...), industrial demands outside the
EU-27 and Sweden (paper IPL, IPH), Croatia's and Cyprus's residential heat and biomass. The UC slack left is Ireland's
interconnector target (2030-2060), the nuclear life extension (5 regions) and 2019 items. Gate table: 168 of 558
cells within 5 % (EU sector totals: buildings' electricity, heat, gas and oil 0.96-1.03 for services, households'
heat 1.10 and oil 1.16; industry coal 1.65, oil 0.70, bioenergy 0.75; services' bioenergy 0.28).

## 41. The flats' coolers

The largest dummy of the twelfth solve is the flats' space cooling in 2019 (9 units in 26 regions, 9-18 % of their
demand; the houses' cooling has none). `cooling.py` (section 13) split each region's cooler capacity among the
dwelling types by dwellings x kW (2 per flat, 5 per house) with one availability for all, while All_Stock gives a
flat half a house's cooling: Italy's flats had 53.8 % of the capacity and 59.2 % of the demand, Belgium's 12.5 and
15.1 %. The capacity is now split by the types' base-year cooling demand (`demand_shares`: the overlay's dwelling
stock by process times All_Stock's cooling input per dwelling, which reproduces the solved model's split exactly);
the total, and so the availability, are unchanged. Test `test_cooler_capacity_follows_the_dwellings_cooling_demand`.
In the next regeneration.

## 42. The gate's industry in the old blast-furnace convention

The gate table showed industry's coal at 1.65 x Eurostat, all of it in the steel countries (France 42 TWh against
10, Poland, the UK, Belgium, Italy, Czechia). The model's iron and steel includes the blast furnaces (coke and
injected coal into IISBLAFUR00, the furnace gases burnt in finishing and autoproducer plants), as the IND template
is built on the old balances (datapipe.build.ind.balance), while the gate took FC_IND_E of the 2019 methodology,
where the furnaces' inputs are transformation (TI_BF_E) and energy-sector use (NRG_BF_E). This was plan item B1,
listed in validate.py as not aligned. With --carriers the gate's industry is now ind.balance's B_101800 (old
convention), mapped to the gate's carriers (`old_carrier`: solid fuels and the steel works' gases Coal); ambient heat,
which the old codes lack, stays from FC_IND_E. Test `test_gate_industry_in_the_old_blast_furnace_convention`.

On the twelfth solve: industry's coal 0.77 x Eurostat (345 TWh against 450; France 42 against 44, Italy 17 against
17, Germany 69 against 125), gas 0.91, oil 0.70, bioenergy 1.04 (285 TWh in the old codes' products); gate 172 of
558 cells within 5 %. The real industry gaps are now Germany's coal and France's gas (73 against 119 TWh) and oil (7
against 33): the IND template's specific consumptions by fuel and process (IIS.csv and the others) are its own
2010-era values, which ind.py does not recalculate (it updates the balance and the physical outputs); France's steel
finishing burns 2.31 PJ of coal per Mt of steel. Recalibrating those coefficients on JRC-IDEES 2019 by subsector is
the next industry step. Open: Eurostat's industry BIOE is larger than the sum of its components in nrg_bal_c (Germany
211 PJ against 114: solid biofuels 86, renewable waste 23, biogas 3, liquid 3; Finland 226 against 177); the old
convention uses the components, as the template does.

## 43. The v5 NetZero with sections 33-39

`JRC_NetZero_v5-20261201-170258` (nic5) solves: 42,768,261 (the first v5 NetZero, section 32: 44,676,290).
Discounted dummies energy 81,594, demand 27,692, materials 4,373; UC slack 121,183 (1,046,012): the electrolyser
floors and the services' district-heat floors are gone. Its dummies are the BAU's 2019 items (`docs/data/
v5_netzero_diagnose.md`) plus 2.3 units of ELCBFT in Norway in 2060. The slack left: Ireland's interconnector target,
the nuclear life extension, and the industry structure UCs of aluminium and paper (TUC_ISTRUC_ALU-HHE, ALU-ANO, PUP-MEC,
10-14 regions over the horizon), which the BAU meets; to look at with the industry recalibration.

## 44. The thirteenth v5 solve

With the flats' coolers (section 41) the BAU solves to 37,716,750 (`JRC_BAU_v5-20261201-190914`, nic6): the cooling
dummy is gone; discounted dummies energy 64,607 (81,456), demand 27,187, materials 4,146, UC slack 61,802; together
0.42 % of the objective, all in 2019 but for the UC slack of Ireland's interconnector and the nuclear life
extension. The 2019 dummies left: services' space heat and cooking (Belgium, Croatia, Romania, Switzerland:
section 41's open item), industrial demands in CH, NO and SE (paper), Croatia's, Cyprus's and Greece's residential
water heat and cooking, Italy's MISRIR. Gate table 172 of 558 cells within 5 %.

## 45. The gate counts blended biofuel and ambient heat

Two of the gate table's largest gaps were measurement. The Sankey counts the blenders' output (TRADST, TRAGSLSP95)
as oil products, so transport's bioenergy was 0 against Eurostat's 214 TWh and its oil 3 % high; `validate.blended_bio`
moves each sector's share of the blenders' bio input (over their output of the blend; their fossil input is in kt,
without an energy content) to Bioenergy. The Sankey has no carrier for the heat pumps' ambient heat, which Eurostat
counts in final consumption (RA600: households 77 TWh, services 66); `validate.ambient_heat` takes what the
buildings' electric heaters deliver beyond their electricity (heat pumps, or an efficiency above 1), the electricity
shared between heating and cooling outputs. Test `test_gate_counts_blended_biofuel_and_ambient_heat`.

On the thirteenth solve: transport oil 1.00 x Eurostat (1.03), transport bioenergy 0.65 (139 TWh against 214: the
blend in 2019 is below the actual one; Germany's diesel 2.6 % bio), ambient heat 0.31 in households and 0.72 in
services (the base year's heat pumps); gate 176 of 559 cells within 5 %. The transport blend is a calibration to do:
the EU biofuel target UCs apply from 2020 (uc_rebase), so the 2019 blend is the cheapest, not the actual one.

## 46. The 2019-2023 biofuel blend from Eurostat

The EU biofuel targets (TUC_EU-BIOFUELTARGET) apply from 2020 (uc_rebase, section 24), so the 2019 blend was the
cheapest one: Germany's diesel 2.6 % biodiesel against Eurostat's 5.2 %, transport bioenergy 0.65 x Eurostat. The
blenders BLDDSL (biodiesel into TRADST) and BLDGSLSP95 (ethanol and ETBE into TRAGSLSP95) take their fossil input in
kt but report their biofuel as green certificates (GREENCERT-FIN, PJ). `calibration.py` (`biofuel_shares`,
`biofuel_sheet`) writes a new sheet of Scen_ZATEMP_Calibration (in both cases' scenario lists), Biofuel_Calibration:
UC_CAL_BIODSL and UC_CAL_BIOGSL in each region, certificates - 0.97 x share x blend output >= 0 in 2019, 2020 and
2023 (RHS option 1: no extrapolation; the targets take over), the share being Eurostat's: biodiesel (R5220B, R5220P)
over all transport gas oil including the maritime bunkers' (the model's bunkers burn TRADST), bio-gasoline (R5210B,
R5210P) over transport petrol. Germany 5.2/7.6/7.1 % for diesel in 2019/2020/2023, France 7.4/7.2/7.7 %. The corridor
is re-based on the thirteenth solve at the same time. Test `test_biofuel_blend_calibrated_on_eurostat`. In the
next regeneration.

## 47. The fourteenth v5 solve; the biofuel shares capped at what the blending can reach

With the biofuel blend (section 46) the BAU solves to 37,798,355 (`JRC_BAU_v5-20261201-202553`, nic6). The UC came
through xl2times as written (Germany: +1 on BLDDSL's GREENCERT-FIN, -0.0504 on its TRADST, RHS LO 0 in 2019, 2020,
2023). Transport: bioenergy 1.02 x Eurostat (0.65), oil 0.99; gate 181 of 559 cells within 5 % (176). Discounted
dummies energy 59,747, demand 24,515, materials 3,198; UC slack 142,376 (61,802): UC_CAL_BIODSL in Finland, Norway
and Sweden in 2019 (39 units) and UC_CAL_BIOGSL in Iceland and Norway in 2023. In 2019 the diesel blend is FAME only
(the HVO and Fischer-Tropsch plants are not in the base year's stock) and tops out at 8.6 % in the three, whose 2019
diesel had 12-25 % with HVO; the petrol blend stays at E10's 6.7 % (energy) in 2019 and 2020 and reaches 13.6 % in
2023 (Norway's 2023 statistic: 22.7 %). The calibrated shares are now capped at what the blending can reach
(`calibration.capped`: diesel 8.5 % in 2019, petrol 6.5 % in 2019-2020 and 13 % in 2023); the higher statistics are
the Nordic HVO and high blends, a structural item of the supply side. Test extended. In the next regeneration.

## 48. The fifteenth v5 solve

With the biofuel shares capped (section 47) the BAU solves to 37,714,663 (`JRC_BAU_v5-20261201-214620`, nic6; the nic5
copy of the race cancelled): UC slack 61,198 (142,376; the biofuel UCs meet their caps), discounted dummies energy
59,748, demand 24,520, materials 3,198; together 0.39 % of the objective. Transport bioenergy 1.02 x Eurostat, oil
0.99; gate table 180 of 559 cells within 5 %. The UC slack left is Ireland's interconnector target (2030-2060), the
nuclear life extension (5 regions) and 2019 items (onshore wind's non-decreasing capacity, Nordic paper structure).

## 49. Industry's fuel mix: the gap by subsector, and the plan

`docs/data/v5_industry_gap_2019.csv` compares the fifteenth solve's 2019 fuel use by country, subsector and carrier
(the subsectors' processes' inputs; the "Industry (general)" processes are the fuel techs, INDGAS00 and the like,
which only pass the fuels on) with Eurostat's old-convention balance by subsector (B_101805 iron and steel, B_101810
non-ferrous, B_101815 chemicals, B_101820 non-metallic minerals, B_101840 paper, the other indicators together).
Electricity matches by subsector (it follows the activity levels, which ind.py updates); the fuels do not, because the
INPUT coefficients by process and fuel (VDA_FLOP in IIS.csv, IAM_ICL_ICH.csv, ICM_ILM_IGF_IGH_INM.csv, IPP.csv,
IOI.csv...) are the template's own 2010-era values, which ind.py does not recalculate. France: chemicals gas 36 PJ
against 120, minerals gas 24 against 70 and oil 5 against 26, other industries oil 9 against 83, paper biomass 0
against 34; Germany: minerals gas 24 against 105, paper gas 34 against 79, other industries oil 11 against 81. The
model's heat purchases (INDHTH00) reach the subsectors through steam commodities and show as 0 there.

The plan (a builder after ind.py, in Python, decision D11): for each EU-27 country, subsector and process, the fuel
coefficients rescaled so that the subsector's 2019 use of coal, gas, oil and bioenergy matches Eurostat's old
balance: first the subsector's total fuel, then its mix, moving each process's fuel between carriers in proportion
to the subsector's target mix where the process takes several fuels; process-specific fuels (the blast furnace's
coke, the steel works' gases, feedstocks) keep theirs. The base for the scaling is the solved model's 2019 use (as
for the corridor), and the activity levels and electricity are untouched.

Where the fuel goes changes the plan. In France most of industry's gas and biomass go through single-fuel
technologies (process heat and steam by fuel: IOIPRCGAS00/01, IOIPRCBIO00/01, INMPRCBIO01...), not the multi-fuel
processes with fixed coefficients (steel's, 142 PJ of coal). Their mix is the model's choice among the existing
units (00, stocks by fuel from the 2010 template scaled with production) and new ones (01). The new ones have no
investment cost in the template (NCAP_COST 0), so the base-year rule (section 17, NCAP_COST > 0 only) does not keep
them out of 2019: France's other industries built 1.9 GW of new biomass and 2.1 GW of new gas process heat in 2019 and
ran them at 50 and 57 PJ, while the existing oil units (1.7 GW) cannot carry the 83 PJ of oil Eurostat reports. So
the recalibration is of the existing units' stocks by fuel (the 00 processes' STOCK, from Eurostat's 2019 fuel mix by
subsector), with the 01 units kept out of the base year, and only then of the multi-fuel coefficients.

## 50. The second v5 NetZero

With sections 41-47 (flats' coolers, biofuel blend) `JRC_NetZero_v5-20261201-215025` (nic5) solves: 42,747,768
(42,768,261). Discounted dummies energy 60,180 (81,594), demand 26,207, materials 3,429; UC slack 119,313 (121,183):
Ireland's interconnector target, the nuclear life extension, and the aluminium and paper structure UCs
(TUC_ISTRUC_ALU-HHE, ALU-ANO, PUP-MEC, PUP-CHE; 8-14 regions), which only NetZero leans on; they go with the industry
recalibration (section 49).

The fifteenth solve's 2019 investments show the base-year rule's other gap. It bounds NCAP_BND UP 0 in 2019 for
processes with NCAP_START <= 2019 and NCAP_COST > 0 (section 17, narrowed after the biomass supply); processes without
a START, the existing technologies (00) among them, can still invest in 2019 when their stock falls short: other
industries' electric machine drives (IOIMCHELC, 442 units in 21 regions), chemicals' (ICHMCHELC, 133), cement's
drying and finishing (ICMDRYPRD, ICMFINPRO), the steel finishing (IISFINPRO), besides the trade and storage links
and the services' fuel techs (no cost); and the zero-cost new units (01) above. Blocking them all would turn every
short base-year stock into a dummy, so it goes with the recalibration of the industry stocks: the existing units'
stocks by subsector and fuel from Eurostat 2019 (and JRC-IDEES 2019 for the useful-energy split), then NCAP_BND UP 0 in
2019 for every industry process (00 and 01), then the multi-fuel coefficients.

## 51. The new industry units out of the base year

The IND template's stocks of existing units are already recalculated from the 2019 balance by ind.py (France's other
industries: process heat from gas 86.8 PJ, light fuel oil 41.5, LPG 9.0, biomass 8.3, coal and coke 4.3: 151.6 PJ,
the 2019 demand). The fifteenth solve left them partly idle (gas 30.9 of 86.8, the oil units almost unused) and built
new units instead (gas 56.5, biomass 49.9 PJ). The new units (vintages 01, 05, 10...) have no START, and some no
investment cost (IOIPRCGAS01, IOIPRCBIO01), so the base-year rule did not reach them: 771 units built in 2019 across
industry (IOIMCHELC01 442, ICHMCHELC01 133, ICMDRYPRD01 89...). `run_folder.base_year_bounds` now also bounds every
new industry unit at 0 in the start year (`NEW_INDUSTRY`: I + subsector code + a vintage other than 00, from the
topology; 4,526 processes x regions; the existing units, the fuel techs IND... and the other sectors keep the old
rule). Test `test_base_year_keeps_new_industry_units_out`. Where an existing stock is short of its 2019 demand, the
dummy will show it. The sixteenth BAU solve reuses the fifteenth's DD with the new run folder
(`JRC_BAU_v5-20261201-232503` on nic6 and `-232509` on nic5, the first to start kept).

## 52. The sixteenth v5 solve: industry on its existing stocks

With the new industry units out of 2019 (section 51) the BAU solves to 37,864,661 (`JRC_BAU_v5-20261201-232509`,
nic5). Industry's 2019 fuels follow the existing stocks: gas 0.97 x Eurostat (0.91), oil 1.06 (0.70), bioenergy 0.89
(1.04), coal 0.76, electricity 0.99, heat 1.01; gate 181 of 554 cells within 5 %. The price is new 2019 dummies where
an existing stock or a 2010 coefficient falls short (discounted: energy 96,317, materials 28,199, demand 52,965): the
blast-furnace slag for cement (MISBFS, 11.5 Mt in 24 regions: the existing cement finishing, ICMFINPRO00, takes a
2010 slag share, 6.4 Mt in Germany against 3.7 Mt of slag from the furnaces, which the new units, with less slag, had
made up), the minerals' heat (INMHTH, 8 PJ, 9 regions), paper (IPL, IPH) and pulp (MPPPUP), other industries' process
heat in 5 regions (IOIPRC, 3 PJ). And UC slack in 2019 (115,554): Scen_UC-IND's shares of process heat (INDPRC: gas and
electricity floors, coal caps by subsector, 2010 values for 2011 on: Germany's other industries gas >= 0.76), which the
new units had met; the base year's mix being its stocks', they now apply from 2020 (`uc_rebase.csv`, TUC_LO_I*PRC-IND*,
TUC_UP_I*HET-INDCO). The seventeenth solve reuses the DD with that rule. The 2019 dummies are the next industry items:
the cement slag share, the minerals' heat and paper's stocks.

## 53. The seventeenth v5 solve

With Scen_UC-IND's process-heat shares from 2020 (section 52) the BAU solves to 37,754,526 (`JRC_BAU_v5-20261202-002425`,
nic5): UC slack 63,205 (115,554), discounted dummies energy 80,758, materials 29,028, demand 12,291 (52,965: the paper
demands now met); together 0.49 % of the objective. Industry: gas 0.95 x Eurostat, oil 1.01, coal 0.77, bioenergy 1.20
(the floors on gas no longer hold the 2019 mix); gate table 187 of 555 cells within 5 % (181), the best so far.

## 54. The existing cement's slag within the furnaces' supply

The largest dummy of the seventeenth solve is blast-furnace slag (MISBFS, 11.5 Mt in 24 regions, 2019). The existing
finished cement (ICMFINPRO00) takes clinker and slag in fixed proportions: a 2010 default for all regions (column
"2010": 0.767 clinker, 0.233 slag) and some countries' own (Germany 0.772 and 0.228). Slag comes only from the
country's blast furnaces (0.25 t per t) and ferrochrome furnaces (1.2 t per t), and is not traded: Germany's cement
needed 6.4 Mt against 3.7 from its furnaces, and Greece, Portugal, Ireland, Denmark, Cyprus, Bulgaria, Croatia and
others, which have no blast furnace, took the default 23 % slag. The new cement units (less slag) had covered it
before section 51. `datapipe/build/cement.py` (after ind, in `datapipe.build.all`) caps each country's slag share at
0.98 x its furnaces' slag over its cement production (the overlay's IIS and ICM stocks), the rest going to clinker,
whose kilns (ICMDRYPRD00, sized on the cement output) have the room: Germany 0.228 -> 0.129, the Netherlands 0.517 ->
0.348, Sweden 0.490 -> 0.264, 0 without furnaces; 28 countries. Test `test_cement_slag_within_the_furnaces_supply`.
In the next regeneration.

## 55. The eighteenth v5 solve; the cement's zero slag

With the cement's slag capped (section 54) the BAU solves to 37,745,735 (`JRC_BAU_v5-20261202-021416`, nic6; the nic5
copy of the race cancelled): discounted dummies energy 80,523, materials 19,720 (29,028), demand 12,368; UC slack
63,627; gate 187 of 557 cells within 5 % (industry gas 0.95, oil 1.03, coal 0.77, bioenergy 1.20). The slag dummy
halved (6.3 Mt, 16 regions), not gone: the countries without furnaces got their slag share as "0.0" in their own
columns, xl2times drops a 0, and the row's 2010 default (0.233) applied in 2019 (Greece: VDA_FLOP 2010 MISBFS 0.233,
2019 MCMCLK 1.0, no 2019 slag). `cement.py` now writes every country explicitly, leaves the cell empty where there is
no slag, and clears the slag row's 2010 default; rerun on ind.py's sheet (test updated). In the next regeneration.

## 56. The third v5 NetZero

With sections 33-54 (the new industry units out of 2019, Scen_UC-IND from 2020, the cement's slag) the NetZero solves to
42,786,936 (`JRC_NetZero_v5-20261202-021348`, nic6). Discounted dummies energy 80,218, materials 20,509 (the slag,
section 55 to come), demand 15,081; UC slack 125,503: as the BAU's, plus the aluminium and paper structure UCs
(TUC_ISTRUC_ALU-HHE, PUP-MEC) over the horizon and the gas turbines' capacity link (UC_VARU_CAP_EEPP_NATGAS_OCGT) in
2019.

The published cases leaned on their free UC slack far more (data/JRC_BAU and data/JRC_NetZero, IMPDUCZ): 227 UCs with
slack in the BAU and 245 in NetZero, among them the direct air capture's capacity link (UC_VARU_CAP_SNK_DAC: 17.5
million units in NetZero, 0.6 million in the BAU), the CCU and electrolyser links, the EU and 15 % interconnection
targets, and every industry structure UC (cement's dry process, steel's scrap, pulp's chemical and mechanical shares,
aluminium's Héroult, anode and recycling shares). In v5 the slack has a price (section 14), and the structure UCs
left in NetZero (0.13 M discounted, 0.3 % of the objective) are kept as the template states them: dropping them would
widen NetZero's options beyond the published scenario's definition, though not beyond what its solution did. A
scenario variant can drop them through uc_rebase.

## 57. The nineteenth v5 solve

With the cement's zero slag as empty cells (section 55) the BAU solves to 37,732,751 (`JRC_BAU_v5-20261202-035209`,
nic6; the nic5 copy of the race cancelled): the slag dummy is gone; discounted dummies energy 81,030, materials 8,262
(19,720; pulp, MPPPUP, left), demand 12,370; UC slack 63,121; together 0.44 % of the objective, all in 2019 but for
Ireland's interconnector target and the nuclear life extension. Industry: gas 0.95 x Eurostat, oil 1.03, coal 0.77,
bioenergy 1.20; gate 186 of 557 cells within 5 %. The 2019 dummies left: Iceland's low-voltage electricity (ELCLOW, 5.1
PJ), the services' space heat and cooking (Belgium, Croatia, Romania, Switzerland; section 41's open item), Croatia's
and Cyprus's residential heat, pulp (MPPPUP) and paper (IPH).

## 58. The existing hydro on its 2019 capacity

The nineteenth solve's largest dummy is Iceland's low-voltage electricity (ELCLOW, 5.1 PJ in 2019): Iceland is short
of power in 2019 (marginal value up to 23,581, 41 in 2020), the dummy landing on the cheapest commodity. Its existing
dams (EUHYDDAM00) are 1.163 GW and ran at their availability (28.5 PJ) against Eurostat's 48.5 PJ of hydro power in
2019; from 2020 new capacity fills the gap. The stocks come from BY_Trans' HYDRO_CAP_ACTBND, which holds every
region's dams and run-of-river at the template's 2010 capacity to 2100 (no overlay so far; powerplants.py updated
the thermal fleet only). 2019 hydro generation in the model ran 0.4-1.8 x Eurostat by country (the UK 0.4, Iceland
0.6, Germany 0.7; Portugal, Poland and Bulgaria 1.7-1.8, 2019 being dry in some).

`powerplants.py` (`hydro_capacity`, `hydro_stock`) now writes the stocks into an overlay of that sheet: EU-27 from
JRC-IDEES 2023's 2019 net capacity, reservoirs for the dams and run-of-river for EUHYDRUN00 (Germany 1.17 -> 0.41 and
2.98 -> 3.71 GW, France 12.6 -> 11.3 and 5.3 -> 8.5, Finland 3.0 -> 1.4 and 0 -> 1.9); Iceland's dams on Eurostat's
2019 hydro generation at their annual availability in the model (0.7776): 1.976 GW. CH, NO and the UK keep the
template's. The availabilities are unchanged. Test `test_existing_hydro_from_2019_capacity`. In the next regeneration.

## 59. The twentieth v5 solve; the hydro potentials

With the existing hydro on its 2019 capacity (section 58) the BAU solves to 37,954,133 (`JRC_BAU_v5-20261202-215412`,
nic5; the nic6 copy of the race cancelled). Iceland's power dummy is gone; 2019 hydro generation is 1,736 PJ against
Eurostat's 1,680 (by country median 1.06 x); gate 190 of 557 cells within 5 %, the best so far. Discounted dummies
energy 64,352, materials 8,266, demand 12,210. But the UC slack rose to 327,128: Scen_UC_ElcPot's capacity potentials
of run-of-river (AU_ELC_HYRCAP, 73.5 units in 15 regions over the horizon) and large dams (AU_ELC_HYLCAP_LC: Belgium,
Slovakia), which count the existing capacity with the new and were the template's, now below the 2019 stocks (France's
run-of-river 8.5 GW). As for pumped storage (section 29), `powerplants.hydro_potential_existing` raises them to at
least the 2019 capacity in every year (75 values). Test extended. In the next regeneration.

## 60. The fourth v5 NetZero

With sections 33-58 the NetZero solves to 42,986,976 (`JRC_NetZero_v5-20261202-215349`, nic5): discounted dummies
energy 66,652 (80,218), materials 8,907 (20,509: the slag gone), demand 14,534; UC slack 386,798, of which the
run-of-river potential below the 2019 stocks (AU_ELC_HYRCAP, 73.5 units in 15 regions) that section 59 raises; the
rest as before (Ireland's interconnector, the nuclear life extension, the aluminium and paper structure UCs). The next
NetZero regeneration takes section 59.

## 61. The twenty-first v5 solve

With the hydro potentials at the 2019 capacity (section 59) the BAU solves to 37,691,370 (`JRC_BAU_v5-20261202-235209`,
nic5; the nic6 copy cancelled): UC slack 64,363 (327,128), discounted dummies energy 64,354, materials 8,266, demand
12,210; together 0.40 % of the objective, all in 2019 but for Ireland's interconnector target and the nuclear life
extension. Gate table 188 of 557 cells within 5 %. The 2019 dummies left are the services' space heat and cooking
(Belgium, Croatia, Romania, Switzerland), Croatia's and Cyprus's residential heat, pulp (MPPPUP) and paper (IPH).

## 62. The service buildings' 2019 floor area on the recalculated stock

The services' 2019 space heat and cooking dummies (Belgium, Croatia, Romania, Switzerland) are not the heat
intensities: the model uses VT_EUReg_COM's (Building_stock, com.py's 2019 values; Scen_ForecastDelHEAT_Tert's own do
not reach the DD), and the offices' heaters cover the intensity times the floor-area stock exactly (Belgium 83.82 x
0.3484 = 29.2 PJ). The floor-area demand is higher: ServBldg_Projection's 2019 point is the published 2010 floor area
(section 23), which com.py's recalculated stock (Building_stock's NCAP_PASTI) no longer equals in every country
(Belgium's offices 86.95 against 83.82). The difference was built new in 2019 (3.1 units in Belgium) and its heat,
the base year's heaters being stocks, imported as a dummy. `dwellings.py` (`service_stock`) now writes the 2019 point
at the overlay's stock (the 2060 point kept); about 40 values change, by a few percent. Tests
`test_service_floor_area_demand_on_the_recalculated_stock` (and the older one adapted). In the next regeneration.

## 63. The fifth v5 NetZero

With sections 33-59 the NetZero solves to 42,724,213 (`JRC_NetZero_v5-20261202-235034`, nic5): the run-of-river
potential's slack is gone, UC slack 124,035 (386,798): Ireland's interconnector, the nuclear life extension, the
aluminium and paper structure UCs (section 56) and the gas turbines' capacity link in 2019; discounted dummies energy
66,652, materials 8,907, demand 14,534 (the BAU's 2019 items).

## 64. The twenty-second v5 solve

With the service buildings' 2019 floor area on the recalculated stock (section 62) the BAU solves to 37,683,551
(`JRC_BAU_v5-20261203-015211`, nic5; the nic6 copy cancelled): Belgium's services dummies are gone; discounted dummies
energy 56,743 (64,354), materials 8,266, demand 12,210; UC slack 64,348; together 0.38 % of the objective. Gate table
189 of 557 cells within 5 %. The 2019 dummies left: the services' space heat and cooking in Switzerland (template
data), Croatia and Romania (Romania's oil-fired heaters need more oil than Eurostat's, section 35), Cyprus's and
Croatia's residential heat, pulp and paper (progress.md's open item).

## 65. The gate's bioenergy as its components

The services' bioenergy stood at 0.28 x Eurostat in every country, while the model matches JRC-IDEES (Germany's
services: 1,528 ktoe of biomass for space heat, 17.8 TWh; model 18.0). The gate took nrg_bal_c's aggregate BIOE, which
does not close the sectors' totals: with the components (solid biofuels R5110-5150_W6000RI, charcoal R5160, liquid
biofuels R5210-R5290, biogas R5300, renewable municipal waste W6210) the households', services' and industry's final
consumption add up exactly to TOTAL (Germany's households 671.6 TWh), with BIOE they exceed it (689.9; Sweden's
services 58.2 against 46.8). The excess is not ambient heat or solar. The gate's Bioenergy is now the components
(validate.py; test `test_gate_bioenergy_closes_the_balance`); section 42's open question on industry's BIOE was the
same. On the twenty-second solve: households' bioenergy 1.26 x Eurostat (676 TWh against 535), services' 0.79, industry
1.19, transport 1.04, agriculture 0.57; gate 186 of 547 cells within 5 %. The households' bioenergy over the statistic
is now a gap to look at (the RSD template's wood use).

## 66. The households' corridor capped on Eurostat

On consistent definitions (section 65) households burn 1.26 x Eurostat's bioenergy (676 TWh against 535): France 113
against 76, Germany 96 against 75, Sweden and Norway twice the statistic. JRC-IDEES 2019, on which rsd.py builds the
heaters, matches Eurostat (France 77.6 TWh). The RSD template sizes each heater stock to deliver 1.4-2 x its fuel's
2019 useful heat (France's gas heaters 506 PJ at their availability against JRC-IDEES's 266, biomass 284 against 203),
so the base-year mix is the model's choice and the cheap biomass runs at its limit; the corridor, the only device on
the mix, had its UP side on max(B, Eurostat) since section 35, which carried the excess from solve to solve (France's
RSDBIO cap 449 PJ). For the households (`calibration.UP_ON_STATS`) the UP side is now Eurostat alone (France 296 PJ,
Germany 289); the LO side and the other sectors keep min/max (the services' heaters are sized exactly, where the max
anchor avoids dummies). The corridor is re-based on the twenty-second solve at the same time. Test extended. In the
next regeneration.

## 67. The twenty-third v5 solve: only the households' biomass on Eurostat

With every household fuel capped at 1.1 x Eurostat (section 66) the BAU solves to 38,050,102 (`JRC_BAU_v5-20261203-
033701`, nic5): households' bioenergy 1.05 x Eurostat (1.26), electricity 1.00, gas 1.05, oil 1.10; but the energy
dummies rose to 410,826 (56,743): water heating and cooking in 11-18 regions and space heat in Cyprus, Croatia,
Portugal and Sweden, all in 2019. The caps on RSDBIO and RSDFINOIL bound in most regions (France's duals -1,463 and
-1,224): the cooking and water heating stocks cannot switch fuel (the LPG for cooking is under RSDFINOIL), and the
UK's household demand is above the statistic (88 units of dummies). Only the biomass, the cheap fuel that distorted
the mix, keeps its UP side on Eurostat (`UP_ON_STATS = {"RSDBIO"}`); the other household fuels are back on max(B,
Eurostat). Corridor re-based on the twenty-third solve; test extended. Gate on this solve: 189 of 544 cells.

## 68. The twenty-fourth v5 solve; the households' heaters on their useful heat

With only the households' biomass capped on Eurostat (section 67) the BAU solves to 37,805,545 (`JRC_BAU_v5-20261203-
052049`, nic5): households' bioenergy 1.05 x Eurostat, but the 2019 energy dummies stay at 169,185 (cooking in 13
regions, space heat in Cyprus, Croatia, Portugal and Sweden, where the biomass stock has no stand-in), and the
corridor, re-based on the capped twenty-third solve, capped the households' oil at 1.21 x Eurostat (binding again for
cooking). The corridor chases its previous solve; the cause is in the template. TechHeat-RES's heaters can give their
fuel's 2019 useful heat times 1.3-1.4 (stock x availability x activity-to-flow), uniformly within a country, so the
base-year mix is the model's choice. (The households' 2019 space-heat demand is 0.95-1.00 x JRC-IDEES's useful heat;
the R_ES-*-SpHeat-I commodities repeat it.)

`datapipe/build/heaters.py` (after rsd in `datapipe.build.all`) scales each fuel's space heaters' availability, EU-27,
so that their most heat is at most 1.05 x JRC-IDEES 2019's useful space heat of the fuel (biomass, gas, oil, LPG,
solids, district heat, geothermal; the resistive heaters on ConvElc, the heat pumps on AdvElc); a fuel JRC-IDEES does
not have keeps a tiny availability (xl2times drops a 0). 162 country-fuels scaled (Germany x 0.80 for every fuel);
rerunning changes nothing. Test `test_household_heaters_on_their_useful_heat`. In the next regeneration.

## 69. The twenty-fifth v5 solve; the heaters scaled both ways

With the households' heaters scaled down to 1.05 x their fuel's useful heat (section 68) the BAU solves to 38,102,595
(`JRC_BAU_v5-20261203-071120`, nic5): the households' mix is close to Eurostat (electricity 1.00, district heat 1.02,
bioenergy 1.05, gas and oil 1.10, coal 1.15) and the gate table reaches 195 of 545 cells within 5 %, the best so far;
but 166 units of 2019 space heat were dummies in 11 regions (energy dummies 421,892). Some stocks are short of their
fuel's useful heat: France's heat pumps (AdvElc) can give 42 PJ against JRC-IDEES's 154, which the other fuels'
headroom used to cover. `heaters.py` now scales each fuel both ways, to 1.05 x its useful heat (availabilities at most
1; iterated until none moves, so that a rerun changes nothing). Test extended. In the next regeneration.

## 70. The twenty-sixth v5 solve

With the heaters scaled both ways (section 69) the BAU solves to 37,810,316 (`JRC_BAU_v5-20261203-085817`, nic5):
energy dummies 164,519 (421,892), the households' ambient heat 0.86 x Eurostat (0.31: the heat pumps now run), and
their mix near the statistics (electricity 1.01, district heat 1.03, bioenergy 1.05, gas 1.07, oil 1.10); gate 194 of
545 cells within 5 %. The 2019 dummies left in the households are where a corridor cap still binds: the biomass cap of
section 67 (Cyprus, Greece, Norway, Sweden: Sweden's space heat 22 units short) and the oil cap, re-based on the
capped solves (Finland, Norway, Portugal, the UK's cooking 15.6). With the heaters on their useful heat the biomass cap
is redundant: `UP_ON_STATS` is empty again (the option stays, test adapted), and the corridor is re-based on this solve
(the oil caps widen by 10 % with each re-base on a capped solve). In the next regeneration.

## 71. A fast debugging loop for the base year

Twenty-six v5 solves, each a regeneration (xl2times on nic5, ~40 min and its queue) and a full solve (31 regions, ten
periods to 2060: 40-60 min and its queue), most of them for a fix in the base year: a stock short of its demand, a
floor above a cap, a corridor bound that binds. Every fix showed its side effect one full turn later. The loop for the
base year is now cheaper, in three steps, from the cheapest:

1. **`studio check`** (seconds, no solve): C02 (a demand nothing produces), C03 (2019 demand above the existing stock
   times its availability). C03 counted a technology as a way out when its NCAP_START allowed it in 2019; v5 forbids
   new capacity in the base year with NCAP_BND(r, 2019, p, UP) = 0 (run_folder's base_year_bounds, section 22), so
   C03 now counts that bound too (test `test_c03_base_year_investment_bound`). On the twenty-seventh case it flags 20
   (region, demand) pairs, 1.9 PJ short (cooking in Italy and Croatia, water heating in Cyprus and Greece); all 20 had
   a dummy in the twenty-sixth solve, but they are 2 of its 95 PJ of 2019 dummies. The rest are limited by their inputs
   (the corridor's fuel caps, the heaters' fuel shares), which only a solve sees: the check is a filter, not the test.
2. **The fast case** (`JRC_BAU_v5_fast`, `JRC_NetZero_v5_fast`): the v5 case cut to the periods 2019 and 2020 by
   `datapipe/veda/fast_case.py` (the run file's SET MILESTONYR cut, the UC periods of the later years dropped, the
   other DD files linked unchanged). On the twenty-seventh BAU case it is 0.70 M rows and 0.93 M columns against 6.45 M
   and 8.80 M; the job took 3 min 56 s on 16 cores and 30 GB (the twenty-sixth full solve: 57 min 20 s on 40 cores and
   152 GB, of which the barrier 2,213 s against 49 s), and the small job was through nic6's queue in 8 minutes.
   The first fast solve had two UC slacks that the full solve does not: the gasoline cars' share (CH, IS, NO, UK: 51)
   and coal without CCS (29). The run folder starts both in 2023 (`model/v5/uc_rebase.csv`); cut to 2019-2020 they
   had no period left, and TIMES (TIMES-OS too, prep/userconstraints.py) gives a UC without a period in the horizon
   every period. The cut now drops a (region, UC) left without a period (its UC_RHSR* rows: 32 pairs, 175 rows of
   output.dd, listed in the case's fast_case.log); otherwise the 2019-2020 UC slack is the full solve's, UC by UC.
   The base year's capacity is its stock (no investment in 2019),
   so its dispatch, dummies and corridor slack are the full model's, up to what the later periods would change
   through foresight (little in 2019: no investment, the 2019 corridor the same). What binds only after 2020 (the 2030
   targets, the policy UCs, the investments) is out of its sight: a full solve stays the measure of a change and the
   gate. Lower temporal resolution was not used: the timeslice data (availability, load curves, storage) would have
   to be aggregated, and the base year's dummies depend on them. The studio rebuilds a derived case when its base's
   run folder or its overrides are newer than it (`studio.scenarios.stale`, test), so the fast case follows each
   regeneration.
   Fidelity, on the same DD (the twenty-seventh case: full solve `JRC_BAU_v5-20261203-115218`, 37,766,727, against
   the fast one): 2019 dummies 72.5 PJ full, 71.6 fast, the same commodities, shifted among Sweden, Norway and
   Finland (one winter peak, shared through trade); of the 514 cells of the 2019 gate table above 1 TWh, 435 within
   1 % of the full solve and 466 within 5 % (gate: 193 cells within 5 % of Eurostat full, 188 fast); the larger
   differences are industry's (France's heat, Austria's and Denmark's biomass, Slovakia's oil), where the later
   periods weigh on the process choice.
3. **A fix tried without regenerating**: a scenario derived from the fast case (`studio new <name> JRC_BAU_v5_fast`)
   with parameter overrides (zz_overrides.dd, after every other DD file): an availability, a bound, a UC's right-hand
   side, a stock. A fix that works is then made in the templates or `datapipe/build`, and the next regeneration and
   full solve is a milestone with a batch of fixes instead of one per fix.

`datapipe/veda/fast_debug.sh [scenario] [backend]` runs the loop (check, solve, fetch under capped.sh,
`datapipe.diagnose`, the gate's 2019 table) in one command. Tests `test_fast_case_cuts_periods`,
`test_derived_case_rebuilt_when_its_inputs_change`.

## 72. Space heat's winter peak: the country sheets' share where no peak calibrated it

The first use of the fast loop (section 71) read the base year's largest dummies: households' space heat in Sweden
(15.6 PJ), Norway (10.6) and Finland (4.8). Their heaters were not the limit (Sweden's resistive heaters gave 28 of
the 54 PJ they could): electricity in the winter-peak timeslice was, at a marginal value of about 20,000 against 2.4
in the other eleven (Norway, Finland the same). Sweden's model load in that slice (WP: 110 hours, 1.26 % of the year)
is 35 GW of households, services and industry, against a real 2019 peak of about 26 GW; every plant and link ran at
its limit. Each heater follows its demand's profile (COM_FR), and space heat puts 8.37 % of its year in WP, in every
country: 6.7 times the average. Scen_DEMAND_Com-FR's country sheets compute 3.4 % for Sweden's households (3.9 % for
its services) from the monthly degree-days; the table the model reads (N_VEDA_INPUT) replaces every country's WP
share by 8.37 % and takes the difference from the winter day (WD). The value was fitted to the year-2000 peaks of the
18 countries with one in Peak.csv; the other 12 (Cyprus, Denmark, Estonia, Finland, Ireland, Iceland, Lithuania,
Latvia, Malta, Norway, Sweden, the UK) have no observed peak and inherited it. The published 2010 solve had the same
scarcity, hidden at a winter-peak value of 2,202 (just under the dummy price), its heaters free to change fuel; with
the heaters on their 2019 fuel mix (sections 68-69) it shows.

Experiment on the fast case (`JRC_BAU_v5_fast_peak`, 60 overrides: the sheets' WD and WP for Sweden, Finland and
Norway): 2019 dummies 71.6 -> 43.6 PJ, Sweden's and Finland's space heat none, Norway's 3.2; winter-peak values
91-967. `datapipe/build/loadcurve.py` (after demand in `datapipe.build.all`) gives the 12 countries without an
observed peak their own sheet's WD and WP shares for the households' and the services' space heat
(model/v5/SuppXLS/Scen_DEMAND_Com-FR/N_VEDA_INPUT.csv); the 18 calibrated countries and the other ten timeslices are
unchanged, and the winter total WD + WP is checked to be the same. Test
`test_space_heat_winter_peak_from_the_country_sheets`. In the twenty-eighth regeneration.

## 73. Croatia's wood

Croatia's households burned 0.64 x Eurostat's biomass in the fast solve, with 9.6 PJ of space heat from the dummy;
its wood had a marginal value of 1,424 (5-10 elsewhere). The BAU and NetZero cases take the biomass potentials of
Scen_BIOPOT_BIOM16_ForestBAU: Croatia's ten wood categories give 24 PJ in 2019-2020 (roundwood 10.2), against the
62 PJ of solid biofuels it produced in 2019 (Eurostat PPRD; 54 used at home). The other regions short of their own
wood buy it through the wood trade links (Finland 268 PJ in the fast solve, Austria 93), but Croatia sits among the
non-model Balkan columns of that matrix (ScenTrade__Trade_Links, BI), with no link, as does Iceland (which uses none).
`datapipe/build/biomass.py` (after sup) raises the wood potential of the regions outside the wood trade to 1.1 x their
largest 2019-2023 production in 2010, 2020 and a 2023 row (roundwood takes the difference: Croatia +52.9 PJ, 76.9 in
all), from which it returns to the scenario's 23 PJ by 2030; the potentials from 2030 are the scenario's. Test
`test_wood_potential_where_no_wood_is_traded`. Croatia's missing trade links (wood and the other bio commodities) stay
an open structural item for the scenarios. In the twenty-eighth regeneration.

## 74. Electricity trade: the residual-load equations blocked it

Switzerland's services kept 12.8 PJ of space heat and cooking from the dummy in the fast solve, and its electricity in
the winter day was worth 6,722 (Germany 13, France 11, Italy 24): its links to Austria, Germany, France and Italy (the
grid scenario's GI-* lines, 2.4-5.6 GW each) carried nothing in the winter day. Not only Switzerland's: the 23 grid
lines carry 14 PJ in the winter day of 2019 (twenty-sixth solve) against 289 in the published 2010 solve and 165 in the
early `JRC_BAU_v5_inv`; over the year 169 PJ in 2019 and 275 in 2020 against 1,665-2,053 published in 2016-2025.

The cause is the residual-load method of Scen_SepDb-ZIET_VAR (with _NoStor in the BAU run): from 2015 it counts
imports like wind and solar (UC_VAR4_IMP: an accounting process ELE_VAR_4IMP equals each region's imports, timeslice by
timeslice; UC_VAR1_USE: useful + excess = renewables + imports; UC_VAR2_EXC_*: the excess at least a regression's
share of renewables + imports minus demand net of the existing nuclear), and the excess must be absorbed by
curtailment, storage or conversion (UC_VARI_CurStorTr, LO 0, in every timeslice but the winter peak: hence the
winter-peak trade that remained). The published cases never enforced it (their UC slack was free); the phase-0
corrected cases (priced slack) kept 2010-2020 trade only through the electricity trade calibration (UCE_BASE-IMP/EXP-
CALIB, 2010-2014 statistics and a 2020 point; 1,300-1,700 PJ), and theirs collapsed after 2020 (629 in 2025, 92 in
2050). v5 dropped that calibration with the 2010 base year (section 24); its 2019-2023 replacement was an open item.

Experiment `JRC_BAU_v5_fast_trade` (the winter-peak overrides of section 72 and UC_VARI_CurStorTr relaxed in
2019-2020; fast case, nic5): the grid lines carry 1,394 PJ in 2019 (244 with the method), Switzerland's dummies go
(13.6 PJ -> 0) and its winter-day power value from 6,722 to normal; the 2019 dummies 43.6 -> 28.1 PJ (Croatia's 10 its
wood, section 73). The EU's imports add up to Eurostat's (1,465 PJ against 1,463) but not country by country (Norway
exports 3.3 x and imports nothing, Belgium imports 2.8 x).

Fixes, in the twenty-eighth regeneration:
- `model/v5/uc_rebase.csv` drops UC_VAR4_IMP: the imports leave the residual-load method (ELE_VAR_4IMP, free, stays
  at zero); the domestic wind and solar surplus is still to be absorbed. Closer to the published behaviour than the
  priced method, under which the trade collapsed in every period (the phase-0 corrected cases from 2025).
- `datapipe/build/trade.py` (after loadcurve) rewrites Scen_ZATEMP_Calibration's ELC_Trade_calib on Eurostat 2019,
  2020 and 2023 (E7000 IMP/EXP): UCE_CAL-IMP/EXP-MIN/MAX bound each country's yearly imports and exports to 0.85-1.15 x
  the year's flow (+0.5 PJ), on the same links as the original (TB*, GI*, IMPELC-*/EXPELC-*; ELCHIG, GN1),
  interpolation option 1 (nothing after 2023). Switzerland has no Eurostat balance and no bound, as before. The four
  UCE_BASE-* rows of uc_rebase.csv go with the sheet they dropped. Test `test_electricity_trade_calibrated_on_2019_2023`.
- `datapipe/veda/slurm/v5_full.sh` runs its heavy local steps (the workbooks, the run folder) under scripts/capped.sh
  and is itself started as a light unit: the heavy-job slot is free while it waits on nic5 (the fast loop's checks and
  fetches waited behind it).

## 75. The twenty-eighth regeneration, read with the fast loop

With sections 72-74 the fast 2019 solve (`JRC_BAU_v5_fast-20261203-144418`, run by `fast_debug.sh` right after the
regeneration: 7 minutes from submission to the gate table) imports 19.8 PJ of dummies (71.6 on the twenty-seventh
case): Sweden's, Finland's and Switzerland's are gone, Norway's 3.2, Croatia's 0.5 (its wood), and the grid lines
carry 1,757 PJ. The gate's 2019 table: 195 of 544 cells within 5 % (fast). Left, to read next: Romania (its industry
burns 1.19 x Eurostat's electricity, 1.16 its gas, 1.37 its coal, and its imports need 8.8 PJ of slack on the new
cap), Cyprus (power short in every timeslice, value 1,946), pulp (2.3 PJ in five regions), the cooking and water-
heating stocks of check C03 (Italy, Croatia, Slovakia, Romania, Czechia, Lithuania, Cyprus, Greece: 2.5 PJ), space
heat in Greece, Slovenia, Norway and Malta.

Cyprus: its oil plants run at half their capacity on cheap fuel (heavy fuel oil 10.4, distillate 16.6) while its
power is worth 1,946 in every timeslice. The residual-load method holds them too: UC_VARU_ACT/CAP_<plant> tie each
thermal plant's activity and capacity to a low-availability twin (LOWAF_EEPP_HFO_TH: NCAP_TLIFE 1, inputs
LOWAF_PEAK_HIGHAF and LOWAF_PEAK_LOWAF, the latter 6.67 per unit), whose utilisation commodities run short on an
island without links (LOWAF_BASE_LOWAF from the dummy, 0.5 PJ). Next: how the method's utilisation chain should act
in the base years (it applies from 2015, after the published base year).

The twenty-eighth full solve (`JRC_BAU_v5-20261203-144304`, nic5): 37,437,661 (twenty-seventh: 37,766,727); 2019
dummies 20.0 PJ (the fast case: 19.8), the later periods none to speak of; the gate's 2019 table 203 of 545 cells
within 5 %, the best so far (193). UC slack: Romania's new import cap (11.3, 2019-2023), Ireland's 15 % interconnection
target from 2030 (UC_INTERCONN_INV_MS_15PCT, 5.7), nuclear life extensions (3.8), the wind capacity UCs.

## 76. The existing fleet's availability on 2019 capacity factors; pulp

Cyprus's power was short in every timeslice although its oil plants ran on cheap fuel: they ran exactly at their
availability caps (Other_charact AFA UP, by fuel and EEPP*/ECHP*: heavy fuel oil 0.515, distillate 0.19). Those caps
are 2010's capacity factors, carried to 2019 by `calibration_year` (fixed in the published model, upper bounds since
section 31). In the fast 2019 solve of the twenty-eighth case 108 of the 234 fleets with a cap ran exactly at it
(coal and gas CHP in 15 regions each, lignite, Greece's gas CHP at 0.102, Romania's lignite CHP at 0.309):
the base year's power mix was 2010's. `powerplants.availability` (in `powerplants.write_v5`) sets the caps to 1.1 x
2019's capacity factor (JRC-IDEES 2023: net generation / net capacity, by fuel, electricity-only and CHP plants),
within 0.02-0.95, for fleets of at least 20 MW (216 values; Cyprus's heavy fuel oil 0.742, its 37 MW of oil CHP that
generated nothing 0.02; Romania's coal CHP, 1,096 MW without generation in JRC-IDEES, 0.02). The caps stay the
existing fleet's for its life, as the 2010 ones did. Test `test_fleet_availability_on_2019_capacity_factors`.
Experiment `JRC_BAU_v5_fast_afa` (the caps as overrides on the fast case, 342 fleets): Cyprus's power is no longer
short (its value 1,946 -> 52), but the CHP plants that also give industry its heat, lowered to 2019's electricity
capacity factor, left 4.5 PJ of industry's low-temperature heat to the dummy (Croatia, Sweden); objective +25,000, gate
190 (195). The caps now only rise: the larger of the sheet's and 1.1 x 2019's, and a cell the sheet leaves empty (its
default, 0.9) stays empty: 80 caps raised, none lowered (Cyprus's heavy fuel oil 0.515 -> 0.742).

Pulp (2.3 PJ of the dummy material in five regions): Austria's virgin pulp stock is 0.545 Mt (chemical 0.363,
mechanical 0.182; the IND workbook's split), against 2.09 Mt of pulp in JRC-IDEES 2023's 2019; its recycled pulp is
held by its input (1.6 of 3.1). Hungary makes no pulp (JRC-IDEES: 0) but its paper needs some, and the model has no
pulp import or trade: the dummy. Open, with the IND port (decision D11): the virgin pulp stocks on JRC-IDEES's pulp
output, and a pulp import at a world price.

## 77. The households' water heaters, cookers and missing heat pumps

The check C03 found the base year's cooking and water-heating stocks 1-3 % short of their demand (Italy, Croatia,
Slovakia, Romania, Czechia, Lithuania; Cyprus's and Greece's water heating). The cooking stocks give exactly JRC-IDEES
2019's useful cooking of each fuel (stock x availability x capacity factor; availabilities all 1), the water heaters
about 1.1 x, but Cyprus's solar water heaters 0.92 x. Cyprus's, Greece's and Slovenia's space heat stayed short with
every fuel's heaters at 1.05 x: their heat pumps, which JRC-IDEES gives 0.75, 4.4 and 2.5 PJ, have no stock in
TechHeat-RES (nor Croatia's 1.0, Romania's, Malta's, Luxembourg's), and the availability scaling of section 68 cannot
raise a stock of zero.

`datapipe/build/heaters.py` now does the three end uses (space heat, water heating, cooking: END_USES): each fuel's
devices give 1.05 x the fuel's useful energy, space heat both ways as before, water heating and cooking up only (to
close gaps; space heat had shown that taking headroom away can open others); where an availability would pass 1 the
stock takes the rest (the cookers; Lithuania's heat pumps); and `seed` gives a system that JRC-IDEES has and the
template does not (heat pumps) a stock of 1.05 x its useful heat, spread over the dwelling types as the country's
other heaters' heat, at the template's availability and activity-flow factor. 100 cooking fuels, 23 water-heating
fuels (mostly solar), seven countries' heat pumps; rerunning changes nothing. Tests
`test_water_heaters_and_cookers_with_headroom`, `test_heat_pumps_seeded_where_jrc_idees_has_them`. In the twenty-ninth
regeneration, with section 76's availabilities.

## 78. Industry's corridor on Eurostat alone: rejected

Romania's industry burns 1.16 x Eurostat's gas and 1.37 x its coal (electricity 1.19, which the corridor does not
bound), and its imports take the new cap's slack: its corridor's UP side is 1.1 x max(the previous solve, Eurostat),
so an excess stays (gas: 130.9 PJ allowed against Eurostat's 97). Experiment `JRC_BAU_v5_fast_ind` (the
`UP_ON_STATS` option for INDFINGAS and INDFINSOLID: 38 bounds of 2019 lowered to 1.1 x Eurostat, Germany's solid fuels
487 -> 390 PJ), on the twenty-eighth fast case: 2019 dummies 19.8 -> 24.8 PJ (the materials' three times: Italy
4.4), industry's gate cells within 5 % 51 -> 52 of 139, Romania's import slack unchanged (8.8). The industry's
processes cannot switch fuel freely: a fuel's cap becomes a material's shortage. Not adopted; industry's calibration
is in its coefficients (the IND template's port, decision D11). The comparison shows the larger gap: Germany's
industry coal at half of Eurostat's (62.5 TWh against 125.3, in the gate's old blast-furnace convention), its
bioenergy at 1.7 x.

## 79. The twenty-ninth regeneration (sections 76-77), read with the fast loop

The fast 2019 solve of the twenty-ninth case (`JRC_BAU_v5_fast-20261203-163344`): dummies 10.8 PJ (19.8 on the
twenty-eighth): Cyprus's, Greece's, Slovenia's, Italy's and Malta's are gone. Left: Romania 3.3 (industry's coke-oven
gas, services' heat), Norway 3.2 (space heat; it is not in JRC-IDEES, its electric heaters at their limit), pulp
(Austria 1.5, Hungary 0.5, Slovakia 0.2), Switzerland's services 0.9, industry's process heat (Belgium, Norway).
New: Malta's heat-pump capacity caps (UC_RSD_HPCAP-*_MAX, the number of heat pumps its dwellings may have) took 66
units of slack: the seeded stock (section 77) was sized at Malta's own availability, 0.005-0.02, so the same heat took
four times the units. `heaters.seed` now uses at least the device's median availability over the countries that have
a stock of it: Malta's semi-detached houses 4.6 thousand heat pumps (cap 22.8), Cyprus's and Greece's well within
theirs. Test extended. In the thirtieth regeneration.

## 80. Where the gate's gaps are (twenty-eighth solve), and the households outside JRC-IDEES

The gate's 2019 table of the twenty-eighth full solve, cells above 1 TWh, by sector: industry 52 of 139 within 5 %
and 505 TWh of absolute gap (15 % of its 3,305), households 31 of 140 and 325 TWh (10 %), services 71 of 113 and 120
TWh (7 %), transport 40 of 78 and 163 TWh (3 %), agriculture 9 of 56 and 83 TWh (25 %). By carrier, bioenergy is the
worst (11 of 92 cells). The largest cells: the UK's households' gas (344 TWh against 279), Germany's industry coal
(63 against 125), France's industry gas (89 against 119), Germany's industry bioenergy (55 against 32), Spain's
industry gas (87 against 108), Germany's agriculture oil (6 against 25), the UK's households' electricity (125
against 104).

The households of the UK, Norway, Switzerland and Iceland keep the template's 2010 inputs (JRC-IDEES 2023 covers the
EU-27 only; `rsd.py`), and `heaters.py` cannot calibrate them. Eurostat's household end uses (nrg_d_hhq, 2019) cover
the UK and Norway: space heating 993 PJ of final energy in the UK (gas 755), 124 in Norway (electricity 81, ambient
heat 21). With JRC-IDEES's EU-27 ratios of useful to final energy by system (gas 0.69, oil 0.63, biomass 0.70,
district heat 0.83, resistive 0.79, heat pumps 2.97 with their ambient heat), their useful space heat is about 690
PJ in the UK (810 with condensing boilers' 0.85) against the model's 894, and about 103 PJ in Norway against 56: the
UK's demand is too high (its gas 1.23 x Eurostat), Norway's too low (its electricity 0.90 x). Next: the UK's and
Norway's 2019 demands of space heat, water heating and cooking on this estimate (`demand.py`), and their devices on
it (`heaters.useful` for countries outside JRC-IDEES); Switzerland (SFOE's end-use analysis) and Iceland later.
Industry, the largest gap, is in its coefficients: the IND template's port (decision D11; 106,420 formulas in 25
sheets: to rebuild from JRC-IDEES 2023's processes rather than formula by formula).

## 81. The twenty-ninth full solve; solar without headroom

`JRC_BAU_v5-20261203-165209` (nic6): 37,633,985 (twenty-eighth: 37,437,661; the difference is Malta's heat-pump slack,
fixed in section 79 for the next regeneration); 2019 dummies 11.3 PJ (the fast case: 10.8); gate 199 of 545 cells
(203). Lost: Germany's and France's households' solar (8.97 TWh against Eurostat's 8.11; 2.62 against 2.31), Greece's
households' electricity (its seeded heat pumps), Latvia's and Portugal's gas, by little; won: Greece's bioenergy.
Solar is free to run: with 5 % headroom its water heaters ran at their most, 1.05 x the useful heat. `heaters.py`
gives solar no headroom (HEADROOM_BY: 1.0; the water-heating sheet rebuilt from before section 77's scaling). Test
adapted.

## 82. The UK's and Norway's households on Eurostat's end uses

Section 80: the UK's and Norway's households keep the template's 2010 inputs. `datapipe/build/outside.py` (after rsd,
before heaters in `datapipe.build.all`) takes Eurostat's household end uses (nrg_d_hhq 2019: space heating, water
heating, cooking by fuel) to useful energy at the model's own device efficiencies of the country (gas boilers 0.9,
oil 0.8, biomass 0.7, resistive 1.0, heat pumps the mean of air 2.5 and ground 3.0, with their electricity inferred
from the ambient heat Eurostat reports: RA600 / (COP - 1)); at the model's efficiencies the devices then burn
Eurostat's fuel. It scales the per-dwelling inputs (All_Stock INPUT: R_ES-*-SpHeat-I by construction period,
-WatHeat, -Cook) so that the dwelling stock times them gives that useful energy: the UK's space heat x1.067 (818 -> 874
PJ), water heating x0.81, cooking x0.57; Norway's space heat x2.10 (56 -> 118), water heating x0.70, cooking x0.14
(18 -> 2.5: 0.7 TWh of electricity in Eurostat). `heaters.useful` takes the same estimate for these two countries, so
their devices are on their fuels' useful energy like the EU-27's (Norway's resistive heaters x3.6, its oil heaters
x0.07; the UK's resistive heaters x0.59, its LPG heaters, none in Eurostat, to the tiny availability). Switzerland and
Iceland are not in nrg_d_hhq (SFOE's end-use analysis for Switzerland: later). Test
`test_households_outside_jrc_idees_on_eurostat_end_uses`. In the thirtieth regeneration, with sections 79 and 81.

## 83. Germany's industry coal: the blast furnaces' coefficients (for the IND port)

The largest industry gap of the gate, Germany's coal (63 TWh against 125 in the gate's old blast-furnace convention,
`ind.balance`): the model makes JRC-IDEES's 39.6 Mt of steel (IIS: 39.63), but its blast furnaces (IISBLAFUR00) take
31.7 TWh of coal and 25.5 of coke, 57 in all, about half of what the old convention counts (coke beyond the furnace
gas's equivalent, injected coal and the furnaces' own use moved back into iron and steel). The template's furnace
coefficients per tonne come from its own 2010 formulas, not from the 2019 balance the gate compares with. For the IND
port (decision D11): each process's input coefficients from JRC-IDEES 2023's energy by process (ISI_fec: sinter and
pellets, blast/basic oxygen furnace, furnaces and rolling, finishing) and the balance's blast-furnace inputs, so that
the base year's industry burns the balance's fuels; checked against `validate --carriers` per country.

## 84. The thirtieth regeneration, read with the fast loop; the space heaters' activity-to-heat factor

The fast 2019 solve of the thirtieth case (sections 79, 81, 82; `JRC_BAU_v5_fast-20261203-182520`): Malta's
heat-pump slack is gone, the gate's cells 194 -> 196, the UK's households' electricity 0.97 x Eurostat (1.13),
bioenergy 0.99 (0.53); but 34.9 PJ of the UK's space heat came from the dummy and its gas stayed at 1.25 x, and
Norway's electricity rose to 1.26 x (50.5 TWh against 40). The UK's gas boilers burned 1,050 PJ for Eurostat's 755:
a space heater's heat is its activity times PRC_ACTFLO (the UK's gas boilers: EFF 0.9 x ACTFLO 0.755 = 0.68), and
`outside.efficiencies` had taken EFF alone, so the useful heat it put in the demand was too high. It now multiplies
by the activity-to-heat factor: the UK's space heat 874 -> 671 PJ, Norway's 118 -> 103, their heaters recalibrated
(the UK's gas x0.755). Test adapted. In the thirty-first regeneration.

## 85. The thirty-first regeneration: the UK's space heat and the weather adjustment; appliances next

The fast 2019 solve of the thirty-first case (`JRC_BAU_v5_fast-20261203-192150`): the UK's households' gas 293 TWh
against Eurostat's 279 (357 before), but its electricity 0.83 x and bioenergy 0.81 x, and 26 PJ of its space heat
from the dummy, every dwelling type's heaters at their most. Between the heaters' heat (R_ES-*-SpHeat) and the demand
(R_ES-*-SpHeat-I) the weather adjustment Adj_*-SpHeat (TechHeat-RES's second EFF table: the year's degree days
against the normal's; the UK's 2019 0.915, Germany's 1.077, Norway's 1.0) takes its share: the demand is the heat
times it, so a demand set at Eurostat's useful heat was 9 % above what the UK's heaters, at 1.05 x that heat, could
meet. `outside.adjustment` reads it and the space-heat target is the useful heat times it (the UK's 671 -> 614 PJ).
Test extended. Norway's electricity stays 1.11 x: its lighting and appliances (RLIG, ROEL, RREF, RCDR, RCWA, RDWA)
take 61 PJ against Eurostat's 35 (nrg_d_hhq FC_OTH_HH_E_LE), the UK's 238 against 278: the appliances' base-year
demands and stocks of these two countries on Eurostat next.

## 86. The UK's and Norway's appliances; the appliance projection from the base year

`outside.py` puts the UK's and Norway's lighting and appliances (TechELC-RES: RLIG, RREF, RCWA, RCDR, RDWA, ROEL,
whose electricity is the 2019 demand times its input per unit) on Eurostat's (nrg_d_hhq FC_OTH_HH_E_LE): Norway x0.573
(61 -> 35 PJ), the UK x1.167 (238 -> 278), demands and stocks together. `demand.py` now starts the appliance
projection from the base year's own demands (TechELC-RES's DEMAND table, `appliance_demands`) instead of the base_all
DD of an older build, whose values had made Switzerland's 2020 demands 1.22 x its 2019 ones and Norway's and Iceland's
0.83 x (no other model region differed by more than 5 %); the projection changed for those four countries' appliances
only. Test `test_appliances_outside_jrc_idees_and_their_projection`. In the thirty-second regeneration, with section 85.

The thirty-first full solve (`JRC_BAU_v5-20261203-191917`, nic5): 37,387,223, the lowest so far; 2019 dummies 35.2 PJ
(the UK's space heat, 26 of them, fixed by section 85); gate 197 of 545; the households' absolute gap 261 TWh (325 on
the twenty-eighth), industry's 509, services' 120, transport's 163, agriculture's 83.

## 87. The thirty-second regeneration (sections 85-86), read with the fast loop

`JRC_BAU_v5_fast-20261203-201626`: 2019 dummies 8.5 PJ, the lowest yet (the UK's gone; left: Romania 3.3, Austria's
pulp 1.5, Switzerland 0.9, Norway 0.8, Hungary's pulp 0.5, Belgium 0.4...). Norway's households on Eurostat in every
carrier (electricity 0.95, bioenergy 1.02, ambient heat 0.98); the UK's gas 1.05, but its electricity 0.82 (85 TWh
against 104) and bioenergy 0.79: each fuel's heaters can give up to 1.05 x its useful heat, so the cheap fuels run at
their most and the dear one gives the 5 % up, and the corridor's LO side, 0.9 x min(the previous solve, Eurostat),
follows the shortfall from solve to solve.

## 88. The UK's and Norway's water heaters and cookers both ways

The UK's household electricity at 0.82 x Eurostat (section 87): its space heaters have 5 % of headroom, but its water
heaters and cookers, the template's (section 77 scaled them up only, for the EU-27's JRC-IDEES-calibrated stocks),
could give 2.9 x (electric water heaters) and 1.4-1.5 x (cookers) their useful energy, and it had no biomass water
heaters for Eurostat's 12 PJ; Norway's cookers 5.8 x. Gas took the headroom. `heaters.py` now scales water heating and
cooking both ways in the UK and Norway (END_USES: `down` is the countries scaled both ways) and seeds any fuel
without devices there (`seed`'s `seeds`: space heat keeps to heat pumps): the UK's electric water heaters x0.37, solar
x0.16, cookers x0.72, its biomass water heaters 12.75 PJ; Norway's cookers x0.18, its oil, gas and LPG water heaters to
the tiny availability. Rerunning changes nothing (a seed is recorded only where a device took it). Test
`test_water_heaters_and_cookers_outside_jrc_idees_both_ways`. In the thirty-third regeneration.

## 89. One per cent of headroom; the dwellings' water-heating and cooking rows

The thirty-second full solve (`JRC_BAU_v5-20261203-201536`): 37,342,267, the lowest yet; 2019 dummies 9.0 PJ; gate 199
of 545. The thirty-third fast case (section 88): the UK's household electricity only 0.84 x (86.7 TWh against 104):
electric space heating 18.9 PJ against Eurostat's 59.2, electric water heating none against 16.3. Across the
households, gas, bioenergy and district heat sit at 1.05-1.10 x Eurostat and electricity low (Poland 0.68, Estonia
0.76, Lithuania 0.77, Hungary 0.78, the UK 0.84; 10 of 27 cells within 5 %): every country's heaters must give exactly
its useful heat (the demand times the weather adjustment over JRC-IDEES's useful heat: 1.000 everywhere), so a 5 %
headroom on every fuel let the cheap ones run at their most and the dear one give 5 % of the total up. `heaters.py`'s
HEADROOM is now 1.01, for space heat, water heating and cooking, both ways in every country (their demands equal the
useful energy in the EU-27 too): 211 space-heating, 161 water-heating and 103 cooking fuels rescaled.

The UK's and Norway's water heating and cooking came out 17-25 % below their target: `outside.py` mapped All_Stock's
rows to the dwelling stock by commodity, and the detached houses' two processes (Rdw_DetH, Rdw_DetH-70) both take
R_ES-DH-WatHeat and -Cook, so each row took both stocks. It now maps by the dwelling process (TechName): the UK's water
heating x1.20, cooking x1.18, Norway's x1.33 and x1.23 to their targets. Tests adapted. In the thirty-fourth
regeneration (the thirty-third's full solve, superseded, cancelled).

## 90. The thirty-fourth regeneration (one per cent of headroom); devices fitted to the dwelling groups too

The thirty-fourth fast solve (`JRC_BAU_v5_fast-20261203-220618`, section 89): the gate's 2019 cells 196 -> 229 (fast),
the households' 29 -> 63 of 140; the UK's household electricity 1.00 x Eurostat, Norway's 1.01, Italy's 1.01 (still
low: Poland 0.79, Lithuania 0.79, Hungary 0.81, Romania 0.83). But the 2019 dummies 8.6 -> 12.5 PJ: Poland's detached
houses' space heat 1.6, Italy's and Croatia's cooking, Greece's water heating: the devices are scaled by fuel, the
same factor over the dwelling groups, and where their spread over the groups is not the demand's, a group went short
once the headroom was 1 %.

`heaters.scale` now also fits each dwelling group (iterative proportional fitting, `_scale_types`): each fuel's devices
to 1.01 x its useful energy and each group's to its share of that total by its need, `outside.type_need`: the dwelling
stock times the per-dwelling inputs, for space heat divided by the group's weather adjustment; water heating and
cooking group the two detached types, whose R_ES-DH-WatHeat and -Cook the DH devices serve. The groups' total counts
only the systems that have devices (JRC-IDEES's "TotalCirculation", the pumps, and geothermal water heating where
there is no device made the two steps fight). Converged to 0.01 %; rerunning changes nothing. Test
`test_household_devices_fitted_to_fuels_and_dwelling_groups`. In the thirty-fifth regeneration.

## 91. Every country's appliances on JRC-IDEES

With the heaters on their useful heat, the households' electricity stayed low in Poland (0.79), Lithuania, Hungary
and Romania: their heating, water heating and cooking took JRC-IDEES's electricity, but their lighting and
appliances took 0.70-0.82 x JRC-IDEES 2023's (TechELC-RES's 2019 demands times their input per unit: Hungary 0.70,
Lithuania 0.72, Slovakia 0.78, Poland 0.79) while France's and Latvia's took 1.21 x. `outside.py` (section 86) now does
every country, appliance by appliance: each 2019 demand and its stock scaled so that its electricity is JRC-IDEES's
(FEC.ktoe.<c>.Res.HH.Appl.<XX>: lighting RLIG, refrigeration RREF, washing machines RCWA, dishwashers RDWA, dryers
RCDR, and TV, IT and the other appliances ROEL), the UK's and Norway's Eurostat's total at the template's split; 162
appliances rescaled, the projection re-anchored (`demand.py`, section 86). Test adapted. In the thirty-sixth
regeneration.

The thirty-fourth full solve (`JRC_BAU_v5-20261203-220427`, one per cent of headroom): 37,393,471; the gate's 2019
table 237 of 544 cells within 5 %, the best yet (199 on the thirty-second); the households 65 of 140 and their absolute
gap 183 TWh (261); 2019 dummies 12.9 PJ. The thirty-fifth fast case (devices fitted to the dwelling groups, section
90): 230 cells (fast), 2019 dummies 9.5 PJ (Poland's detached houses' 1.6 gone; Italy's flats' cooking 0.8 left).

The thirty-sixth fast case (`JRC_BAU_v5_fast-20261204-000308`, section 91's appliances): the gate's 2019 cells
230 -> 246 (fast); the households' electricity within 5 % of Eurostat in 22 of 27 countries (8): left Sweden 1.07,
Portugal 1.09, Greece 1.14, Cyprus 1.38. 2019 dummies 9.5 PJ (Romania 3.3, Austria's pulp 1.5, Norway 1.0,
Switzerland 0.9, Italy's cooking 0.8, Hungary's pulp 0.5, Croatia 0.4, Belgium 0.4).

## 92. The households' device efficiencies on JRC-IDEES

The households' devices now give JRC-IDEES's useful energy, but at the template's efficiencies: the space heaters'
EFF x PRC_ACTFLO equals JRC-IDEES's useful over final energy for most systems, but the heat pumps gave 1.9-2.4 against
2.7-3.2 (Portugal's, Greece's, Sweden's households' electricity 1.07-1.14 x Eurostat, their ambient heat low), the
water heaters' biomass 0.42-0.55 against 0.71-0.82, gas 0.53-0.68 against 0.70-0.81, oil 0.50-0.64 against 0.59-0.72,
solar 0.81-0.95 against 1.0, the cookers' biomass 0.33 against 0.58, gas 0.44-0.49 against 0.58-0.63: for the same
useful energy the households burned more fuel than Eurostat (gas, bioenergy, oil at 1.05-1.15 x in many countries).
`heaters.calibrate_efficiency` (in `heaters.write_v5`, after the scaling, which is on the output side) sets each EU-27
country's system efficiency to JRC-IDEES's useful over final energy by a factor on its devices' EFF: 50 space-heating,
162 water-heating and 84 cooking systems. The UK's and Norway's useful energy was derived at their own efficiencies
(section 82) and stays. Rerunning changes nothing. Test `test_household_device_efficiencies_on_jrc_idees`. In the
thirty-seventh regeneration.

The thirty-sixth full solve (`JRC_BAU_v5-20261204-000835`, section 91's appliances): 37,422,877; the gate's 2019
table 254 of 544 cells within 5 %, the best yet (237 on the thirty-fourth). By sector: households 82 of 140 (65),
their absolute gap 145 TWh (183); services 71 of 113 (120 TWh); transport 40 of 78 (163); industry 52 of 139 (501);
agriculture 9 of 56 (83). 2019 dummies 9.8 PJ, later periods below 0.4 PJ. UC slack: Romania's import cap
(UCE_CAL-IMP-MAX, 11.3, 2019-2023), Ireland's interconnection target (5.7, from 2030), the nuclear life extensions
(3.8).

The thirty-seventh fast case (`JRC_BAU_v5_fast-20261204-005623`, section 92's device efficiencies): the gate's 2019
cells 246 -> 282 of 542 (fast); the households 79 -> 116 of 140 within 5 %, their absolute gap 151 -> 74 TWh (the
gas, bioenergy and oil of most countries within 1 %). 2019 dummies: the pulp of Austria, Hungary and three others
(2.4 PJ), Romania's industrial CHP gas (0.9) and services' heat (sections 93-94), Switzerland's services' heat.

The thirty-seventh full solve (`JRC_BAU_v5-20261204-012227`, nic6): 37,390,248; the gate's 2019 table 289 of 542
cells within 5 %, the best yet (254 on the thirty-sixth); the households 117 of 140 (82), their absolute gap 62 TWh
(145). Industry 52 of 139 (gap 503 TWh), services 71 of 113 (120), transport 40 of 78 (163), agriculture 9 of 56
(83). 2019 dummies 9.8 PJ; UC slack as on the thirty-sixth (Romania's import cap 11.3, section 93).

## 93. The trade with the countries outside the model on Eurostat

The thirty-sixth full solve's largest UC slack was Romania's import bound (UCE_CAL-IMP-MAX, section 74: 8.4 PJ in
2019): its imports from outside the model are fixed (ACT_BND FX), and they alone were near the bound. SubRes_41
(Russia, Belarus, Ukraine, Moldova, Turkey, Tunisia, Algeria, Morocco) and SubRes_42 (Albania, Bosnia, North
Macedonia, Serbia) fix each region's yearly imports and exports: the Balkans' 2010 and 2015 statistics, the others'
projections made in the 2010s for 2020-2030. With the start year 2019 the base years took those projections:
Romania imported 31.7 PJ in 2019 from Moldova (14.0), Turkey (10.6, no line) and Ukraine (6.8), against Eurostat's
7.5 PJ from Serbia (5.7) and Ukraine (1.8); Italy imported 23.7 PJ from Tunisia from 2020 (no line yet); Finland
27.3 PJ from Russia in 2019 but nothing from 2022; Italy's cable to Montenegro (15.1 PJ in 2023) and Morocco's
exports to Spain had no process.

`extratrade.py` (after `trade.py`) sets every region's flow with each partner to Eurostat's (nrg_ti_eh imports and
nrg_te_eh exports by partner, E7000, GWh -> PJ; both added to `config.yaml`) in 2019, 2020 and 2023, and 2025 to
2024's; a flow Eurostat does not have is 0. A partner with 0.1 TWh in one of those years and no process gets one
(in SubRes_41, its ~FI_T, ~FI_Process and availability): imports from Montenegro and Morocco, exports to Turkey,
Moldova, Montenegro, Andorra and Liechtenstein, and Ukraine's processes in Hungary, Poland, Romania and Slovakia
(204 bounds, 7 new processes). Russia and Belarus are 0 from 2025: Finland stopped importing in 2022, and the Baltic
states left the Russian grid in February 2025. The projections after 2025 stay (Scen_BAU-General makes them upper
bounds from 2030); the new processes hold 2025's value (the sheet's interpolation option 5). The rewrite reads the
published sheets only, so rerunning gives the same files. Test `test_extra_eu_trade_on_eurostat`. In the
thirty-eighth regeneration.

Open: the projections from 2030 (Romania 27 PJ from Moldova and 13 PJ from Turkey, Spain 24 PJ from Algeria, Poland
29 PJ from Ukraine) are the published scenario's; they should be reviewed against ENTSO-E's TYNDP when the
scenarios are updated (phase 2).

## 94. The services' JRC-IDEES reconciled with Eurostat

Romania's 2019 dummies (2.1 PJ of the services' space heat and cooking) came from its oil heaters: the services'
devices are sized on JRC-IDEES 2023's useful energy (the template's stocks give exactly each building type's and
fuel's useful heat at AFA 0.15, no headroom), and JRC-IDEES gives Romania's services 12.5 PJ of oil where Eurostat's
balance has 4.5; the corridor (COMFINOIL UP 8.8 PJ, section 35) stopped the oil heaters of three building types, and
the other fuels' devices were full. JRC-IDEES 2023 departs from Eurostat's current balance for the services in 24 of
91 (country, fuel) cells by more than 10 % (154 PJ): oil in France 2.3 x and Romania 2.8 x, Czechia 0.6 x;
bioenergy in Greece 0.2 x, Sweden 0.4 x; gas in Finland 1.6 x; Cyprus's and Malta's gas, which Eurostat does not
have. The gate's services cells were 71 of 113 within 5 % (gap 120 TWh, oil 37).

`com.reconciled` (in `com.overrides`, before the template's recalculation) scales, per EU-27 country and carrier
(oil, gas, bioenergy, heat, coal, electricity, in the gate's products of FC_OTH_CP_E), the final and useful energy of
the carrier's systems (and for electricity the specific uses) by Eurostat over JRC-IDEES, and moves the end-use and
thermal totals by the same amounts: the efficiencies stay, the useful demand follows (Romania's oil x 0.36, France's
x 0.44; Austria's electricity x 0.93, Italy's x 0.94; Greece's bioenergy x 4.4). A carrier JRC-IDEES does not have
is left as it is (Slovenia's and Malta's bioenergy). `shares.py` takes the reconciled shares of district heat. The
template estimates the floor area of the countries without ENTRANZE data from a reference country's by their
thermal consumption, so it moves too (Belgium's offices 83.8 -> 92.7 million m2); `dwellings.py`, which takes the
2019 floor-area demand from that stock, now runs after `com.py` (it ran before, on the previous stock). Tests
`test_services_reconciled_with_eurostat`, `test_service_floor_area_demand_on_the_recalculated_stock`. In the
thirty-eighth regeneration.

Open: the UK's, Norway's, Switzerland's and Iceland's services keep the template's values (the UK's oil 0.38 x
Eurostat, gas 0.86 x): their services need the same treatment as their households (section 82).

## 95. Pulp: the recovered-paper caps on the 2019 need; the pulp mix left to the IND port

The largest 2019 dummy left in the thirty-seventh fast case was pulp (IMPMATZ MPPPUP: Austria 1.46 Mt, Hungary
0.52, Slovakia 0.19, Czechia 0.13). The model has no pulp trade, and the IND template fixes each country's pulp mix
with constant shares (IPP rows 48-50: Austria 5 % mechanical, 10 % chemical, 85 % recycled) of the pulp its paper
production needs. Recycled pulp takes 1.15 t of recovered paper per tonne, whose supply (VT_EUReg_SUP's Reserves,
MINMPPRYC1) is capped at 2005 values in five countries: Austria 2.31 Mt against a 2019 need of 4.0. Austria's
recycled pulp plants ran at 1.6 of their 3.1 Mt and the rest was imported as a dummy.

The mix itself is far from JRC-IDEES 2023's pulp output (virgin pulp, OUTPUT.kt.<c>.PPA.PULP): Germany 9.6 Mt in the
model against 2.3, Italy 4.8 against 0.3, the Netherlands 1.2 against 0.03 (they import market pulp), Finland 4.9
against 11.6, Sweden 6.7 against 12.1, Portugal 1.4 against 2.7 (they export it). Two fast experiments on the
thirty-seventh case:

| experiment | gate (of 542) | industry gap (TWh) | pulp dummies | share-UC slack |
|:---|--:|--:|--:|--:|
| thirty-seventh fast case | 282 | 497 | 2.4 Mt | 0 |
| `_pulpcap`: the five caps raised to 1.01 x the 2019 need | 280 | 497 | 0 | 0 |
| `_pulp`: virgin pulp = min(JRC-IDEES, need), recycled the rest, share UCs and caps rescaled | 281 | 458 | 10.3 Mt | 7.1 |

The JRC-IDEES mix brought Germany's industrial bioenergy from 55.0 to 25.2 TWh (Eurostat 31.8) and Italy's from 20.4
to 6.1 (4.8), but Finland's, Sweden's, Austria's and Spain's chemical pulp stopped at the old stock: its black liquor
(18 GJ/t) and process heat (7.8 GJ/t) need the recovery boilers and CHP the template sizes on the old mix, so the
added pulp was a dummy. Moving the mix means resizing that chain with it, which is the IND template's job: left to
its port (decision D11), with the experiment's overrides as the reference (scenarios/JRC_BAU_v5_fast_pulp). Pulp
trade (Finland's and Sweden's exports, Germany's imports) belongs there too.

`paper.py` (after `ind.py` and `cement.py`) raises each recovered-paper cap to at least 1.01 x the 2019 need: the
recycled pulp stock (IPP's IPPPUPRYC00 STOCK) x 1.15 plus the paper machines' direct input (IPPLOWQUA00, 0.09 t/t) x
their stock, both from the recalculated template; a cap above the need stays (Germany's 15.3 against 11.0). Austria
2.31 -> 4.04, Czechia 0.30 -> 0.45, Hungary 0.11 -> 0.71, Slovakia 0.19 -> 0.41 (2005 and 2050 rows). In the fast
experiment this removed the pulp dummies; Slovakia's industrial oil and electricity crossed 5 % (the pulp now made at
home: 3.6 against 3.4 TWh, 13.0 against 12.3). Test `test_recovered_paper_caps_on_the_2019_need`. In the
thirty-ninth regeneration.

## 96. A region's zero flow over a default of another year (xl2times)

Romania's other 2019 dummy (0.9 PJ of coke-oven gas, GASCOG) fed its sinter plant (IISSINTER00 -> INDCOG00): no
region makes coke-oven gas without coke ovens, and Romania has none (Eurostat 2017-2020: no C0350; it imports coke).
IND's IIS sheet gives the sinter's fuels in the Attribute layout, a default in the year column "2010" (coke-oven gas
0.9) and a value per region column (Romania 0, coke 1.8); the region columns go to the base year. Veda writes a
base-year template's INPUT of 0 only where it overrides another value of the same flow (published DD:
'RO'.2010.'IISSINTER00'.'INDCOG' 0); the fork matched that other value on the year too. With the 2010 base both
were 2010 and the 0 was kept; with 2019 the region's 0 (2019) found no value of its year, was dropped, and the
default 0.9 (2010, extrapolated) applied. The fork (452b962, `_base_zero_flows`) matches on region, process and
commodity only. Checked against the published DD: Veda writes 236 flow coefficients of 0 where the same flow has
another value in another year; the 124 the phase-0 regeneration lacks are SubRES processes (the LowAF CCUS
plants, not used in BAU), outside this rule: noted as open. Test `test_region_zero_over_a_default_of_another_year`
(fork). In the thirty-ninth regeneration.

## 97. The thirty-eighth fast case; liquid biofuels with the oil devices

The thirty-eighth fast case (`JRC_BAU_v5_fast-20261204-021255`, sections 93-94): the gate's 2019 cells 282 -> 300 of
541 (fast); the services 71 -> 88 of 113 within 5 %, their absolute gap 120 -> 82 TWh (oil 36.7 -> 19.2, gas 23.4 ->
16.6, electricity 24.5 -> 17.0, bioenergy 10.0 -> 3.0). Romania's import bound needs no slack any more (UC slack cost
34,351 -> 17,585) and its services' heat dummies are gone. New small services' heat dummies in Sweden (sports and
shops, 0.6 PJ) and France (offices, 0.3).

Sweden's: Eurostat's services' bioenergy (the gate's components) is 1.6 PJ of solid biomass and 2.2 of liquid
biofuels (biodiesel R5220B/P, R5210B), which the model blends into the oil its oil heaters burn (the gate moves the
blend's share back to Bioenergy: `validate.blended_bio`). Section 94 reconciled JRC-IDEES's biomass systems with all
of it (x 2.4); the biomass boilers it sized then met the corridor, whose bioenergy is solid biomass and biogas only
(1.6 PJ), and sat idle while their heat was a dummy. France's: its renewable waste (W6210, 2.4 PJ) was in the
reconciled bioenergy but not in the corridor's.

The liquid biofuels now count with the oil products (`validate.LIQUID_BIO`; `com.products`: the oil systems' target is
O4000XBIO plus the liquid biofuels, bioenergy's the solid biomass, charcoal, biogas and renewable waste), and the
buildings' corridor counts the same (`calibration.BUILDINGS`, households and services: oil with the liquid biofuels,
bioenergy with charcoal and renewable waste; industry and transport unchanged). Sweden's services' oil and
bioenergy then match JRC-IDEES (factor 1.00 instead of 2.4 on bioenergy). The corridor rerun on the thirty-seventh
solve (680 bounds re-based). Test `test_liquid_biofuels_with_the_oil_devices`. In the thirty-ninth regeneration.

The thirty-eighth full solve (`JRC_BAU_v5-20261204-022029`, nic6; sections 93-94): 37,463,939; the gate's 2019 table
304 of 541 cells within 5 %, the best yet (289 on the thirty-seventh); services 88 of 113 (71), their absolute gap
82 TWh (120); households 116 of 140 (gap 63), industry 51 of 139 (508), transport 40 of 78 (163), agriculture 9 of
56 (83). 2019 dummies 8.6 PJ (9.8): pulp 2.3 (section 95), industrial process heat 1.5, Romania's coke-oven gas
0.9 (section 96), the services' heat of Switzerland, France and Sweden (section 97). UC slack: Romania's import
bound needs none any more (section 93); left Ireland's interconnection target (5.7, from 2030), the nuclear life
extensions (3.8) and the 2019 onshore wind floors (3.1).

The thirty-ninth fast case (`JRC_BAU_v5_fast-20261204-030808`, sections 95-97): the 2019 dummies' discounted cost
falls (energy 8,049 -> 3,737, materials 4,857 -> 593): the pulp, Romania's coke-oven gas and Sweden's and France's
services' heat are gone; left Belgium's, Croatia's and Norway's paper (section 98), the dwellings' cooking of
Croatia, Italy and Slovakia (0.7), Switzerland's services' heat (0.9, outside JRC-IDEES and Eurostat) and the clinker
of Iceland and Portugal (0.3). The gate's 2019 cells 300 -> 292 of 541 (fast), all at the 5 % edge: Slovakia's
industrial oil and electricity (its pulp now made at home), Sweden's industrial gas 0.99 -> 0.78 and oil (the
corridor re-anchored on the thirty-seventh solve), Austria's and the Netherlands' services' bioenergy (0.95,
0.91), Spain's industrial oil (0.94), and Sweden's services' oil 0.98 -> 1.22: its oil heaters now burn its 2.2 PJ
of liquid biofuels too, and the gate moves back to Bioenergy only the model's blend share, which is national (the
biofuel blend of Biofuel_Calibration), not Eurostat's 19 % of Sweden's services: open (a buildings' blend).

## 98. Paper: the black-liquor loop (for the IND port)

The thirty-eighth solve's unmet high-quality paper (IMPDEMZ IPH: Belgium 0.67 Mt, Norway 0.62, Croatia 0.13,
Switzerland 0.04) is not a stock shortfall: each country's paper machines (IPPHIGQUA00) have exactly the 2019 demand
as stock. They lack pulp, and the pulp plants lack process heat (IPPHTH): the paper boilers (INDIPPHTH00, below
capacity: Belgium 9.74 of 11.5 PJ) burn fixed fuel shares (FLO_SHAR FX from the 2019 balance through the template:
Belgium's black liquor 17.4 %, biomass 66.8 %, coal 6.3 %...), and black liquor comes only from chemical pulp
(IPPPUPCHE00), which needs that heat. The loop caps the paper sector's heat at the black liquor the chemical pulp
stock can yield over its share: Belgium's 2.14 PJ / 0.174 x 0.79 = 9.74 PJ, the boiler's output. The boiler's
black-liquor share is Eurostat's, the chemical pulp stock the template's constant pulp mix (section 95): they do not
agree. Fixing one share alone cannot work (the FX shares must add up); the pulp mix, the black-liquor yield and the
boilers' fuel shares have to be set together, with pulp trade (section 95). Recorded as a requirement of the IND
port (decision D11), with sections 95's experiment; nothing changed in the model here.

## 99. The steel routes on JRC-IDEES (the IND template's map)

A survey of the IND template for its port (decision D11; summary kept for the port: 25 sheets, 106,420 formulas;
the subsector sheets' input coefficients are hard-coded 2010-era numbers or default x per-country multipliers, not
linked to the balance; their STOCK rows follow the demands through hard-coded shares; JRC-IDEES 2023 gives each
subsector's final energy by process and fuel (FEC.ktoe.<c>.<X>.<process>.<use>.<kind>.<fuel>) and its physical output,
EU-27 only; the blast furnaces' transformation inputs are in its energy balance, TI_BF_E/TO_BF) found the root of
section 83's coal gap: IIS's crude-steel routes (rows 35-40: argon-oxygen, oxygen converter, converter with scrap,
DRI, electric arc, cupola) are hard-coded 2010 shares of each country's steel. Germany's put 55 % on the electric
arc (21.8 Mt against JRC-IDEES's 11.9 in 2019) and 40 % on the converters (17.8 against 27.7), so its blast furnaces
made 12.7 Mt of iron (2019: about 25); Austria's put 90 % on the argon-oxygen route (stainless steel, 6.8 Mt) and none
on the converters, so the model had no Austrian blast furnace (voestalpine's); the Netherlands' 47 % electric (none
in JRC-IDEES).

`ind.route_overrides` (in `ind.overrides`) sets each EU-27 country's two groups from JRC-IDEES's 2019 output: the
converters (BOF, BOF with scrap) take ISI.BF_BOF's share, the electric routes (arc furnace, DRI, argon-oxygen,
cupola) ISI.EAF's, each split within its group as the template's shares (from the published sheet's values: some
cells are formulas), a group the template leaves empty going to its first route. The blast furnaces, sinter and
pellets follow through the template's formulas: Germany's blast-furnace iron 12.7 -> 22.1 Mt, Austria's 0 -> 6.2, the
Netherlands' 2.9 -> 6.0, France's 4.9 -> 7.5, Italy's 5.8 -> 2.7 (electric 13.2 -> 17.4 Mt of steel). `cement.py`
re-derives the slag the furnaces give (Germany 3.4 -> 5.8 Mt). Tests `test_steel_routes_on_jrc_idees`,
`test_cement_slag_within_the_furnaces_supply` (adapted: the stocks from the sheet). In the fortieth regeneration.

Also from the survey, for the port: ind.py's overrides of Demands_Sources rows 27 (other non-ferrous), 56 (ceramics)
and 110 (pulp) are read by no formula; the high-quality paper (IPH) is JRC-IDEES's printing, given a paper machine's
8 GJ/t of heat and 1.02 t of pulp per tonne; the paper boilers' INDBIO (Eurostat's solid biofuels) already contains
the black liquor their INDBLQ adds again (section 98).

## 100. The wind fleet's vintages; the onshore potentials at the existing fleet

UC slack left in the thirty-eighth solve, besides Ireland's interconnection target and the nuclear life extensions:
Scen_UC-ELC's UC_NonDecrWinONCAP (onshore wind capacity not decreasing between periods) in 16 regions in 2019
(Germany 1.5 GW, Denmark 0.6, Spain 0.6), and the onshore potentials AU_ELC_WONCAP_H/M in 2020 (France 0.7, Greece
0.2) and in Cyprus and Luxembourg from 2023.

The first: Germany's onshore wind was 51.1 GW in the model's 2019 and 49.6 from 2020, against JRC-IDEES's 54.2. The
template's (and `powerplants.py`'s) existing fleet puts each technology's capacity of 2000 equally on the vintages
1970, 1980, 1990 and 2000, right for thermal plants; but the wind (and solar) of 2000 dates from the 1990s, and with
a life of 30 its 1970 and 1980 shares were dead before 2019 and the 1990 share retired in 2020: the non-decreasing
UC met a fall it could not hold. Wind and solar (YOUNG: windON, windOFF, PV, CSP) now put their capacity of 2000 on
the 2000 vintage (Germany's onshore wind alive in 2019 and 2020: 54.2 GW; 37 rows of ELE_VEDA).

The second: the medium and high onshore classes' potentials count half the existing stock each (UC_CAP 0.5 of
EEPP_WINDON) plus the class's new units, against a 2020 value from an older projection; France's 7.5 GW per class
was below half its 16.5 GW of turbines, Cyprus's high class had none in 2030 though it has turbines.
`powerplants.wind_potential_existing` raises each year's potential to at least 1.01 x half the onshore fleet alive
that year, like the hydro and geothermal potentials (France 7.5 -> 8.3 GW, Denmark 2.2 -> 2.6, Greece 1.6 -> 1.8;
26 values; Germany's 27.7 already above). Test `test_wind_fleet_vintages_and_potentials`. In the forty-first
regeneration.

## 101. The fortieth fast case; the blast furnaces on Eurostat's inputs

The fortieth fast case (`JRC_BAU_v5_fast-20261204-040358`, section 99's steel routes): the gate's 2019 cells 292 ->
294 (fast), industry's gap 491 -> 484 TWh (Italy's coal 24.9 -> 14.8 TWh, Eurostat 17.1; Germany's coal 64.5 ->
70.3 and gas, France's gas closer); but 8.5 Mt of dummy raw iron (Austria 3.4, the Netherlands 2.0, Belgium 1.6,
Finland 0.9, Spain 0.7), with the slag and the Netherlands' crude steel after it, and the Netherlands' industrial
coal at 0. The furnaces now sized on JRC-IDEES's steel ran part-loaded: the corridor's industry solids
(INDFINSOLID UP) bound in the Netherlands (72.0), Austria (67.0), Belgium (91.7) and Germany (453.1). Two causes:

- the corridor's Eurostat side was the old balances' convention (`ind.balance`), in which the coke equal to the
  furnaces' gas output is transformation; INDFINSOLID counts everything the processes burn, the furnaces' coke and
  coal included. Its counterpart is FC_IND_E + TI_BF_E (2019 methodology): the Netherlands' 99.4 PJ against 65.4,
  Germany's 530.9 against 354.0. `calibration.final_energy` now takes that for industry's solids;
- the furnaces' coke and coal per tonne of iron (IIS rows 146 and 145) are hard-coded 2010-era numbers (default 10
  and 5.2 GJ/t; the Netherlands 8.78 and 10; Germany 7.24 and 9.0): with the furnaces' iron on JRC-IDEES they burnt
  more than Eurostat's. `ind.blast_furnace_overrides` sets them per EU country to Eurostat's transformation input of
  the blast furnaces (TI_BF_E: coke C0311 + C0312, coal the other solids) over the furnaces' iron (the recalculated
  IISBLAFUR00 STOCK, which follows the routes, not these coefficients): Germany 11.6 GJ of coke and 6.6 of coal per
  tonne, the Netherlands 8.1 and 7.1, Austria 9.6 and 3.3, France 13.2 and 8.9. Poland's 24.3 GJ/t of coke shows its
  furnaces' iron too low (its template routes have no regular converter, only BOF with scrap): open, for the port.

And a bug of the recalculation: `evaluate.recompute` wrote back only the Veda tables' formula cells, so an override
of a table's constant (Germany's hard-coded coke) never reached the CSV while a formula cell's (the Netherlands' coke,
=F146*0.878) did. `table_cells` now also takes the overridden cells inside the tables (`also`); the households' and
services' overrides have none (checked: no change there). Test `test_blast_furnaces_on_eurostat`. In the forty-first
regeneration, with section 100.

The forty-first fast case (`JRC_BAU_v5_fast-20261204-051314`, sections 100-101): the gate's 2019 cells 294 -> 296 of
541 (fast), industry's gap 484 -> 437 TWh; industry's coal closer to Eurostat in most countries (Germany 70 -> 87 TWh,
Eurostat 125; Austria 11 -> 20, 21.6; Belgium 18 -> 22, 25.3; Spain 7.6 -> 12.6, 14.5; the UK 28 -> 33, 33.8), past
it in France (52 against 43.5), Czechia (29, 21.5) and Poland (64, 49.6). The dummy iron 8.5 -> 1.2 Mt (Austria,
Finland, France), with coke-oven gas in Austria and France (1.5 PJ); the UC slack's cost 20,758 -> 8,871: the wind's
non-decreasing and potential UCs need none (section 100); left the steel share floors of Italy (TUC_ISTRUC_CST,
1.8), Finland's chemicals (0.9), the UK's LPG cars (0.8) and the nuclear life extensions (0.5).

The dummy iron left (Austria 0.6 Mt, France 0.25, Finland 0.3) is the coke-oven gas: the coke ovens (SSCDCOKE00,
on Eurostat's coke) make less gas than the steel works' fixed coefficients ask (Austria 7.9 PJ against 8.6: the
sinter's 0.9 GJ/t, 3.8 PJ, and the finishing's 5.4), so the sinter runs short and the furnaces with it. For the IND
port: the steel works' coke-oven and blast-furnace gas per tonne on Eurostat's use of them (FC_IND_IS_E,
NRG_BF_E/NRG_CO_E of C0350 and C0371), as the furnaces' coke and coal (section 101).

The forty-first full solve (`JRC_BAU_v5-20261204-051836`, nic6; sections 95-101): 37,479,275; the gate's 2019 table
302 of 541 cells within 5 % (304 on the thirty-eighth: the cells at the 5 % edge of sections 95-97); industry's
absolute gap 508 -> 454 TWh, the other sectors' unchanged (services 83, households 63, transport 163, agriculture 83).
2019 dummies 6.95 PJ (8.6): the paper (section 98), the coke-oven gas's iron (above), the dwellings' cooking of
Croatia, Italy and Slovakia, Switzerland's services. UC slack: Ireland's interconnection target (5.8, from 2030),
the nuclear life extensions (3.8, 2019-2060), Italy's steel route floors (TUC_ISTRUC_CST, 1.8), Finland's chemicals
(0.9), the UK's LPG cars (0.8).


## 102. UC slack: the reactors' extension path in steps; Ireland's interconnection target

Of the forty-first solve's UC slack, two pieces were the original data's:

- AU_NUC_CAPLifeExt (Scen_ZIETASSUMPTIONS) bounds the existing reactors and their life-extension retrofits
  (EUNUCLifeExt) by each country's retirement path (UC_RHSRT UP by year). France's, Spain's, Sweden's... give the year
  before and the year of each fall; Bulgaria's, Romania's and Slovenia's one point per level (Bulgaria 1.91 GW in
  2015, 0.95 in 2048, 0 in 2052), which the interpolation made a ramp under the running units: Kozloduy 5-6's
  1.91 GW against 1.79 in 2019, Cernavoda's and Krsko's alike (slack in 2019-2035). `nuclear.extension_steps` holds
  each fall until the year before (Bulgaria 2047 and 2051, Romania 2056 and 2067, Slovenia 2041). Left: France's (2.1
  GW) and Slovakia's (0.2) in 2060 and small ones in 2040-2045: retrofits of the 2040s period live 20 years, past
  the path's end within the period, discounted to little (the discretisation; not changed).
- UC_Interconn_INV_MS_15pct (Scen_X-YesGrid_MaxINV: each country's interconnectors, weighted, at least 0.1 x its
  generating capacity from 2030, 0.15 from 2050) had Ireland's weight (0.53) after an empty column past UK's, outside
  the table for Veda (the published DD has no Irish interconnector in it either) as for xl2times: Ireland's whole
  requirement was slack (5.8 over 2030-2060), though it has the link to Great Britain and, from 2030 in the model, the
  Celtic Interconnector to France. `trade.interconnection_target` moves such columns into the table.

Tests `test_nuclear_extension_path_in_steps`, `test_interconnection_target_reaches_ireland`. In the forty-second
regeneration.

## 103. The forty-second fast case; the steel routes' share floors

The forty-second fast case (`JRC_BAU_v5_fast-20261204-064258`, section 102): the base year unchanged (296 of 541;
section 102 acts on 2019-2035's nuclear and 2030's interconnection), the UC slack's cost 8,871 -> 7,626 (the
nuclear life extension's 2019-2020 slack gone). The largest base-year UC slack left was Italy's steel share floors
(TUC_Istruc_CST-BFU and -SCR, 1.8): Scen_UC-IND's UC-IIS bounds each crude-steel route's output from below by a share
of the crude steel (0.97 x the template's base share in 2011, 0.4 x in 2025, 0.2 x in 2050), and with the routes on
JRC-IDEES (section 99) Italy's converters fell from 38 to 18 % of its steel. `ind.route_floors` (in `ind.write_v5`)
lowers each floor of the converters, the converters with scrap, the cupola and the DRI furnaces with its route's
share (`ind.route_ratios`: Italy x 0.47), never raises one (a floor's basis is not exactly the route share: Germany's
converters 0.306 against 0.30, so a raised floor could exceed the route; a route that grew keeps its old floor
within reach): 9 floors. Test `test_steel_share_floors_follow_the_routes`. In the forty-third regeneration.

The forty-third fast case (`JRC_BAU_v5_fast-20261204-075506`, section 103): Italy's steel floors need no slack (the
UC slack's cost 7,626 -> 4,422), the base year unchanged (296 of 541). The base-year UC slack left: Finland's
chemicals (S_ICHM 0.9, S_INMM 0.2) and the UK's LPG vehicles (cars 0.8, buses 0.3, vans 0.1).

The UK's LPG vehicles' slack (TUC_TRA_Car/Bus/Lcv-Lpg, UP: cars 0.8, buses 0.3, vans 0.1): `tra.fuel_shares` re-bases
these caps on JRC-IDEES's fleet, EU-27 only; the UK keeps the template's 2011 share (cars 0.09 %), measured on its
template fleet, which is about 2.4 x its re-based 2019 demand (capacity 1,533 against 647 bn pkm). Its LPG cars run
at their fixed availability (1.38 bn pkm, 0.21 % of the demand) while the rest of the fleet idles, so the share cap
cannot hold. Not patched in the cap: the UK's (and Norway's, Switzerland's, Iceland's) transport fleets need the
treatment their households had (section 82: on Eurostat), open for phase 1.

The forty-second full solve (`JRC_BAU_v5-20261204-064039`, nic5; section 102): 37,443,900; the gate's 2019 table 302 of
540 cells (unchanged), 2019 dummies 6.96 PJ. Over the horizon: Ireland's interconnection target needs no slack, the
nuclear extension path only France's and Slovakia's 2060 (2.3, the retrofits' discretisation), the UC slack's
discounted cost 40,608 -> 16,001. Left: Italy's steel floors (fixed in the forty-third), Finland's chemicals, the
UK's LPG cars, Lithuania's centralised electricity share in industry (0.4, 2023).


## 104. Fewer ssh connections to the clusters (the CÉCI administrators' request)

The CÉCI administrators wrote on 3 and 4 December 2026 that the agent made far too many ssh connections through the
`gwceci` gateway: its log of 4 December 07:58-08:35 showed a new connection about every minute with bursts of four to
eight within seconds. They came from the polling loops of this phase: `v5_full.sh` waited for xl2times with an
`squeue` every 60 s, `fast_debug.sh` read `studio status` every 60 s, and the agent's watchers (a race of two copies of
a solve, the fetch after it) polled every 60-120 s, each call a new ssh, and each ssh to nic5 or nic6 a second
connection through the gateway (ProxyJump).

Changed: `~/.ssh/config` multiplexes the connections of `gwceci`, `nic5` and `nic6` (`ControlMaster auto`,
`ControlPath ~/.ssh/cm-%r@%h:%p`, `ControlPersist 10m`, as the administrators advised; checked: one master per host,
nic5's and nic6's through the gateway's, a repeated command 0.2 s instead of 0.7-0.9); `require_mux` (`backends/lib.sh`)
stops the cluster backend and the regeneration scripts when a host is not multiplexed; the polls are every 600 s in
`v5_full.sh` and `after_full.sh` and every 300 s in `fast_debug.sh`, and the agent's watchers poll every 300 s or more,
one loop per job. The rules: `docs/data/clusters.md`; README section 5 ("Clusters and ssh").

The first NetZero v5 regeneration since 2 December (sections 71-103 in it) and its fast case
(`JRC_NetZero_v5_fast-20261204-090150`): the gate's 2019 cells 297 of 541, the base year as BAU's; 2019 dummies the
same kinds (the paper of Belgium, Switzerland, Croatia and Norway 2.3, the coke-oven gas's iron 1.7, the dwellings'
cooking 0.7, Switzerland's services); one UC of its own needs slack in 2019: UC_VARU_CAP_EEPP_NATGAS_OCGT (1.8 in
Germany, the Netherlands, Poland and Romania: the residual-load method's low-availability twins of the open-cycle
gas turbines). Its full solve raced on nic5 and nic6 (case_nz1).

The forty-third full solve (`JRC_BAU_v5-20261204-075349`, nic5; section 103): 37,440,038; the gate's 2019 table 302 of
540 cells (households 116 of 140, services 85 of 113, industry 51 of 139, transport 41 of 78, agriculture 9 of 56;
absolute gaps 63, 83, 454, 163, 83 TWh), 2019 dummies 6.96 PJ; the UC slack's discounted cost 16,001 -> 12,789
(Italy's steel floors none). Left: the nuclear extension path in 2060 (France, Slovakia: the discretisation),
Finland's chemicals (S_ICHM 0.9, 2019), the UK's LPG vehicles (its fleet, open), Lithuania's share of centralised
electricity in industry (0.4, 2023), the electric vehicles' charging stations (0.2, 2020).


## 105. Agriculture's projection through its 2019 base

The gate's weakest sector was agriculture: 9 of 56 cells within 5 %, its absolute gap 83 TWh, Germany's oil 0.23,
electricity 0.22 and bioenergy 0.03 x Eurostat. `agr.py` puts JRC-IDEES 2023's agriculture (153.1 PJ for Germany,
Eurostat's FC_OTH_AF_E 149.6) in the end-use and fuel shares of VT_EUReg_AGR, but the demand itself (COM_PROJ of
AGR_Agr_For_Fis) comes only from Scen_20_Demand_REF2016's projection, and `demand.py` kept agriculture's as
published, having no 2019 COM_PROJ to rescale it with: every country's agriculture stayed at the 2010 Reference's
level (Germany 33.0 PJ in 2020; the template's 2010 value, 32.4, was JRC-IDEES 2015's). `demand.agriculture_demands`
gives it a 2019 base, JRC-IDEES 2023's sum of the end uses for the EU-27 (as `agr.py`) and Eurostat's FC_OTH_AF_E
for the UK and Norway, and the projection is rescaled through it like the other demands (Germany 2020: 33.0 -> 153.4
PJ, France 166 -> 191, Spain 98 -> 123, the Netherlands 146 -> 174, the UK 40 -> 51, Norway 21 -> 14; Switzerland and
Iceland, in neither source, as published). Only the seven agriculture rows changed (the base-year DD and the
appliance demands as at the last write). Test `test_agriculture_projection_through_its_2019_base`. In the forty-fourth
regeneration.

The first NetZero v5 full solve with sections 71-103 (`JRC_NetZero_v5-20261204-090759`, nic6): 42,200,380; the
gate's 2019 table 296 of 540. Dummies 8.05 PJ in 2019 (BAU's kinds), and late ones: Norway's ELCBFT 2.4 in 2060
(0.6 in 2050). UC slack, discounted 57,863 (BAU 12,789): the aluminium route floors (TUC_ISTRUC_ALU-HHE 5.0 in 10
regions over 2019-2060, -ANO 2.3 from 2030), the nuclear extension path in 2050-2060 (3.8), the open-cycle gas
turbines' low-availability twins in 2019 (2.6, five regions), the mechanical pulp floor in 2050 (2.5), the share
of centralised electricity in industry (Switzerland, Lithuania 1.8), Ireland's interconnection target at 0.15 of
its capacity from 2050 (1.0), Finland's chemicals and the UK's LPG cars as BAU. The phase-1 gate needs NetZero
without them: next, the industry structure floors (TUC_ISTRUC) against the re-based routes, then the rest.


## 106. The aluminium routes on JRC-IDEES

NetZero's largest UC slack, the aluminium route floors (TUC_Istruc_ALU-HHE, -ANO), is in part the base year's, as
the steel's was (sections 99, 103): Poland's and Sweden's floors bind from 2019 in BAU too. IAL's routes (sheet "IAL
ICU INF", rows 126-129: Hall-Heroult regular, with point feeders, inert anodes, recycling) are hard-coded 2010
shares of each country's aluminium: Poland 25 % Hall-Heroult (its smelter, Konin, closed in 2009; JRC-IDEES 2019: all
secondary), Greece 5 % and Sweden 15 % primary (JRC-IDEES: all primary), France 25 % (68 %), Slovakia 60 % inert
anodes, a technology not commercial in 2019 (Switzerland 80 %, Germany 17 %).

`ind.aluminium_overrides` (in `ind.overrides`) sets each EU country's routes from JRC-IDEES's 2019 output: the
Hall-Heroult routes take the primary share (NFM.PRIM_ALU), split as the template's, recycling the secondary
(NFM.SEC_ALU); inert anodes none in the base year (`ind.group_shares`, which `route_shares` of the steel is a case
of). The stocks follow through the template (Poland's Hall-Heroult 0.125 -> 0 Mt, Greece's 0.009 -> 0.182, Sweden's
0.018 -> 0.12, Germany's inert anodes 0.199 -> 0, its Hall-Heroult 0.233 -> 0.508). `ind.aluminium_floors` lowers the
UC-IALICU floors with their routes' shares, never raises them (48 values; Poland's Hall-Heroult floor 0, every inert
anode floor 0). NetZero's floors after 2030 are its own structural change (the model leaving primary aluminium):
what is left of them goes to the relaxation of section 4.4's kind once the data are right. Test
`test_aluminium_routes_on_jrc_idees`. In the forty-fifth regeneration.

The forty-fourth fast case (`JRC_BAU_v5_fast-20261204-101738`, section 105): the gate's 2019 cells 296 -> 312 of 542
(fast); agriculture 9 -> 25 of 56 within 5 %, its absolute gap 83 -> 55 TWh, its electricity within 1-4 % of
Eurostat nearly everywhere. Left in agriculture: bioenergy low (Germany 0.13, Czechia 0.07, France 0.43, the
Netherlands 0.61, Sweden 0.55), oil high (Denmark 1.47, the Netherlands 1.40, Sweden 1.39, Portugal 1.32), Germany's
gas 3.18 x: JRC-IDEES's agriculture fuels are "NG_BIOGAS" and "DIESEL_LIQBIO", which the template's mapping puts
on AGRGAS and AGRDST, while Eurostat counts their biogas and biofuels as bioenergy (next).


## 107. Agriculture's fuels reconciled with Eurostat

After section 105, agriculture's bioenergy was low and its oil and gas high: Germany's gas 3.18 x and bioenergy 0.13 x
Eurostat, Denmark's, the Netherlands' and Sweden's oil 1.4-1.5 x. JRC-IDEES's agriculture burns "NG_BIOGAS" (gas
including biogas: Germany's 34.3 PJ are Eurostat's 10.8 of natural gas and 23.5 of biogas) and "DIESEL_LIQBIO",
which the template's fuels put on AGRGAS and AGRDST, and its totals are not the current Eurostat's everywhere
(Denmark 30.0 PJ against 24.3).

`agr.reconcile` (in `agr.from_jrc_idees`, as `com.reconciled` for the services, sections 94 and 97): per EU-27
country, NG_BIOGAS is split into natural gas and biogas by Eurostat's ratio (G3000 against R5300), the biogas taken
from the specific heat uses first, where it is burnt as AGRBIO (low enthalpy heat has no biomass input: what is left
there stays with the gas); then every carrier is scaled to Eurostat's FC_OTH_AF_E (electricity, natural gas, oil
with the liquid biofuels the model blends in, solid biomass with charcoal and renewable waste, heat, coal; solar and
geothermal as given). The demand follows (`demand.agriculture_demands`: Germany 153.1 -> 147.0 PJ, Denmark 30.0 ->
24.3, France 190.8 -> 179.4); Germany's specific heat uses burn 25.1 PJ of AGRBIO (4.2 of biomass, 20.9 of biogas)
and no gas. `eurostat=False` keeps the template's path (the builder's check against the template's 844 values).
Tests `test_agriculture_fuels_reconciled_with_eurostat` and section 105's (adapted). In the forty-sixth
regeneration.

The forty-fourth full solve (`JRC_BAU_v5-20261204-102223`, nic6; section 105): 37,501,964; the gate's 2019 table 320 of
541 cells within 5 %, the best yet (302); agriculture 25 of 56 (9), its gap 55 TWh (83); 2019 dummies 7.01 PJ; the
UC slack's discounted cost 12,892. Sections 106-107 (aluminium, agriculture's fuels) follow in the forty-fifth and
forty-sixth regenerations.


## 108. The gate's transport without pipeline transport

Of transport's gap (163 TWh, the forty-fourth solve), natural gas was 22: the model's transport burns 20 TWh of gas,
Eurostat's 42, but the road's gas matches (Germany 2.3 against 1.7 TWh, Austria and Poland 0.2 and 0.2) and the rest
of Eurostat's is pipeline transport (FC_TRA_PIPE_E: the gas compressors, Germany 26.8 PJ, Poland 14.0, Austria 9.7,
Italy 7.9, Slovakia 7.5; about 80 PJ of gas in the EU-27, 0.5 % of its gas). The model has no such use: its gas
pipeline (SPIPGAS100) burns a coefficient of its throughput (`sup.py`: pipeline energy over the country's oil and gas
production and imports), 0.49 PJ for Germany, and that throughput is only part of the gas (Germany's 277 PJ against
its ~3,200 PJ consumption; no transit). Putting the compressors' energy on it was tried and reverted: it meant 6-33 %
of the throughput (Austria 21 %, Bulgaria 33 %), which would have charged the transit's compressors to the domestic
gas. The gate's transport now leaves pipeline transport out of Eurostat's side (`validate.WITHOUT`), as the model has
none: transport 41 of 74 cells within 5 % (of 78), its gap 163 -> 145 TWh. Open for phase 2: the compressors as an
exogenous demand of the gas system (an energy use of about 80 PJ the model's gas balance lacks). Test
`test_gate_transport_without_pipelines`.

The forty-fifth fast case (`JRC_BAU_v5_fast-20261204-115312`, section 106): the aluminium floors need no slack in 2019
(Poland's and Sweden's gone); the gate's 2019 cells 310 of 538 (fast; computed without pipeline transport, section
108: transport's gap 197 -> 179 TWh), industry 48 of its cells (49), one transport cell across the 5 % edge. The
base-year UC slack left: Finland's chemicals (1.1) and the UK's LPG vehicles (1.2, its fleet).

The forty-sixth fast case (`JRC_BAU_v5_fast-20261204-121841`, section 107): the gate's 2019 cells 310 -> 325 of 535
(fast); agriculture 25 -> 40 of 56 within 5 %, its absolute gap 55 -> 22 TWh (electricity, gas and oil within 0-6 % in
most countries). Left: the bioenergy of Sweden (0.57), France (0.53) and Germany (0.78), whose liquid biofuels count
as bioenergy only by the national blend share (as Sweden's services, section 97), and the UK's and Norway's
agriculture, whose end-use and fuel split is the template's (Norway's electricity 0.13, the UK's oil 0.52): next.


## 109. The UK's and Norway's agriculture on a proxy's structure

The UK and Norway are in Eurostat's balances but not in JRC-IDEES: their agriculture kept the template's end-use and
fuel split (Norway's electricity 0.13 x Eurostat and oil 2.17 x, the UK's oil 0.52 x and electricity 1.62 x), with
section 105's Eurostat totals. `agr.from_jrc_idees` now gives them a proxy country's structure (`agr.PROXY`: the UK
France's, which has every agricultural fuel; Norway Sweden's), which `agr.reconcile` scales to their own Eurostat
carriers like the EU-27's; the proxy's solar, geothermal and ambient heat are not borrowed, and a carrier Eurostat has
none of is dropped (Sweden's 5 PJ of biomass for Norway; also Cyprus's 0.12 PJ of gas, the one EU case: the rule is
general). Norway's agriculture 13.6 PJ (= Eurostat), the UK's 51.2 (50.7); their demand base is the same sum
(`demand.agriculture_demands`). Switzerland and Iceland (in neither) keep the template's. Test
`test_agriculture_uk_norway_on_a_proxy`. In the forty-seventh regeneration.

The forty-seventh fast case (`JRC_BAU_v5_fast-20261204-134607`, section 109): the gate's 2019 cells 325 -> 329 of 534
(fast); agriculture 40 -> 44 of 56 within 5 %, its gap 22 -> 12 TWh; Norway's agriculture electricity and oil on
Eurostat (1.00, 1.00), the UK's electricity and oil (1.00) and bioenergy 1.10. Its full solve
(`JRC_BAU_v5-20261204-134114`, nic5): 37,462,228, gate 337 of 533 cells within 5 % (the forty-sixth 334), dummies
18,624, UC slack 12,758.


## 110. The households' cookers with an efficiency of 0

Croatia's, Italy's and Slovakia's household cooking took dummies in every solve since the forty-fourth (2019: 1.1 PJ
over the three dwelling types). The recalculated RSD template gives their biomass cookers an efficiency of 0 (EFF;
Italy's `R_ES-CK-FL_BIO` with a stock of 532 and an availability of 0.96): the template's 2015 data had no such use
there. xl2times creates no base-year process with EFF 0, and `heaters.calibrate_efficiency` (section 92) skipped the
system, since a factor on 0 stays 0; JRC-IDEES 2019 has 2.1 PJ of biomass cooking in Italy, 0.55 in Croatia, 0.06 in
Slovakia. Now an EFF of 0 is set outright to JRC-IDEES's useful over final energy of its system (divided by
PRC_ACTFLO for space heat), the devices with an efficiency by the factor as before: Italy's biomass cookers 0.60,
Croatia's 0.59, Slovakia's 0.58 (88 systems calibrated in cooking, 84 before). Slovakia's coal cooking (0.04 PJ,
below the 0.05 PJ threshold) keeps its EFF of 0. Test `test_zero_efficiency_devices_get_jrc_idees_efficiency`.

The rebuild (`--only rsd,outside,heaters`) changed more than these EFF cells: 300 stock and availability cells of the
cookers, 219 of the space heaters and 15 of the water heaters. They are not from this change: the committed code
alone (heaters.py and evaluate.py both as before) rebuilds the same sheets. The committed sheets were a fixed point
of `heaters` alone (rerun on them, it changes nothing), reached through earlier partial runs, which a build from the
template does not reproduce. In every country the output of each fuel's devices (stock x availability x activity
flow) is the same, 1.01 x JRC-IDEES's 2019 useful energy (1.0 for solar); only its split changes: between stock and
availability (Greece's heat pumps in flats 41.6 -> 98.6 PJ of capacity at a proportionally lower availability: they
are seeded again at the median availability, section 77), and in Poland and Lithuania between dwelling types
(Poland's heat pumps 8.3 PJ in flats and 7.1 in houses before, 3.8 and 11.5 now). The rebuilt sheets are kept, as the
reproducible build. A larger heat-pump stock may meet the heat-pump capacity caps (UC_RSD_HPCAP) in later periods:
watched in the forty-eighth solve. The capacity test of section 77 now allows the scaling's own tolerance (1e-4:
Cyprus's solar water heaters 2e-5 short of the useful heat, covered by the other fuels' 1 % headroom).

The forty-sixth full solve (`JRC_BAU_v5-20261204-122220`, nic6; sections 105-107): objective 37,462,565, gate 334 of
534 cells within 5 % (the best so far; the forty-fourth 320 of 541), discounted dummies 18,642 and UC slack 12,765.
Its 2019 dummies: recovered paper (AT, ES, FI, FR), high-quality paper demand (BE, CH, HR, NO), the cookers above, the
coke-oven gas of Austria's steel, Swiss services' space heat, clinker (IS, PT); UC slack: nuclear life extensions in
2060 (BG, FR, SK), Finland's chemicals and non-metallic minerals shares (S_ICHM, S_INMM), the UK's LPG road vehicles.

## 111. Iron and steel's other solid fuels on Eurostat

The forty-sixth full solve's largest 2019 dummy was raw iron (IMPMATZ MISRIR: Austria 0.6 Mt, Finland 0.3, France
0.25, Spain): the oxygen converters needed their stock's iron (Austria 6.19 Mt) and the blast furnaces, sized on it,
made 0.90 of it in Austria, 0.85 in Finland, 0.97 in France. Their sinter, pellets and the share UC
(TUC_ISTRUC_RIR-BLA, a production coefficient of 0) did not bind: the corridor's industry solids did (INDFINSOLID UP,
Austria 101.1 PJ, all used). Section 101 put the furnaces' coke and coal on Eurostat's TI_BF_E at their stock and
the corridor's industry solids on FC_IND_E + TI_BF_E; but the other iron and steel processes kept the template's
solids, far above Eurostat's final consumption of the iron and steel industry (FC_IND_IS_E solids):

| country | template (PJ) | FC_IND_IS_E (PJ) | of which the finishing mills |
|:---|--:|--:|:---|
| Austria | 28.3 | 6.8 | 17.2 of coke |
| France | 45.7 | 4.2 | 33.4 of coal |
| Finland | 19.7 | 1.1 | 14.1 of coke |
| Germany | 35.3 | 28.4 | 0 |
| Spain | 12.2 | 3.7 | 8.1 |
| Romania | 5.9 | 21.2 | |

The finishing mills' coke and coal (IIS rows 57 and 59, IISFINPRO00) are the template's residual of the old balance,
in which part of the furnaces' coke was the industry's final consumption: with the furnaces on TI_BF_E it was
counted twice. `ind.steel_solid_overrides` now sets, per country with a FC_IND_IS_E, the solids of the iron and steel
processes other than the furnaces (finishing, sinter, pellets, ferro-chrome, AOD converters) so that at their stock
they burn FC_IND_IS_E's solids: the finishing mills take what is left after the other processes (split as Eurostat's
coke and other solids), 0 where nothing is left; the other processes are scaled down where they alone exceed it
(Austria x 0.62: sinter 0.56 GJ of coke per tonne, ferro-chrome 8.7; France x 0.35; Finland x 0.20; Germany x 0.80).
Where Eurostat has more than the other processes, the finishing mills take it (Romania 21.2 PJ, Czechia 9.9,
Norway's 8.3: its ferro-alloys are in Eurostat's iron and steel). The coefficients are the template's constants (the
published sheet's) and the stocks the recalculated sheet's (they follow the routes): a rebuild gives the same values.
Every country's other iron and steel solids now equal FC_IND_IS_E.

Their coke-oven gas (INDCOG) is the same residual: Austria's finishing mills (0.70 GJ/t) and sinter (0.9) burnt 9.1 PJ
(9.5 with the furnaces at their stock) against FC_IND_IS_E's 3.19, more than its coke ovens made (7.9 PJ, held by
their ACT_BND): 1.2 PJ of dummy gas (GASCOG and INDCOG) in the forty-sixth. The same rule sets it on FC_IND_IS_E's
coke-oven gas (C0350) where the balance has coke-oven gas (TO_CO > 0; France's is confidential, kept): Austria's
sinter 0.69, its finishing mills 0; Germany's finishing 0.37 -> 0.25. A country whose template has no such use keeps
none. Test `test_steel_other_solids_on_eurostat`. With section 110 in the forty-eighth regeneration (restarted for
it).

The forty-eighth fast case (`JRC_BAU_v5_fast-20261204-153230`, sections 110-111): the dummy iron is gone everywhere,
Austria's coke-oven gas too, the cooking dummies of Italy and Croatia (Slovakia's 0.0); discounted dummies of the
fast solve 8,326 (IMPMATZ 786). Left in 2019: the high-quality paper (BE, HR, NO), Swiss services' space heat, France's
coke-oven gas (no Eurostat line), clinker (IS, PT), Norway's crude steel 0.1 Mt (new: its finishing mills now burn
Eurostat's 8.3 PJ of solids). The gate's 2019 cells 329 -> 328 of 534 (fast): industry's coal moved below the gate's
statistic in Austria (0.93 -> 0.84), Finland (1.02 -> 0.83), Spain (0.86 -> 0.69), Belgium (0.89 -> 0.78). The gate
compares industry in the old blast-furnace convention (the furnaces' coke beyond the gas they make, and their own
use of coke-oven gas, are iron and steel's), these targets are the new convention's final consumption; and Austria's
other industries took the solids freed under the corridor's UP (max of the previous solve and Eurostat: 101.1 PJ
against 91.9), coal +9.8 PJ for gas (Austria's industry gas 0.75 -> 0.65). Section 78 showed the corridor cannot
carry industry's calibration (a fuel's cap becomes a material's shortage): its coefficients can, the IND port (D11).

## 112. The 2019 biofuel blend two-sided

Transport's bioenergy was the gate's largest group of misses outside industry in the forty-eighth fast case: 21 cells
off by more than 5 %, 52.9 TWh. The diesel blend was right (Germany's biodiesel 76.7 PJ against Eurostat's 79.6,
Italy's 50.5 against 52.2): the petrol blend was 9 % bio in every country (Germany 66.3 PJ against 30.1, Italy 29.7
against 1.3, the UK 54.8 against 16.2, Greece 9.1 against 1.1). SUP_Blending (SubRES_22) gives the petrol blender
(BLDGSLSP95) floor shares in its year-less column, the start year's and extrapolated: bio-ETBE at least 7.6 % of the
blend's mass, ethanol 0.4 %, the same in every country; the model counts the whole ETBE as biofuel (its green
certificates and the gate's blended_bio; Eurostat's biogasoline only its bio part, about 37 %), so the floor alone is
6.4 % of the blend's energy, and ethanol, as cheap as petrol, filled the E5 wall (UC_MINBIOETHA_E5, an upper bound,
binding). The calibration's UC_CAL_BIOGSL (section 46: at least 0.97 x Eurostat's share) did not bind. The diesel
floor (biodiesel 3 % of the mass, 2.6 % of the energy) is above Malta's, Cyprus's and Latvia's 2019 blend.

- `calibration.biofuel_sheet` now also writes UC_CAL_BIOUP<blend> for 2019: the green certificates at most 1.03 x
  Eurostat's share (uncapped) times the blend; `calibration --biofuel` writes Biofuel_Calibration alone (no solved
  case needed). 2020 and 2023 keep the floor only: Eurostat's 2023 shows 0 for Greece's and Croatia's diesel
  (reporting gaps), which an upper bound would set against the EU targets.
- `datapipe/build/blending.py` (in the build's order before legacy) moves the two blenders' biofuel floors to 2020:
  the year-less value 0, the first LO~2020 column the template's value (BLDGSLSP95's ETBE 0.0762 and ethanol 0.0043,
  BLDDSL's biodiesel 0.03); a rerun leaves them.

Test `test_biofuel_blend_two_sided_in_2019`. In the forty-ninth regeneration. Open: 2020 and 2023 (the floors and
Eurostat's gaps), the ETBE's fossil part counted as biofuel (a blend recipe for the TRA port).

The forty-ninth fast case (`JRC_BAU_v5_fast-20261204-163317`, section 112): the gate's 2019 cells 328 -> 341 of 532
(fast); transport's bioenergy 2 -> 14 of 23 cells within 5 %, its gap 53.8 -> 22.6 TWh (Italy 1.50 -> 0.98, Greece
2.00 -> 0.98, Germany 1.28 -> 0.95, the UK 1.41 -> 0.92); no UC slack on the new bounds. The blend sits at the band's
cheap end, 0.97 x the share: Germany, Denmark, the Netherlands, the UK at 0.92-0.95; France and Romania under the
petrol cap (6.5 %, the blending's reach; Eurostat 7.3 and 6.9 %); Sweden, Norway and Finland need the HVO the 2019
stock lacks (0.35-0.72). The 2019 floor is now Eurostat's share itself (`BIO_MARGIN_BY_YEAR`: 1.0 in 2019, 0.97 in
2020 and 2023), with the 1.03 ceiling: in the fiftieth regeneration. Its fast case (`JRC_BAU_v5_fast-20261211-121442`):
gate 341 -> 344 of 532 (fast); transport bioenergy 14 -> 17 of 23 (Germany 0.95 -> 0.98, France and Romania 0.94 ->
0.97); no new UC slack.

## 113. A BAU full solve that solved NetZero's data (the cluster backend's shared case copy)

The forty-eighth BAU full solve (`JRC_BAU_v5-20261204-153020`, nic5) gave 42,214,654 (the forty-seventh 37,462,228),
gate 332, UC slack 45,115: the aluminium floors, the mechanical-pulp share in 2050, the nuclear life extensions in
2050-2060, the OCGT twins of 2019, Ireland's interconnection, the centralised-electricity share of Switzerland and
Lithuania; NetZero's list, and NetZero's objective of the morning (42,200,380). Its local case was BAU's (the CO2
targets of co2_040, the same UC names and run file as the forty-seventh; the DD differs from the forty-seventh only in
sections 110-111's household and iron-and-steel values). The cause is the cluster backend: `backends/nic6.sh` copied
a run folder to `$NIC6_ROOT/studio/cases/<folder name>/` (rsync --delete), and the regenerated cases' folders are both
named `case` (tmp/v5/JRC_BAU/case, tmp/v5/JRC_NetZero/case): the BAU solve, submitted at 15:30 and pending, read the
NetZero folder uploaded at 15:35 when it started. The NetZero solve (submitted 15:35, started 16:03) and the
forty-ninth BAU (uploaded 16:31, after NetZero's start) read their own. Earlier pairs on one cluster (2 December,
21:53/21:54 and 23:50/23:52) gave BAU-like and NetZero-like objectives (37.95/42.99 M, 37.69/42.72 M): one job had
started before the other's upload.

Each run now gets its own copy, `$NIC6_ROOT/studio/cases/<run_id>/<folder name>/` (the results' folder keeps the case
name: TIMES-OS writes `runs/<run_id>/<case>/`); `backends/TEMPLATE.sh` the same. Test
`test_cluster_runs_get_their_own_case_copy` (fake ssh and rsync: two runs of folders named `case` go to two places;
it fails on the old script). The forty-eighth's diagnosis and gate are renamed `tmp/JRC_BAU_v5_s48_INVALID_netzero_*`;
the forty-ninth full solve (sections 110-112) replaces it. The copies stay on the cluster's scratch (about 120 MB a
run): to clear with the runs' folders.

The NetZero full solve of the same regeneration (`JRC_NetZero_v5-20261204-153504`, sections 104-111) gave
42,214,654.298873, the forty-eighth's objective to the last digit: both solved NetZero's data. Against the morning's
NetZero (42,200,380, sections up to 103): discounted dummies 25,000 (IMPNRGZ 8,861, IMPMATZ 4,088, IMPDEMZ 12,051),
UC slack 45,115 (57,863). Its slack: the nuclear life extensions in 2050-2060 (six countries), the mechanical-pulp
share in 2050 (ten), the primary-aluminium floors (TUC_ISTRUC_ALU-HHE, eight countries, 2019-2060) and the inert
anodes' (CH, UK, 2035-2060), the OCGT twins of 2019 (DE, NL, PL, RO), the centralised electricity share of Switzerland
and Lithuania (2019, 2023), Ireland's interconnection target (2050-2060); its dummies: Norway's ELCBFT in 2060,
calcined alumina (seven countries), France's raw iron in 2019 (0.8 Mt), and the BAU's (high-quality paper, Swiss
services). Gate 332 of 533 (2019).

The forty-ninth full solve (`JRC_BAU_v5-20261204-163134`, nic5; sections 110-112, its own case): 37,429,929 (the
forty-seventh 37,462,228), gate 344 of 532 cells within 5 % (the best: 337), discounted dummies energy 3,874 (7,848),
materials 1,033 (4,212), demand 6,421, UC slack 12,726. Left in 2019: the high-quality paper (BE, HR, NO), Swiss
services' space heat, France's coke-oven gas, clinker (IS, PT), calcined alumina (NL, SE, UK), Norway's crude steel;
UC slack: the nuclear life extensions in 2060 (BG, FR, SK), Finland's chemicals and minerals shares, the UK's LPG
vehicles, Lithuania's centralised electricity (2023). Results kept in data/JRC_BAU_v5_s49.

## 114. NetZero on the BAU's base year (FIXBOH)

NetZero's 2019 is not BAU's: with foresight, NetZero moves within the calibration corridor where 2019 is free (the
corridor's bands, the share UCs' ranges) to prepare its later periods. Against the forty-ninth BAU (2019, TWh):
Finland's industry bioenergy 42.2 against 34.3 and gas 4.1 against 11.3, Italy's industry oil 25.7 against 19.8,
France's industry coal 43.8 against 49.5; and its 2019 took UC slack the BAU does not (primary aluminium in eight
countries, the OCGT twins of Germany, the Netherlands, Poland and Romania, Switzerland's centralised electricity).
NetZero's demand elasticities (COM_ELAST, COM_STEP, COM_VOC in its DD) are inactive: its run file has no TIMESED. A
policy case must leave the calibrated base year as the reference case solved it; TIMES does it with FIXBOH (the
periods up to a year fixed to an earlier run's solution, LPOINT), which TIMES-OS implements (the earlier run's
`<run>_p.parquet`, every variable's level and marginal: 15.2 million rows for the forty-ninth BAU; `TIMES_POINTS` or
`--points` for its folder).

- `run_folder.py --fixboh <year>`: `$SET FIXBOH <year>` and `$SET LPOINT case` after RUN_NAME (the BAU's run is also
  named `case`: its point is `case_p.parquet` in its result folder);
- `studio run <scenario> --on <backend> --env NAME=value`: the run's own environment over the scenario's (for
  TIMES_POINTS=<NIC6_ROOT>/studio/runs/<BAU run>/case on the same cluster);
- `v5_full.sh`: FIXBOH=<year> builds the run folder with it, SKIP_SOLVE=1 stops before the solve.

The BAU and NetZero must come from the same model (one commit): NetZero is regenerated with FIXBOH=2019 and
SKIP_SOLVE=1 beside the BAU, and solved on the BAU's result folder once the BAU's full solve is done. Test
`test_netzero_on_the_bau_base_year`. First with the fiftieth regeneration (sections 110-113).

## 115. nic5's home over its file quota (the xl2times cache)

The fiftieth regeneration's xl2times jobs (BAU 11500300, NetZero) failed on nic5 after 40 s: "Disk quota exceeded"
writing a pickle in `~/.cache/xl2times`. The home has a quota of 200k files (210k hard, no grace) and held 202k:
`miniforge3` 271k entries (files and folders), `gams38.2` 15k, `my_env` 10k, the xl2times cache 6.8k (one pickle per
workbook version, since the first regenerations; the fork kept it in the home, `Path.home()/.cache/xl2times`), the
rest small. The ssh logins' `xauth` "error in locking authority file" came from the same quota.

- The fork (bb4d1c9): `XL2TIMES_CACHE` names the cache folder (the home's by default); test
  `test_cache_dir_from_environment`.
- `v5_full.sh`'s job: `XL2TIMES_CACHE=$REMOTE/cache/xl2times` (scratch).
- The 6,819 pickles moved to `/scratch/ulg/thermlab/squoilin/TIMES/cache/xl2times` (not deleted: the next runs reuse
  them): the home at 195k files.

`miniforge3` (271k entries) is most of the home's quota. With the user's approval (11 Dec), `conda clean --all`
was tried: its dry run finds nothing to remove (no unused package, tarball, index cache, temp or log file): the 588
packages of `pkgs` (3.5 GB, 132k entries) all serve the base installation and the `pypsa-eur` environment (126k
entries). Freeing more would mean removing that environment or the package store itself (`--force-pkgs-dirs`): the
user's decision. Our runs no longer write to the home. The fiftieth regeneration restarted.

The fiftieth full solve (`JRC_BAU_v5-20261211-121311`, nic5; sections 110-115): 37,430,516, gate 349 of 532 cells
within 5 % (the best; the forty-ninth 344), discounted dummies energy 3,874, materials 1,033, demand 6,418, UC slack
12,673. Results in data/JRC_BAU_v5_s50. NetZero on its base year (FIXBOH 2019): `JRC_NetZero_v5-20261211-130901`.

NetZero on the BAU's base year (section 114; TIMES_POINTS = the fiftieth BAU's result folder on nic5): solved,
42,196,046; its 2019 is the BAU's (gate 349 of 532, the same cells; its 2019 slack the BAU's own: Finland's shares,
the UK's LPG vehicles). Its own 2019 slack is gone (the OCGT twins, Switzerland's centralised electricity; the
primary-aluminium floors now from 2025): UC slack 45,115 -> 39,216; dummies energy 9,023, materials 1,425, demand
6,981. NetZero's own left: the nuclear life extensions 2050-2060 (six countries), the mechanical-pulp share in 2050
(ten), the primary aluminium (eight, 2025-2060) and the inert anodes (CH, UK, 2035-2060), Ireland's interconnection
(2050-2060), Norway's ELCBFT in 2060, calcined alumina (EL, NL, SE, UK).

## 116. The nuclear life extensions may retire early

AU_NUC_CAPLifeExt bounds the existing reactors and their life-extension retrofits (EUNUCLIFEEXT, 20 years) by the
fleet's licence path (section 102): Bulgaria 1.91 GW to 2047, 0.95 to 2051, 0 from 2052; France 63 GW falling to 6
GW by 2055. The model bought retrofits until the 2040s (France 8.6 GW in 2040; Czechia, Slovakia, Romania, Bulgaria
2040-2060), and without early retirement their capacity outlived the path: UC slack in 2060 in BAU (BG, FR, SK,
2.3) and in 2050-2060 in NetZero (six countries, 3.8). TIMES lets a process retire early when it is in PRC_RCAP, which
any RCAP_BND puts it in (TIMES-OS `prepret`: OPTION PRC_RCAP < RCAP_BND), as Scen_zscaling's Retirement_control does
for the existing power plants (2,762 RCAP_BND in the DD). `nuclear.retirable` adds to Scen_ZIETASSUMPTIONS' INS an
insert table: RCAP_BND LO 0 in 2019 for EUNUCLIFEEXT and LOWAF_EUNUCLIFEEXT (it bounds nothing). Test
`test_nuclear_life_extensions_may_retire`. In the fifty-first regeneration (BAU and NetZero).

The fifty-first full solve (`JRC_BAU_v5-20261211-152005`): 37,419,349 (37,430,516), the nuclear slack gone: UC slack
12,673 -> 6,979, all of it in 2019-2023 (Finland's chemicals and minerals shares, the UK's LPG vehicles, Lithuania's
centralised electricity in 2023, the EV charging links in 2020); gate 349 of 532.

## 117. NetZero's industry structure floors from 2030

Scen_UC-IND's structure constraints (TUC_Istruc_*) keep each route's share of an industry's output at least a
fraction of its base share (0.9 x in 2025, 0.85 x in 2050). BAU follows the template's mix and never meets them;
NetZero restructures, and three took UC slack in the fiftieth NetZero (on the BAU's base year): the primary aluminium
(TUC_Istruc_ALU-HHE, 2.5: eight countries, 2025-2060), the inert anodes (ALU-ANO, 1.1: CH and UK, 2035-2060) and the
mechanical pulp (PUP-MEC, 2.7: ten countries, 2050). The published NetZero never kept them: its UC slack was free
(section 14 priced it at 2222). Decision: from 2030 these three floors bound nothing in NetZero (their output
coefficient UC_COMPRD 0 in 2030 and 2050, every region), through a sheet (`NZ_Structure`) of Scen_Z_DAC_Limit, a
scenario only NetZero reads and after Scen_UC-IND (`datapipe/build/netzero.py`, in the build's order); the template's
floors hold until 2025 (interpolated to 0 in 2026-2029), and BAU keeps all of them. A policy case that wants the
template's industrial structure kept can drop the sheet. Test `test_netzero_structure_floors_from_2030`. In the
fifty-first NetZero (regenerated alone: the fifty-first BAU's 2019 is unchanged by it).

The fifty-first NetZero (`JRC_NetZero_v5-20261211-162719`, sections 116-117, on the fifty-first BAU's base year):
42,126,948 (42,196,046); UC slack 39,216 -> 9,900: the nuclear, aluminium and pulp slack gone. Its own left: Ireland's
interconnection target in 2050-2060 (UC_INTERCONN_INV_MS_15PCT, 0.9) and dummies: Norway's ELCBFT in 2050-2060 (2.3),
calcined alumina (EL, NL, SE, UK), Czechia's domestic aviation (2030-2060), Malta's navigation (2035-2060); the rest is
the BAU's 2019-2023 (gate 349 of 532, the BAU's).

## 118. No new steel-gas power plants where no steel gas is made

The fifty-first NetZero's largest dummy: Norway's ELCBFT (blast-furnace gas from top-gas recycling, for power), 2.3
PJ in 2050-2060. Norway has no blast furnace; the model built 0.11 GW of EUSTIISGASCS101 (a steel-gas power plant
with CO2 capture, counted in the dispatchable capacity: UC_VARI_MINDISP, UC_VARI_CAP_SYSTEMADEQUACY) and fed it with
the dummy. The steel-gas plants (EUSTIIS*) may be built in every region. `datapipe/build/steelgas.py` (in the build's
order) adds a sheet to Scen_ZIETASSUMPTIONS (BAU and NetZero, after the SubRES): NCAP_BND UP 0 in 2019, extrapolated
(option 5), for EUSTIIS* in the regions whose blast furnaces have no stock in the recalculated IIS (16: BG, CH, CY,
DK, EE, EL, HR, IE, IS, LT, LU, LV, MT, NO, PT, SI); existing plants keep their stock. Test
`test_no_steel_gas_plants_without_furnaces`. In the fifty-second regeneration (BAU and NetZero).

The fifty-second BAU (`JRC_BAU_v5-20261211-183651`): 37,419,349, the fifty-first's exactly (no steel-gas plant was
built in BAU), gate 351 of 532 (an equally optimal 2019). Its NetZero (`JRC_NetZero_v5-20261211-193229`): 42,127,398,
Norway's dummy gas gone (energy dummies 9,516 -> 3,872, the BAU's 3,874); UC slack 9,884. NetZero's own left: Ireland's
interconnection target in 2050-2060 (0.9), calcined alumina from 2025 (EL, NL, SE, UK), Czechia's domestic aviation
(2030-2060).

## 119. Structural shares after the calibration years (batch, part 1)

The fifty-second BAU's UC slack in 2019-2023, apart from the UK's vehicle fleet (open: its transport on Eurostat):
Finland's caps on the fossil share (LPG, light fuel oil, gas) of industry's machine drive (Scen_UC-IND's FI sheet,
2001 values: chemicals 8 %, non-ferrous 8 %, non-metallic minerals 38 %, others 9 %; the 2019 balance gives chemicals
17 %: S_ICHM 0.9 and S_INMM 0.2 units of slack), Lithuania's minimum share of centralised electricity in industry's
electricity (2023: 0.4-0.5) and the plug-in hybrids' charging links (2020: 0.1-0.2 in seven or eight regions). Like
the policy targets of section 24, they now apply after the calibration years (model/v5/uc_rebase.csv, skip_until):
Finland's four caps from 2025 (Finland only), Lithuania's share from 2025 (Lithuania only), the charging links from
2023. (The other industries' cap names the non-ferrous processes, INFMCH*: a template slip, kept.) Test
`test_calibration_years_free_of_structural_shares`. With the batch's other fixes in the next regeneration.

## 120. The kilns cover the clinker (batch, part 2)

Portugal's 2019 dummy clinker (IMPMATZ MCMCLK, 0.12 Mt): its kilns (ICMDRYPRD00) were sized 1:1 on the cement output
(4.15 Mt), and after section 54's slag cap (no blast furnace, so no slag) its cement takes 1.028 t of clinker per
tonne: the slag share moved to clinker. `cement.kilns` sets each country's dry-kiln stock to at least 1.01 x the
existing cement's clinker (less the wet kilns'): Portugal 4.15 -> 4.31 Mt; 13 more countries whose share is 1.0 (no
blast furnace) get the 1 % headroom. A clinker share above 1 is not physical (the slag's place goes to limestone, fly
ash or pozzolana in practice): moving it to clinker kept the template's cement energy; the share itself is for the IND
port. Iceland (no kiln: its cement works closed in 2012) keeps its dummy: its cement demand (0.14 Mt, the template's)
should be 0, which the base-year demand table and demand.py's projection must both take (the IND port). Test
`test_kilns_cover_the_clinker`. With the batch.

## 121. Industry's solid fuels without a floor in the base year (batch, part 3)

Norway's 2019 dummy crude steel (0.11 Mt) was forced coal: the corridor's LO on industry's solids (INDFINSOLID: min
of the previous solve and FC_IND_E + TI_BF_E, 24.2 PJ) took Eurostat's ferro-alloy reductants, which the model has
no solid-fuel user for; to burn the coal, its finishing mills made 0.63 Mt of steel for a demand of 0.51 (on dummy
crude steel) and a cyclone smelter burned 3.1 PJ. Experiment `JRC_BAU_v5_fast_indlo` (the 2019 LO dropped in every
region) on the fifty-second fast case: the dummy crude steel gone (materials' dummies 789 -> 590), the gate's cells
344 -> 344, industry's 47 -> 47 of 139 (its gap 470 -> 471 TWh): the floor bound nothing else. Industry's calibration
is in its coefficients (section 78). `calibration.NO_LO` (INDFINSOLID): its base-year LO is 0 in every region, in
`rewrite_on_base_year` for the next re-base and, through `calibration --drop-lo`, in the corridor as written (35
rows); the later columns keep the template's path. Test `test_industry_solids_without_a_floor`. With the batch.

The fifty-third fast case (`JRC_BAU_v5_fast-20261212-002104`, sections 119-121): the gate's cells 344 -> 346 of 531
(fast), UC slack 4,422 -> 2,414 (Finland's shares, Lithuania's centralised electricity gone; left: the UK's LPG and
CNG vehicles, Belgium's chemical pulp, two car size shares), Norway's dummy crude steel gone. Portugal's dummy clinker
stays (0.12 Mt): its kilns now have the room (4.31 Mt, section 120) but their process heat (ICMPRC) burns coal, and
the corridor's industry solids UP for Portugal is 1.38 PJ (max of the solve and Eurostat, which counts the kilns'
petroleum coke as oil): the cement heat's fuel mix is for the IND port.

The fifty-third full solve (`JRC_BAU_v5-20261212-001935`): 37,411,135 (37,419,349), UC slack 6,979 -> 2,521 (only the
UK's vehicle fleet and small car size and pulp shares left), materials' dummies 1,017 -> 809, demand 6,418 -> 6,332;
gate 348 of 532 (the fifty-first 349; the fifty-second's 351 was an equally optimal 2019: a cell or two is within the
degeneracy).

## 122. Ireland out of the interconnection target (batch 2, part 1)

The fifty-third NetZero's own UC slack: Ireland's interconnection target in 2050-2060 (UC_Interconn_INV_MS_15pct,
0.9): 0.533 x its two links' capacity at least 0.15 x its generating capacity from 2050, and NetZero's Irish wind
took the requirement past what the links may reach (FR-IE 1.66 GW and IE-UK 2.82 GW from 2045, the grid scenario's
investment caps). The sheet's own note says the target is "without CY, MT, IE, IS, CH, NO" (islands and non-EU), but
Ireland was in its ~UC_SETS region list; section 102 then moved its link column into the table (it had sat outside,
and its whole requirement was slack), which made a template slip a live requirement. `trade.OUTSIDE_TARGET`:
Ireland is taken out of the list, as the note says (BAU and NetZero; its column stays, unused). Raising the links'
potentials is phase 2's grid item (G3, G4). Test: `test_interconnection_target_reaches_ireland` (section 102's) extended.

## 123. The vehicle fuel caps outside JRC-IDEES from 2023 (batch 2, part 2)

The UK's UC slack in 2019 (TUC_TRA_CAR-LPG 0.8, BUS-LPG 0.3, LCV-LPG 0.1, CAR-CNG): the caps on the LPG and CNG
shares of cars, buses and vans (Scen_UC_TRA, 2011 values x 1.02) are re-based on the 2019 fleet by tra.py
(`rewrite_fuel_uc`) only where JRC-IDEES gives the fleet: for the UK, Norway, Switzerland and Iceland `tra.build`
has no stock, their shares are 0 and their caps stay the template's 2011 values. The UK's template fleet gives
exactly its 2019 car demand (647) at full availability, so every car runs at its limit, LPG at 0.21 % of the output
against the cap's 0.09 % (and some CNG against a cap of 0): its car demand's marginal value was the slack's price.
As the gasoline floor already is there (TUC_TRA_CAR-GSL), the LPG and CNG caps apply from 2023 in CH, IS, NO and UK
(uc_rebase.csv: TUC_TRA_*-LPG, TUC_TRA_*-CNG, skip_until:2020). Their fleets on Eurostat (the open item) would let
the caps be re-based as the EU-27's. Test `test_vehicle_fuel_caps_outside_jrc_idees_from_2023`. With batch 2.

Batch 2 (sections 122-123), the fifty-fourth full solve (`JRC_BAU_v5-20261212-045244`): 37,408,333, UC slack 2,521 ->
333 (the UK's LPG/CNG caps gone; left: Belgium's chemical pulp, small car size shares, Bulgaria's copper routes),
dummies energy 3,874, materials 809, demand 6,329 (the 2019 high-quality paper, Swiss services' heat, France's
coke-oven gas, clinker in Iceland and Portugal: the IND port and Switzerland's statistics); gate 348 of 532. Its NetZero
(`JRC_NetZero_v5-20261212-054823`, on its base year): 42,082,467, UC slack 5,215 -> 577 (Ireland's target gone; left:
Malta's and Romania's small cars in 2019, and four below 0.05), its dummies the BAU's 2019 ones and Latvia's
industrial heat in 2023.

Where the penalties stand after batches 1-2 (sections 119-123): BAU UC slack 6,979 -> 333, NetZero 39,216 -> 577;
the dummies left (about 11,000 discounted in each) are the 2019 industry items of the IND port (the high-quality
paper's pulp, Iceland's cement, Portugal's cement heat, France's coke-oven gas) and Switzerland's services heat.

## 124. The 2020 and 2023 demands on their statistics

The gate covers 2019-2023, and the fifty-fourth BAU had 162 of its 2020 cells within 5 % and 123 of 2023's (2019:
348): its demands after 2019 were the 2016 Reference's path rescaled through 2019 (`demand.rescale`), with no COVID
year and no energy crisis, and 2023 was interpolated between the 2020 and 2025 rows. The sector totals (country x
sector, model over Eurostat, median): 2020 transport 1.115, households 0.952, services 0.968, industry 0.972; 2023
industry 1.050, transport 0.945, households 0.953.

`demand.milestones`: each demand of the Projection sheet gets in 2020 and 2023 its 2019 value times the change of its
balance line in Eurostat (nrg_bal_c, year over 2019; `MILESTONE_BAL`): road vehicles on FC_TRA_ROAD_E, rail on
FC_TRA_RAIL_E, domestic aviation on FC_TRA_DAVI_E, international on INTAVI, navigation on FC_TRA_DNAVI_E + INTMARB;
iron and steel on FC_IND_IS_E, the non-metallic minerals (cement, lime, glass, other) on FC_IND_NMM_E, chemicals and
ammonia on FC_IND_CPC_E, the non-ferrous on FC_IND_NFM_E, paper on FC_IND_PPP_E, other industries on FC_IND_E,
non-energy use on FC_NE; the households' and services' electric end uses on their electricity (E7000);
agriculture on FC_OTH_AF_E. A change outside 0.3-1.6 is taken for a break (aviation fell to 0.4-0.45 in 2020); 2023
gets a row of its own; where Eurostat has no value (the UK after 2019) the projection stays, 2023 between 2020 and
2025; 2025 on keep the projection. The 2019 base is the latest regenerated case's (its COM_PROJ of 2019), the
base-year build of 30 Nov (BASE_DD) being out of date for INF and some services' electric uses. Germany's cars 0.92
in 2020 and 0.88 in 2023, its intra-EU aviation 0.43 in 2020.

Experiments on a 2019-2023 fast case (`JRC_BAU_v5_fast23`: the fifty-fourth cut to 2019, 2020 and 2023), cells within
5 %:

| case | 2019 | 2020 | 2023 |
|:---|--:|--:|--:|
| reference (`JRC_BAU_v5_fast23`) | 348 | 177 | 117 |
| the demands on Eurostat (`_fast23_ms`) | 347 | 189 | 143 |
| and the households' weather (`_fast23_msw`, section 125) | 347 | 184 | 137 |

The demands' gain is in transport (2020: 15 -> 21), services, industry (2023: 20 -> 29) and agriculture (2023: 10 ->
17); no new UC slack. Test `test_milestone_demands_on_eurostat`. Adopted; in the fifty-fifth regeneration. The 2025 row
keeps the projection, from which 2023 now rebounds (Germany's cars +16 % in two years): the driver-based projection
(C1-C3, D3) is the fix.

## 125. The households' weather in 2020 and 2023: built, not used yet

TechHeat-RES's adjustment processes (Adj_*-SpHeat, ACT_EFF: the heaters' output into the dwellings' need) carry
2019's weather into every later year. `datapipe/build/weather.py` writes their efficiency in 2020 and 2023 as 2019's
x HDD 2019 / HDD of the year (Eurostat nrg_chdd_a), 2019's again in 2025 (Germany 1.077 -> 1.100 and 1.132; France
1.041 -> 1.147 and 1.143). On the fast case it lowered the households' cells (2020: 59 -> 57, 2023: 52 -> 47): the
model's households were already below Eurostat in 2020 and 2023 with 2019's weather (median 0.97 and 0.95), the
direction being right (Sweden's mild 2020: 1.16 -> 1.07). Something else lowers the model's households from 2019 to
2020 (Eurostat's stayed level: COVID kept people at home in a mild year): the model's own 2020-2023 investments in
heaters and retrofits, which are history now and not fixed to it. The module stays, out of the build's order, until
those are; test `test_household_heat_on_the_years_weather` (on its sheet as computed).

## 126. The calibration years (decision D12): 2019, 2023, and 2025 on 2024

Decided with the user (12 Dec 2026), after sections 124-125 and a discussion of what each calibration year is worth:

- **2019** stays the detailed base year (JRC-IDEES and Eurostat; decision D1).
- **2023** is the detailed check: JRC-IDEES (our copy, the 2023 edition, runs to 2023: end uses, industry's processes
  and production, vehicle fleets) and Eurostat (29 countries).
- **2025** is held to Eurostat's 2024 totals (sector x fuel x country; as complete as 2023's, 29 countries, 154,367
  values, but without JRC-IDEES detail and one revision younger) until Eurostat's 2025 balance is published (expected
  around February 2027); then to 2025's own.
- **2020 is dropped as a milestone** (decision D10 revised): on its actuals (COVID: road transport -15 %, aviation
  -55 %) it distorts what the model optimises in that period (investments put off, growth limits on a low base);
  set on a trend between 2019 and 2023 it would be a year that never was. Kept, it would only serve the accounting of
  2020-2021, at 8-10 % more LP. The periods' boundaries stay halfway between milestones (xl2times, as Veda and
  TIMES's ALTOBJ): 2019 covers 2019-2021, 2023 2022-2024, 2025 2025-2027, then 2028-2032 and so on; 2020-2021 count
  at 2019's levels (the EU's greenhouse gases of 2020-2021 were about 0.92 x 2019's, 2023's 0.86 x: either
  approximation is off by about 7 %). The investments of 2020-2024 all fall in the 2023 period (the base period
  builds nothing new, section 17), which is where history's are compared and fixed.

Milestones: 2019, 2023, 2025, 2030, 2035, 2040, 2045, 2050, 2060 (9 periods, BAU and NetZero; NetZero on the BAU's
2019 by FIXBOH, section 114). Phase 1's gate: 2019 and 2023 within a few % by sector, fuel and country; 2025 against
2024's totals.

Computation and correctness, balanced:

- one period less (about 10 % of the LP);
- the fast loop on two cases: `JRC_BAU_v5_fast` (2019 and 2023: the base and the detailed check, the everyday case)
  and `JRC_BAU_v5_fast25` (2019, 2023, 2025: the 2025 target), each 15-25 minutes on nic6, with experiments as
  overrides on them (no xl2times); the full solves (9 periods, about an hour, then NetZero on them) once per batch of
  fixes;
- the gate's table for 2019, 2023 and 2025 (the model's 2025 against Eurostat's 2024: `validate --stat-year`).

The year-keyed pieces follow: settings (milestones), the demands (section 124: 2023 on 2023's change since 2019,
2025 on 2024's), the calibration corridor's heat and gas sheets and the biofuel band (2019, 2023, 2025 on 2024), the
electricity trade bounds (trade.py, extratrade.py), the weather step (section 125, still out of the build). Next,
for correctness where it matters most for 2023 and 2025: the investments of 2020-2024 fixed to history (the power
fleet's capacity, then heaters and vehicles), which also removes the households' drift of section 125.

Implemented (12 Dec, before the fifty-fifth regeneration; tests):

- `datapipe/build/settings.py`: MILESTONES 2019, 2023, 2025, 2030 ... 2060 (list msy9_2019), and CALIBRATION
  `{2019: 2019, 2023: 2023, 2025: 2024}`, the one place that says which statistics' year each calibration milestone is
  held to (2025: 2025 there, and a rebuild, once Eurostat publishes 2025); every year-keyed builder reads it;
- the demands (`demand.py`): 2023 (new row) and 2025 (the projection's row) on each demand's balance line's change
  since 2019, 2025 on 2024's: 2,517 values; the projection's 2020 row stays (a data point between two milestones that
  have their own values: unused);
- the corridor (`calibration.py --annual`, no solved case needed): Heat_ and Gas_Calibration's caps on 2019, 2023 and
  2025 (on 2024; 140 and 175 rows), the corridor's floors reconciled with them (10 more lowered; those lowered for
  2020 stay lower: a floor only loosens);
- the biofuel blend two-sided (0.97-1.03 x Eurostat's share) in 2023 and 2025 as in 2019: the 2023 transport
  bioenergy was 1.2-1.8 x Eurostat's (Germany 61 TWh against 35) under the template's blending floors and the EU
  targets, which history already contains: the blenders' floors now from 2030 (`blending.py`: LO 0 in the start year and
  2025, the value in 2030) and the EU biofuel targets too (`uc_rebase.csv`: TUC_EU-BIOFUELTARGET* skip_until:2025,
  the 2020 target and the 2030Bis sheet's _1 to _4). Where Eurostat's share is a reporting gap (Greece's and
  Croatia's diesel 0 in 2023-2024) or missing (the UK after 2019) there is no cap and the floor is the last share
  reported (`fill_gaps`); Switzerland has none;
- the electricity trade bounds (`trade.py`, `extratrade.py`) on 2019, 2023 and 2025 (2024's flows);
- the weather step (`weather.py`, still out of the build): 2023 on 2023's degree days, 2025 on 2024's, 2019's from 2030;
- the gate (`datapipe.validate`): a milestone held to another year's statistics is compared with them (column
  stat_year; `--own-years` to compare with its own year only). The fifty-fourth BAU's 2025 against Eurostat 2024 (the
  baseline): 57 of 549 cells within 5 %;
- the fast cases: `JRC_BAU_v5_fast` and `JRC_NetZero_v5_fast` cut to 2019 and 2023, `JRC_BAU_v5_fast25` to 2019, 2023
  and 2025; `fast_debug.sh` and the watchers write the gate's tables of 2019, 2023 and 2025. The 2020 experiments
  (`JRC_BAU_v5_fast23*`, section 124) are removed (in the history).

The UC rules with `skip_until:2020` keep their meaning (from 2023, the milestone after 2019).

## 127. The power fleet of 2020-2024 against Eurostat's capacities (analysis; the next batch)

With 2023 and 2025 on their statistics (section 126), the power sector's capacity is what the model chose to build from
2020. `datapipe/capacity.py` (test) compares the model's capacity by type (VAR_Cap of the power and CHP generators, GW;
type from the main input or the name) with Eurostat's net maximum electrical capacity of all operators (nrg_inf_epc,
2025 on 2024's). The fifty-fourth BAU (still with 2020; 28 countries):

| GW, model / Eurostat | 2019 | 2023 | 2025 (on 2024) |
|---|--:|--:|--:|
| Solar PV | 110 / 116 | 148 / 247 | 159 / 307 |
| Wind onshore (2019: with offshore where Eurostat has no split) | 167 / 109 | 160 / 202 | 161 / 212 |
| Wind offshore | 4.5 / 2.5 | 12 / 19 | 12 / 21 |
| Gas | 253 / 155 | 196 / 168 | 219 / 164 |
| Coal | 184 / 112 | 127 / 93 | 115 / 77 |
| Oil | 68 / 26 | 33 / 26 | 32 / 23 |
| Nuclear | 101 / 110 | 96 / 101 | 98 / 97 |
| Hydro (without pure pumped storage) | 135 / 163 | 150 / 167 | 156 / 165 |
| Bio and waste | 39 / 26 | 33 / 30 | 37 / 30 |

(country, type) cells above 0.5 GW within 10 %: 48 of 151 in 2019, 29 of 159 in 2023, 27 of 163 in 2025.

- The model builds almost no solar or wind before 2030: Germany's PV stays at 44 GW (Eurostat 76 in 2023, 91 in
  2024), the Netherlands' at 7 (22), Poland's at 1.2 (15); Sweden's onshore wind at 8.5 (16). New wind and PV are
  not the cheapest choice for 2020-2024 at the template's costs, and nothing holds the fleet to history.
- Its thermal fleet retires with the stock's lifetimes and is replaced by new gas: Germany's gas CHP falls from 22 GW
  (2019) to 2 in 2023 while 19 GW of new combined cycles and 4 of open cycles are built (Eurostat: 33 -> 38 GW of gas
  in all). The 2019 thermal fleet itself (JRC-IDEES PowerGen) is above Eurostat's: coal 184 against 112, oil 68 against
  26 (Italy 17 against 3, France 14 against 4).
- Eurostat's per-fuel thermal capacities have reporting gaps (Czechia's and Italy's coal 0, Belgium's gas 0 in 2019,
  some countries' 2019 wind split): the thermal comparison is read country by country, with the combustible fuels'
  total (CF) as the check; solar and wind are complete.

Next batch (with the fifty-fifth's results; D12's correctness where it matters most for 2023 and 2025):

1. solar PV and wind held to Eurostat in 2023 and 2025 (on 2024), each country: built (`datapipe/build/generation.py`,
   in the build's order after the trade, test), on their generation rather than their capacity: Eurostat's
   capacities are year-end (Germany's 91 GW of PV in 2024 made 75 TWh, 9.5 % of the hours, the model's PV 11.8 %),
   and the energy balance is what the calibration holds; UC_CAL_GENPV/WIN 0.95-1.05 x Eurostat's gross production
   (nrg_bal_peh GEP, RA420 and RA300), nothing after 2025; the 2019 stock produces less than every cap (checked), so
   only the floors can take slack (where a potential, AU_ELC_WONCAP_*, is short). Not in the fifty-fifth regeneration
   (assembled before), in the next;
2. the existing thermal fleet kept through the calibration years: built (`datapipe/build/retirement.py`, test). The
   stock does not age out (its technical life is 200 years); the model retired it early to save its fixed costs
   (VAR_SCAP: 9.6 of Germany's 11.8 GW of gas CHP combined cycles in 2023, all by 2030) and built new combined cycles,
   because Scen_Power_from_JRC-IDEES-2015's Retirements fixed early retirement at 0 only over 2000-2020 (option 1),
   which with the published milestones covered every calibration year. Now 2000-2025 for the non-coal plants; coal and
   lignite (ELCCOH, ELCCOL) keep 2000-2020 (they did retire: Germany's 53 GW in 2019, 36 in 2024; the coal cap
   applies from 2023). No CAP_BND below the stock in 2023-2025 (checked: the coal plants' 2030 phase-out bounds, and
   the district-heat stock outside the rule). Scen_zscaling's Retirement_control has the same rule but neither case
   reads it. In the next regeneration with item 1;
3. road transport's electricity held to Eurostat in 2023 and 2025 (on 2024): built (`datapipe/build/roadelc.py`,
   test). The fifty-fourth's 2023 gate has transport electricity at 141 TWh against Eurostat's 70: rail is right
   (71), the road vehicles took 74 TWh against 19 (new battery cars 45, electric vans 28; Germany 13.3 against 4.5,
   Italy 8.3 against 0.8, the UK 10.7), 117 in 2025 against 2024's 25. UC_CAL_ROADELC/UP: the vehicles' electricity
   (TRAELC and TRAELC_EV into TRA_CAR/LCV/BUS/MOP/MOT/HDT_*) 0.95-1.05 x FC_TRA_ROAD_E (UP + 0.05 PJ), nothing after
   2025; no bound where Eurostat has none (Switzerland, the UK after 2019: DESNZ for the UK later);
4. then the households' heat pumps (ambient heat 99 TWh in 2023 against Eurostat's 126, 0 of 18 cells within 5 %;
   services 41 against 63) and the weather step (section 125). On the D12 fast case (section 128): households 108
   against 126 in 2023 (France 34 against 46, Italy 3.6 against 9.6, Poland 2.4 against 6.8, Austria 1.8 against
   4.4; Spain 5.2 against 2.7), 104 against 136 in 2025 (on 2024); services 44 against 63 and 38 against 67. Design:
   a band on ambient heat as the gate counts it (the electric heaters' heat output minus their electricity, Eurostat's
   RA600 in FC_OTH_HH_E and FC_OTH_CP_E), a UC with UC_FLO +1 on the heat-pump processes' SPHEAT/WATHEAT outputs and -1
   on their electricity input, 2023 and 2025 (on 2024), the heat-pump set the processes with an efficiency above 1.

## 128. The base period runs to 2021: its investment bound follows (fifty-fifth regeneration)

The first fast case on the D12 milestones (`JRC_BAU_v5_fast25`, 2019, 2023, 2025; the fifty-fifth regeneration) took
442 units of UC slack (2.35 M discounted) on the old dwelling stock's paths (UCR_OldStock-Flat, -SDetH, -DetH, -DetH-70,
FX every second year, 2019 in all 31 regions), and the households' 2019 energy fell (Germany's heating oil 139 -> 124
TWh, the UK's electricity 104 -> 90, France's 157 -> 147; 2019's gate 348 -> 330 of 532). It had built 12 million
dwelling retrofits in 2019 (FLTPRE69-M, DETPRE45-M, SDEPRE45-M ...: START 2020-2021). TIMES lets a process invest in the
period that holds its START, and the base period 2019 now runs to 2021 (halfway to 2023, section 126); the run folder's
base-year rule (section 17) bounded new capacity in 2019 only for the technologies with START up to 2019. It now
bounds those with START up to the base period's end (`run_folder.base_year_bounds(dd, start, end)`, end = halfway to
the second milestone; test): 5,844 more bounds in BAU (30,145 -> 35,989). The processes without an investment cost
stay free (accounting devices: the gas network's TU_GASNAT ...).

The full BAU solve already submitted on the old run folder was cancelled; both run folders were rebuilt from the same
DD (no new xl2times) and BAU resubmitted (`JRC_BAU_v5-20261212-093746`, nic5), the fast case rerun. The first fast
case's other notes: 2023 at 140 of 537 cells within 5 %, 2025 against 2024 at 127 of 545 (the fifty-fourth: 123 and
57); Romania's electricity import floor in 2025 (UCE_CAL-IMP-MIN, 0.85 x 2024's) took 10.1 units of slack.

The rerun fast case (`JRC_BAU_v5_fast25-20261212-093859`, the fixed run folder): no retrofit in 2019, the households
back (2019's gate 348 of 531; 2023 143 of 536; 2025 against 2024 131 of 545), but the old stock's slack unchanged to
the decimal (206.3, 144.8, 68.3, 22.6): it was not the retrofits. Those are exactly one year of the paths' decline
(half of 2018 -> 2020, summed over the regions: 206.3, 144.8, 68.3, 22.6). UCR_OldStock-* fix the old dwellings (UC_RHSRT FX)
every second year (2018, 2020 ...) with no interpolation option, and TIMES migrates such a point into the period that
holds it: the base period 2019-2021 took 2020's value, one year of demolition below the 2019 stock (before D12 the base
period was 2019 alone and held no point: the UC was off). The slack is a constant on a fixed stock (no other
decision moves), so the BAU full solve on that run folder runs on. For the next regeneration: UCR_OLDSTOCK-*
skip_start_year in `uc_rebase.csv` (from 2023; test). Romania's 2025 import floor slack (10.1) stays for now: its 2024 imports
(53.8 PJ, 0.85 x = 45.7, of which 10.8 fixed from Serbia, Ukraine and Moldova) are probably beyond what its
interconnectors with Hungary and Bulgaria carry in the model (to check in the full solve).

## 129. The fifty-fifth BAU: the first full solve on the D12 milestones

`JRC_BAU_v5-20261212-093746` (nic5; run folder with the base-period bound of section 128): objective 39,494,076, of
which 2.35 M the old dwelling stock's constant slack (section 128; out in the next regeneration). Not comparable with
the fifty-fourth's 37,408,333 (other periods: the base period weighs three years). Gate, (country, sector, carrier)
cells above 1 TWh within 5 % (countries with Eurostat's values; 2025 against 2024):

| sector | 2019 | 2023 | 2025 | total model / Eurostat 2019 | 2023 | 2025 |
|---|--:|--:|--:|--:|--:|--:|
| Agriculture | 44 / 57 | 18 / 53 | 14 / 55 | 1.00 | 1.00 | 1.00 |
| Commercial | 85 / 114 | 34 / 107 | 27 / 106 | 0.97 | 1.05 | 1.09 |
| Industry | 49 / 142 | 25 / 135 | 27 / 136 | 0.97 | 0.91 | 0.88 |
| Residential | 118 / 143 | 51 / 138 | 46 / 140 | 1.00 | 0.99 | 0.96 |
| Transport | 52 / 75 | 7 / 77 | 9 / 81 | 0.99 | 0.92 | 0.88 |
| all | 348 / 532 | 135 / 537 | 123 / 544 | | | |

(the fifty-fourth: 348, 123 and 57; the totals' columns without the countries Eurostat lacks). The demands of 2023
and 2025 follow Eurostat's change since 2019 (section 124), but the energy falls faster: the model's new devices
are more efficient than the fleet that history kept, above all the electric cars and vans (road electricity 4 x
Eurostat's, section 127: an electric car uses a third of a petrol car's energy), and industry's new units. The next
batch (section 127: generation, retirement, road electricity; the old-stock rule) holds part of it; industry's and
the services' carriers are the next reads.

Dummies: as the fifty-fourth's (IND port items, Switzerland's services heat), plus paper demand in Sweden and Croatia
(IPL 5.9 PJ in 2019) and small Swedish aluminium, chlorine and steel-scrap items (IMPDEMZ 96,743 discounted, the
fifty-fourth 6,329). Sweden's pulp and paper ran at 0.38 of 2019's: its wood imports over TB_BIOWOO-G26 fell from 225
to 154 PJ because France stopped exporting (46.6 PJ in the fifty-fourth): France burns more wood for power in 2019
(ELCWOO00 153 -> 165 PJ) and its energy crops gave 42 PJ instead of 78 (bound 151, not binding). Open: the cause in
France's 2019 power or biomass (the next batch moves the power fleet; to read on the fifty-sixth). UC slack besides
the old stock: Romania's 2025 import floor (10.1: 0.85 x 2024's imports together with 0.85 x its exports, both at the
floor; its interconnectors carry 31 PJ each way; Romania's 2024 transit is beyond the model's timeslices), the rest
below 0.2.

The fifty-fifth NetZero (`JRC_NetZero_v5-20261212-123337`, on the BAU's 2019 by FIXBOH): 44,149,580, of which the same
2.35 M of old-stock slack (fixed with the BAU's 2019); its own UC slack is below 0.1 (TUC_ISTRUC_RIR-CYC in Norway
2050-2060, ALU-ANO in Switzerland and the UK 2025); dummies the BAU's, plus Malta's navigation and Czechia's domestic
aviation after 2030 (below 0.1). Gate: 2019 348 of 532, 2023 135 of 532, 2025 against 2024 118 of 538.

## 130. The fifty-sixth fast case: the batch at work; wind potentials, wind's weather, industry's gas

`JRC_BAU_v5_fast25-20261212-135403` (the fifty-sixth regeneration: the batch of section 127 and the old-stock rule):
UC slack 85 k discounted (the old stock's 2.35 M gone); gate 2019 348 of 531, 2023 138 of 542, 2025 against 2024 125
of 549 (more cells above 1 TWh). What the batch did, in 2023 (2025 on 2024's):

- road electricity: transport electricity 74 TWh against Eurostat's 70 (fifty-fifth: 122), 81 against 78;
- PV and wind: PV 202 GW against Eurostat's 247 (148 before; its generation is Eurostat's, the model's load factor
  higher), onshore wind 196 against 202, offshore 31 against 19 (see below);
- the kept fleet: gas capacity 297 GW (the 2019 stock, 252, kept, and new plants for adequacy now that more of the
  generation is variable), oil 68 (Eurostat 26: the stock, idle).

New slack: (1) the potentials of new wind (AU_ELC_WOFCAP_H 7.4: Norway 3.0, France 1.0, Finland, Croatia, Poland;
AU_ELC_WONCAP_* 0.5 in Croatia, Luxembourg, Greece): the generation floor makes the model build what history built,
beyond the template's 2010s potential paths; they now apply from 2030 (uc_rebase.csv: AU_ELC_WONCAP_*, AU_ELC_WOFCAP_*
skip_until:2025; test), the calibration years being held by their generation; (2) the wind cap (UC_CAL_GENWINUP 2.6:
Romania 1.8, Belgium 0.6, Bulgaria 0.2 in 2025): their existing fleet, which cannot curtail, makes an average year's
wind, more than 1.05 x 2024's (a low-wind year): wind's band is now 0.85-1.15 (weather, +-10 %), PV's stays 0.95-1.05,
and no band below 0.5 PJ (Iceland's wind: 0.1 of floor slack). The fast case is rerun with the run folder's part
(the potentials from 2030), the band in the next regeneration.

Industry's carriers (2023; 2025): gas 0.77 x Eurostat (0.72), oil 0.63 (0.59), coal 1.08 (1.08), the rest within
4 %: the model switched fuels with 2022-2023's prices as history did not (Germany 143 TWh of gas against 198). The
corridor held nothing in those years (interpolated between 2019's narrow band and 2030's wide one). Corridor_Milestones
(`calibration.py --milestones <case>`, from the fifty-fifth's 2019; test): industry's gas (INDFINGAS: INDGAS, INDCOG,
the steel gases; their balances are FX, so a floor is burnt, not dumped) within 0.95-1.05 x the range between Eurostat's
value and the model's 2019 times Eurostat's change since 2019 (the corridor's base-year anchoring, section 35), its
solids capped (no floor: Norway's ferro-alloy reductants, section 121). Industry's oil is left: INDHFO, INDLFO ... have
LO balances, a floor could be met by dumping. Transport's oil (0.91 x, 0.86 x) also: the road demands follow the
energy's change since 2019 while the model's new cars are more efficient than the fleet history kept (to read).

The rerun (`JRC_BAU_v5_fast25-20261212-140822`, the run folder with the wind potentials from 2030): their slack is gone
(UC slack 51.6 k discounted, 85.3 k before); left: Romania's import floor, the wind cap (2.6) and Iceland's wind floor
(0.1), which the band and the 0.5 PJ threshold remove in the next regeneration. Gate 346, 136, 124 (348, 138, 125).

## 131. The fifty-sixth BAU; the wind potentials after 2025

`JRC_BAU_v5-20261212-135216` (the batch of section 127 and the old-stock rule): objective 37,434,323 (the fifty-fifth
39,494,076 with the old stock's 2.35 M); UC slack 120 k discounted; gate 2019 346 of 532, 2023 139 of 537, 2025 against
2024 130 of 543 (the fifty-fifth: 348, 135, 123). Its UC slack is the wind potentials' (the rule of section 130 is not
in it): in 2023 and 2025 as the fast case showed, and after 2025 in Norway (AU_ELC_WONCAP_H 3.6 in 2030, 0.9 in 2035)
and Luxembourg (0.05): the turbines the calibration years build outlive 2025 and the class's 2030 potential (Norway's
1.2 GW, a 2010s projection) is below history (Eurostat: 5.1 GW of onshore wind in 2024). powerplants.py now raises
the high-wind class's potential from 2030 to at least 1.15 x (what history built beyond the existing fleet by 2024 +
half the fleet alive in the year), the fleet outside JRC-IDEES on the sheet's own ENTSO-E row (Norway 1.1 GW;
wind_potential_history, test): 15 values (Norway 1.2 -> 5.2 GW, Finland 2.2 -> 8.2, Sweden 8.8 -> 14.1, Lithuania,
Estonia, Croatia ...). With the rules of section 130 (potentials from 2030, wind's band, industry's gas) this goes into
the fifty-seventh regeneration.

## 132. The buildings' heat pumps on Eurostat's ambient heat

The gate counts the buildings' ambient heat as Eurostat does (RA600: what heat pumps take from the air or the ground),
the model's as its electric space heaters' heat beyond their electricity (`validate.ambient_heat`). On the fifty-sixth
fast case: the households' 92 TWh in 2023 against Eurostat's 126 (France 34 against 46, Italy 3.6 against 9.6, Poland
2.4 against 6.8, Austria 1.8 against 4.4), 93 in 2025 against 2024's 136; the services' 44 against 63 and 38 against 67:
the heat-pump fleet of 2020-2024 did not follow history. The families with an efficiency above 1 in the fifty-sixth BAU:
the households' R_ES-SH-*_ELC-HPA and -HPG (air and ground, COP 2.6 and 3.2); the services' C_ES-SH-*_ELC (the existing
stock, 1.1-1.3), _ELC02 (up to 1.2) and _ELC03 (2.5-3.7); the water heaters and the households' resistance heaters stay
below 1. `datapipe/build/heatpumps.py` (in the build's order, test): per sector a UC with UC_FLO +1 on these families'
space heat (R_ES-*-SPHEAT, NR_ES-*-SPHEAT) and -1 on their electricity (RSDELC, COMELC), the gate's ambient heat,
within 0.85-1.15 x Eurostat in 2023 and 2025 (on 2024's), nothing after 2025 (option 1), none below 0.5 PJ or without
Eurostat (Sweden reports none; Switzerland, the UK). Wider than the other bands: Eurostat's ambient heat is the member
states' estimate, and the heat delivered displaces the households' gas (their gas cells, 20 of 22 within 5 % in 2023,
to watch). Its layout (a heat row with the right-hand sides and an electricity row with -1 per year, as the
effort-sharing sheet's extra rows) and the industry corridor's insert table checked first through xl2times on three
regions (AT, BE, NO; `datapipe/veda/build_v5.sh`).

## 133. The industry solids' floor in the calibration years

The fifty-seventh regeneration's NetZero run folder stopped before its solve (the run folder's check, section 33):
three bounds with LO above UP, all industry solids (COM_BNDPRD INDFINSOLID: Estonia 2023 LO 0.32 > UP 0.21, 2025 0.48 >
0.04, Hungary 2025 5.0 > 1.9). Corridor_Milestones (section 130) capped the solids in 2023 and 2025 but left their floor
to the corridor, interpolated between 2019 (0, section 121) and 2030; where the solids fell faster than that path, the
floor rose above the new cap. The solids' floor is now written too, at 0 in the calibration years as in the base year
(NO_LO; test). The BAU's xl2times job (on the same sheets) was cancelled and both regenerations restarted.

The fifty-sixth NetZero (`JRC_NetZero_v5-20261212-144835`, on the BAU's 2019): 42,050,234; its UC slack the BAU's
(Romania's import floor, the wind cap and Luxembourg's potentials, all removed or explained by sections 130-131) and
below 0.1 of its own; gate 2019 346 of 532, 2023 134 of 536, 2025 against 2024 116 of 538.

## 134. The fifty-seventh fast case: the heat pumps' band misses the new heat pumps

`JRC_BAU_v5_fast25-20261212-165101` (sections 130-133): gate 2019 350 of 531, 2023 133 of 538, 2025 against 2024 120
of 542 (the fifty-sixth fast case: 348, 138, 125). The wind potentials' and the wind cap's slack are gone; industry's gas
0.82 x Eurostat in 2023 (0.77) and 0.81 in 2025, its coal 0.88 (1.08), industry 31 cells within 5 % in 2023 (25); its
oil stays 0.61 (no floor: section 130). But the households' heat-pump floor took 450 units of slack in 23 regions
(1.9 M discounted): UC_CAL_AMBRSD counted the heat-pump families active in the fifty-sixth BAU, which are the existing
stock (R_ES-SH-*_ELC-HPA, -HPG: fixed capacity); the heat pumps the model builds (R_ES-SH-*_ELC02, _ELC04 to _ELC11:
air-to-air, air-to-water, ground, groundwater, some reversible) take their ambient heat as an explicit input (RSDAHT,
RSDGHT; the services' COMAHT, COMGHT), which the gate counts as the carrier Ambient heat, and were not in the UC. The UC
now adds +1 on those inputs over every process of the sector (R_ES-*, C_ES-*; the stock families have no such input:
nothing counted twice); on the fifty-sixth BAU's 2023 the UC's sum is the gate's ambient heat within 1.5 TWh a country
(households 106.7 TWh against the gate's 105.2; services 30.8 against 36.9, inside the band's 15 %). Test. The
fifty-seventh full solve, already running, keeps the old UC (its slack a penalty on top of the solution); the corrected
one goes into the fifty-eighth regeneration.
Checked through xl2times on AT, BE, NO: UC_FLO +1 on RSDAHT/RSDGHT of R_ES-SH-*_ELC02, _ELC04, _ELC05, _ELC06 ... in
2023 and 2025 (the three-region build needs up to 8 GB here: at 7 GB it was OOM-killed once, run through
scripts/capped.sh --mem 8G).

## 135. The services' heat per floor area in 2023 and 2025

The services were 1.05 x Eurostat in the fifty-fifth's 2023 and 1.09 x in 2025 (section 129), their oil 1.31 x and
their electricity 1.18 x in the fifty-seventh's 2023, 23 of 107 cells within 5 %: their heat follows their buildings,
whose floor area follows the 2016 projection (ServBldg_Projection, 2019 -> 2060) at 2019's heat per floor area (VDA_FLOP
of NRbldg-<type>'s NR_ES-<type>-SpHeat and -WatHeat, 2019 and 2050, option 5), while Eurostat's services' fuels and
heat (FC_OTH_CP_E without electricity) fell from 2019 to 2023: Germany 0.83, France 0.85, Italy 0.81, the Netherlands
0.82, Belgium 0.81 (the energy crisis's savings, milder winters; Spain 1.04). A lower floor area would not do (the stock
runs at AF FX 1: its heat follows its capacity). `datapipe/build/services_heat.py` (after dwellings in the build's
order; test): each building type's space and water heat per floor area in 2023 and 2025 (on 2024's) = 2019's (from
the last regenerated case's DD) x Eurostat's change since 2019 / the floor area's growth on the projection (Germany
0.83 / 1.024), clipped to 0.6-1.3, an insert sheet of Scen_ZATEMP_Calibration (INPUT at 2023 and 2025, 696 values; the
2050 value and the option stay). Checked through xl2times on AT, BE, NO: VDA_FLOP of Austria's offices 0.396 (2019),
0.314 (2023), 0.331 (2025), 0.269 (2050). Countries without Eurostat (Switzerland, the UK) keep the template's path.
For the fifty-eighth regeneration, with the heat pumps' explicit ambient heat (section 134).

The fifty-seventh NetZero (`JRC_NetZero_v5-20261212-174733`, on the BAU's 2019): 43,930,586, its UC slack the
BAU's (the heat-pump floor's 450, fixed in section 134; Romania's import floor) and below 0.1 of its own; gate 2019 346
of 532, 2023 129 of 533, 2025 against 2024 117 of 535.

## 136. The fifty-eighth fast case

`JRC_BAU_v5_fast25-20261212-190111` (sections 134-135): UC slack 41 k discounted (the fifty-seventh fast case's 1.92 M,
the heat-pump floor, gone); gate 2019 349 of 531, 2023 142 of 542, 2025 against 2024 122 of 547 (the fifty-seventh fast
case: 350, 133, 120). The households' ambient heat 0.87 x Eurostat in 2023 and 2025 (0.73, 0.70), their gas 1.04 and
1.03; the services in 2023: oil 1.12 x (1.31), electricity 1.09 (1.18), 33 cells within 5 % (25); in 2025 their
electricity is 1.21 x (22 cells). Cells within 5 % by sector, 2019 / 2023 / 2025: agriculture 44 / 17 / 14, services
85 / 33 / 22, industry 50 / 32 / 29, households 118 / 49 / 48, transport 52 / 11 / 9. Next reads: transport (its oil
0.92 x in 2023, gas 0.54 x), agriculture, the services' 2025 electricity, industry's oil (0.61 x).

## 137. Transport's oil and agriculture's mix in 2023 and 2025

Transport, the gate's weakest sector (11 of 77 cells within 5 % in 2023, 9 of 81 in 2025, the fifty-eighth fast case):
its road energy 0.83-0.94 x Eurostat's in 2023 (Germany 0.93, Poland 0.83, Belgium 0.80; aviation 1.03-1.19): the road
demands follow the energy's change since 2019 (section 124) and the model's vehicles of 2020-2025 are more efficient
than the fleet history kept. Road activity from JRC-IDEES 2023 instead (passenger-km, tonne-km by vehicle type) would
not do it alone: it differs from the energy index both ways (Germany's cars 0.957 against 0.879, Italy's 0.92 against
1.044). Transport's oil is held in the milestone corridor (TRAFINOIL in Corridor_Milestones, 0.95-1.05 x the range
between Eurostat and the model's 2019 times the change, from the fifty-seventh BAU's 2019): TRADST, TRAGSL*, TRAJTK,
TRALPG and TRAFINOIL have FX balances, so the floor is burnt by the older vehicles, not dumped.

Agriculture's carriers were within 1 % of Eurostat in total but 17 of 53 cells within 5 % in 2023 (14 of 55 in 2025):
its shares (FLO_SHAR LO of the demand technology's end uses and of the two multi-fuel end uses' fuels, 2019's,
extrapolated with option 15) kept 2019's mix. agr.py now adds the shares of 2023 (JRC-IDEES 2023 reconciled with
Eurostat 2023) and 2025 (JRC-IDEES 2023 reconciled with Eurostat 2024) as FLO_SHAR LO points (AGR_Shares_Milestones,
Scen_ZATEMP_Calibration, 44 rows; Norway on its proxy, the UK (no Eurostat after 2019), Switzerland and Iceland keep their 2019 shares). Both
checked through xl2times on AT, BE, NO (Austria's electricity share of low-enthalpy heat 0.31 in 2019, 0.41 in 2023,
0.40 in 2025; TRAFINOIL 297-345 PJ in 2023); test. For the fifty-ninth regeneration.

The fifty-eighth BAU (`JRC_BAU_v5-20261212-185928`, sections 134-135): objective 37,272,218, UC slack 41 k discounted
(Romania's import floor and below-0.1 items); gate 2019 346 of 532, 2023 138 of 536, 2025 against 2024 114 of 540. Against
the fifty-seventh by sector (2023; 2025): services 29 (23); 19 (24), industry 31 (31); 23 (27), households 49 (48); 47
(46), transport 12 (13); 11 (11), agriculture unchanged: 2023's services gained, 2025's lost (their electricity 1.21 x
on the fast case: the services' heat pumps held to 2024's ambient heat with less heat to deliver, section 135) and
industry's 2025 lost four: to read on the fifty-ninth.

The fifty-ninth fast case (`JRC_BAU_v5_fast25-20261212-205630`, section 137): gate 2019 349 of 531, 2023 159 of 538,
2025 against 2024 144 of 543 (the fifty-eighth fast case: 349, 142, 122); UC slack 41 k (Romania's import floor, items
below 0.1). Agriculture 38 cells within 5 % in 2023 and 38 in 2025 (17, 14): its shares of 2023/2025 work. Transport 13
and 12 (11, 9): its oil 0.92 and 0.88 x Eurostat in total (the TRAFINOIL band holds the corridor's aggregate, whose
definition, with the maritime bunkers' diesel and without their fuel oil, differs from the gate's transport oil), its
bioenergy 1.20 and 1.52 x (new: to read), its gas 0.53 and 0.37 (CNG and LNG vehicles, the gas pipelines'
compressors out of the gate since section 108).

Transport's bioenergy in the fifty-ninth fast case: Germany 74 TWh in 2025 against Eurostat's 30 (2.46 x), Poland 2.2 x,
Italy 1.4 x. Germany's E85 blender (BLDGSLE85) took 6,166 kt of ethanol in 2025 (~165 PJ; none in the fifty-eighth):
E85 (TRAGSLE85) is a member of TRAFINOIL, so the new transport-oil floor (section 137) is met by a fuel 85 % bio, and the
biofuel band (Biofuel_Calibration, UC_CAL_BIO*) covers the SP95 and diesel blenders only (BLDGSLSP95, BLDDSL). The fix,
for the next cycle (not made: the run ended here): the E85 blender in the petrol band (BLDGSLE85 and TRAGSLE85 in the
UC_CAL_BIOGSL rows, or E85's activity capped at history in 2023/2025), or TRAGSLE85 out of the floor's aggregate.

The fifty-eighth NetZero (`JRC_NetZero_v5-20261212-200318`): 41,758,544, UC slack 41 k (the BAU's), gate 2019 346 of 532,
2023 123 of 536, 2025 against 2024 108 of 538. The fifty-ninth BAU (`JRC_BAU_v5-20261212-205449`, section 137): 37,305,572,
UC slack 41 k, gate 2019 346 of 532, 2023 158 of 533, 2025 against 2024 136 of 540 (the fifty-eighth: 346, 138, 114). Both
fetched by hand at 4 GB (the watchers' 6 GB + 3 GB margin waited: ~7 GB free with a desktop session open); the
fifty-ninth NetZero (`JRC_NetZero_v5-20261212-220321`) submitted on its 2019.

The fifty-ninth NetZero (`JRC_NetZero_v5-20261212-220321`, on the fifty-ninth BAU's 2019): 41,790,294, UC slack 41 k (the
BAU's), gate 2019 346 of 532, 2023 149 of 533, 2025 against 2024 135 of 538. The last run of the autonomous phase
(12 Dec 2026); the handover is docs/data/handover.md.

## 138. The sixtieth batch: E85, the corridor on the model's path, the buildings' electricity and oil

(Resumed 19 Dec 2026 from the handover; read on the fifty-ninth fast case `JRC_BAU_v5_fast25-20261212-205630` and the
fifty-ninth BAU, before any new solve.)

1. **E85 and the transport-oil floor** (the handover's first item). Germany's TRAFINOIL stood exactly at its floor in
   2025 (2,158.03 PJ) with 209 PJ of E85 (TRAGSLE85: a member of the aggregate, 85 % ethanol; the blender BLDGSLE85 took
   6,166 kt of ethanol) and the blends' biofuels besides: the gate's oil products at 0.83 x Eurostat, its bioenergy at
   2.46 x. Two causes. E85 was outside the petrol band (UC_CAL_BIOGSL counts BLDGSLSP95 only): its blender's certificates
   and its output are now in UC_CAL_BIOGSL and UC_CAL_BIOUPGSL with the petrol blender's coefficients
   (calibration.EXTRA_BLENDERS), Eurostat counting E85's ethanol in the petrol share (R5210P). And the corridor's
   transport oil was the fossil statistic while TRAFINOIL counts the blends whole: a floor at 0.95 x the fossil oil is met
   with 0.83 x of oil and the rest biofuel. final_energy's transport oil now includes the liquid biofuels (FC_TRA_E,
   INTAVI, the bunkers), as the buildings' oil always did.
2. **The milestone corridor on the model's path.** The bands of section 130 spanned the range between Eurostat's value
   and the model's path (LO 0.95 x the lower, UP 1.05 x the higher). The corridor measures what the model produces
   (VAR_Comprd of the aggregates), the gate what the sectors consume, so an edge in Eurostat's units lands anywhere in
   the gate's: on INDFINGAS (natural gas and the steel works' gases, against Eurostat's 4100 and 42xx) the floor was
   0.95 x Eurostat for every country whose 2019 production exceeds the statistic, and the gate showed Germany's natural
   gas at 0.79 x in 2023, whose 2019 is at 1.01 (the model kept its steel gases and cut the natural gas), 0.82 x for the
   countries together, 2 of 24 cells within 5 %. The bands are now around the model's own path, its 2019 value times
   Eurostat's change, within 0.98-1.03: a calibration year's ratio to Eurostat is its 2019 one, where the base year is
   right the cell passes, and where it is not the error stays the base year's (the IND port, D11) instead of a drift.
   The band is narrower than the gate's tolerance so that a solution resting on a bound is within 5 % whenever 2019 is
   within 2 %. Industry's gas is banded as INDGAS against Eurostat's 4100 (natural gas alone): a member of the FX
   INDFINGAS, it cannot be in surplus (on the fifty-ninth BAU no member of an FX aggregate is: at most 0.02 PJ), so
   the floor is burnt.
3. **Oil both ways.** Industry's oil (INDFINOIL: 0.62 x Eurostat in 2023, 0.57 in 2025, 0.2-0.6 x its own path in every
   country; its carriers alone could be dumped, the aggregate is FX) and the households' and the services' oil. Those
   were 1.10 x Eurostat in 2023 (Austria 1.52, Finland 2.27, Italy 1.56) for a reason the fifty-ninth fast case shows:
   with the 2022-2023 prices LPG and heating oil were cheaper than natural gas, and the devices built then took them:
   Germany's households burned 33 PJ of LPG in 2019 and 208 in 2023, in the new "gas" boilers (R_ES-SH-*_GAS01-03 take
   RSDLPG as well as RSDGAS), Austria's 1.2 and 34; Italy built oil boilers for 71 PJ. RSDFINOIL and COMFINOIL are
   COM_AGG of RSDOIL/RSDLPG and COMOIL/COMLPG, FX in every region.
4. **The services' electricity, 1.10 x Eurostat in 2023 and 1.21 x in 2025**: not the heat pumps but the new appliances.
   SubRES_30's update rows (INS-UPD_Others) multiply each new appliance's EFF by the reciprocal of the template's INPUT
   coefficient, by region; the COM template was recalculated on 2019, the update rows kept the 2010 reciprocals, so per
   unit of service the new appliances take 1.2-6.8 x the 2019 stock's electricity (Germany: lighting 0.073 against
   0.039 PJ, ventilation 0.102 against 0.016, ICT 0.0027 against 0.0018). As the old stock retires (PRC_RESID to 0 by
   2029), Germany's six uses went from 380 PJ in 2019 to 465 in 2023 and 549 in 2025 (+99 PJ of ventilation alone
   between 2023 and 2025) while Eurostat's services' electricity fell 7 %, and the demands of the six uses follow it.
   `datapipe/build/appliances.py`: the six update rows on the reciprocal of the base year's INPUT (the overlay's
   TechELC-COM), so that a new appliance takes the 2019 stock's electricity times the template's ratio (fluorescent
   lighting 0.84, A+ refrigerators 0.72, the others 1: "equal to other equipments"); 162 of the 222 (region, use)
   factors change, the ten countries without a recalculated template none. The households' rows need nothing: their
   INPUT coefficients are still the published ones. Proper new appliances are phase 2's technology update (D4).
5. **The buildings' electricity banded** (`datapipe/build/sectorelc.py`): the households stood at 0.80 x Eurostat in
   Austria (whose statistic rose 22 % since 2019), 0.85 x in Slovakia and Slovenia, 1.26 x in Cyprus, 1.12 x in Denmark:
   their appliance demands follow Eurostat's change, the electric heating and cooling the prices. UC_FLO on RSDELC and
   COMELC (only the sector's processes take them: the constraint is exactly the gate's figure) within 0.95-1.05 x
   Eurostat in 2023 and 2025 (on 2024's), as the road electricity; nothing after 2025.
6. **Romania's import floor**: 10.1 units of UC slack in every solve since D12. Its 2025 imports reached 35.6 PJ for a
   floor of 45.7 while its exports stood at their floor (36.7) exactly: a transit (Eurostat 2024: 53.8 in, 43.1 out)
   that its links cannot carry in the model's twelve timeslices. Its floors at 0.5 x the flow after 2019 (trade.TRANSIT).

Two traps found on the way. `calibration --write` copied the published workbook's sheet list over the overlay's and so
dropped every sheet the other builders had added to Scen_ZATEMP_Calibration: it copies only when the overlay has none.
And re-basing the whole corridor on the fifty-ninth BAU's 2019 would have moved anchors that the solve itself had
pushed (one country's RSDHET 3 x): a loop. The corridor sheet keeps its committed anchors; only its TRAFINOIL rows take
the new statistic (144 bounds).

The batch went into the sixtieth regeneration (`regen_pair.sh 60`, 19 Dec 10:02): **infeasible**. The fast case ended
"the model was built, and GUROBI ended with INFEASIBLE", the BAU full solve OTHER_ERROR, NetZero UNSUPPORTED (FIXBOH on
a BAU result that does not exist); the watchers' fetches read the fifty-ninth's results and printed its numbers. The
bands were hard bounds on production (COM_BNDPRD), and the fifty-ninth fast case shows how far the model was from them:
industry's oil at 0.2-0.6 x the floors in every country (France 45 PJ in 2023 against 140 and 23 against 128 in 2025,
Ireland 0.4 against 15, Spain 21 against 90, Italy 37 against 126), because the existing oil-fired units are idle from
2023 (IOIPRCLFO00 and the like: France's other industries burnt 52 PJ of light fuel oil in 2019, nothing in 2023) and
the model builds other-fuel units; the services' oil at 0.6-0.9 x the floors in a dozen countries; the households' oil
at 1.3-2.3 x the caps in the countries that had turned to LPG. What cannot take the oil back (a stock, a start date, a
supply) is for Gurobi's feasibility relaxation of the fast case's matrix to say (`diag_feasrelax_fast_nic6.sbatch`).

Two more findings of the read, before the sixty-first regeneration:

7. **A floor on the production of a commodity that may be in surplus is met by throwing it away.** `datapipe.diagnose`
   now lists the energy produced and not used in the calibration years too (it did for the base year only). The
   fifty-ninth fast case: 185 PJ of RSDBIO in 2023 and 382 PJ in 2025 in 20 regions, produced at the corridor's floor
   and not burnt (France 27 and 65 PJ above what its boilers took, Poland 39 and 53, Romania 23 and 41): bought biomass,
   thrown away, in every solve since the corridor was re-based. The buildings' biomass is banded on what the sector's
   processes take (UC_FLO 1 on RSDBIO into R_ES-*, COMBIO into C_ES-*: UC_CAL_RSDBIO and ...UP, within MS_BAND of the
   path) and its production floor is 0 in the calibration years. Left as found: SUPCOA 262 PJ in 2023 (coal and coke
   supplied and not used, 8 regions: forced mining and coke production upstream), GASBFG 230 (the steel works' gas,
   flared), TRAELC_EV 108 (ES, IT, PT: the charging stations run at their capacity's full load, 63 PJ in Spain for a
   few PJ into the cars).
8. **The bands of the calibration years are user constraints since the sixtieth's failure** (`Corridor_Bands.csv`:
   UC_COMPRD on each aggregate's production, in the road electricity sheet's layout; the insert table
   Corridor_Milestones keeps only the production floors set to 0, which override the corridor's own interpolation).
   An unreachable band is slack priced at 2222 MEUR a unit: visible in the diagnose, attributable, and the model solves
   elsewhere. Checked through xl2times on AT, BE, NO: 72 UC_COMPRD rows, the UC_FLO rows of the biomass, the zero
   floors as COM_BNDPRD. Into the sixty-first regeneration (15:20) with item 7.

**The sixty-first cycle (19 Dec 2026).** All three solved:

| | BAU `JRC_BAU_v5-20261219-160116` | NetZero `JRC_NetZero_v5-20261219-171930` | fast case `JRC_BAU_v5_fast25-20261219-160258` | s59 BAU |
|---|--:|--:|--:|--:|
| objective (MEUR, discounted) | 37,493,807 | 41,573,674 | – | 37,305,572 |
| UC slack (MEUR, discounted) | 644,490 | 644,088 | 63 k | 41,160 |
| gate 2019 | 348 of 532 | 348 of 532 | 348 of 531 | 346 of 532 |
| gate 2023 | 204 of 534 | 200 of 534 | 198 of 534 | 158 of 533 |
| gate 2025 (against 2024) | 198 of 536 | 195 of 535 | 198 of 538 | 136 of 540 |

Cells within 5 % by sector, the full BAU, s59 -> s61: 2023: households 46 -> 67, transport 12 -> 34, services 27 -> 29,
industry 31 -> 32, agriculture 37; 2025: households 43 -> 71, transport 11 -> 31, services 19 -> 29, industry 24 -> 28,
agriculture 38. The RSDBIO surplus is gone (382 PJ in 2025 on s59; not in the list any more). Industry's floors were met
without slack, and its cells did not move: on its own path a calibration year's ratio to Eurostat is the 2019 one, and
its 2019 is at 48 of 139 (the IND port, D11).

9. **The corridor's own floors bound under the new caps.** The slack sat on two caps: the services' oil (UC_CAL_
   COMFINOILUP, 81.5 units in 10 regions) and the households' (UC_CAL_RSDFINOILUP, 53.8 in 9), the rest below 6 units
   (COMBIO's floor 5.7 in ES, FR, SI; INDGAS's floor 4.8 in EL; the services' electricity cap 1.8 in EE). The model
   was not choosing oil: Germany's services produced 108.86 PJ of oil products in 2023 and 101.35 in 2025, exactly the
   corridor's floor interpolated by TIMES between its 2019 (123.87) and 2030 (82.58) columns, against Eurostat's fall by
   half (the cap 69.4 and 66.0); the households' likewise (397 PJ against an interpolated 393). Three fast cases
   without a regeneration settled it (`x61_noelc`: no electricity bands on the buildings; `x61_nogascap`: no annual gas
   caps; `x61_oilfree`: no caps on the oil): the oil's excess was identical to the digit in the first two, and the
   objective fell by the slack's cost in the third. The run folder's check does not see such a conflict (no bound is
   declared at 2023 or 2025: it is TIMES's interpolation of the corridor's two columns), which is why the sixtieth
   was infeasible without a word. The corridor's own production floors are now 0 in the calibration years for every
   banded aggregate (the hard insert table; the bands, user constraints, carry the floors): the sixty-second
   regeneration (23 Dec 2026, 08:40). Gurobi's feasibility relaxation of the sixtieth matrix ended in numerical
   trouble (status 12) as once before; the slack of the soft bands is the better diagnostic.

   A second trap on the way: on the sixty-first results INDFINOIL's band was written as 0 in every region. TIMES-OS
   reports an aggregate's own production as zero where nothing touched it in that period (INDFINOIL in 2019: no bound,
   no UC) and as the sum of its members elsewhere (2023, 2025: the UC); model_base_year took the zero. It now takes
   the members' sum wherever the aggregate's own record is missing or zero (test).

**The sixty-second cycle (23 Dec 2026).** The corridor's own floors at 0:

| | BAU `JRC_BAU_v5-20261223-093037` | NetZero `JRC_NetZero_v5-20261223-103029` | fast case `JRC_BAU_v5_fast25-20261223-093213` | s61 BAU |
|---|--:|--:|--:|--:|
| objective (MEUR, discounted) | 36,916,323 | 40,996,083 | – | 37,493,807 |
| UC slack (MEUR, discounted) | 69,519 | 69,117 | – | 644,490 |
| gate 2019 | 348 of 532 | 348 of 532 | 348 of 531 | 348 of 532 |
| gate 2023 | 218 of 534 | 209 of 534 | 208 of 535 | 204 of 534 |
| gate 2025 (against 2024) | 201 of 535 | 198 of 534 | 197 of 537 | 198 of 536 |

The objective fell by the slack that went (577 k): the oil caps' 135 units are gone. Cells within 5 % by sector,
the full BAU, s61 -> s62: 2023: services 29 -> 37, households 67 -> 71, industry 32 -> 33, transport 34 -> 35; 2025: +1
each. The slack left: the services' biomass floor in Spain, France and Slovenia (5.7 units), industry's gas floor in
Greece (5.5), the services' electricity cap in Estonia (1.9), then items below 1.

10. **A floor on an aggregate whose members may be in surplus is met by making the cheapest member and discarding it.**
    Industry's oil stood at its floor without a unit of slack, and the gate showed it at 0.45 x Eurostat in 2023
    (Germany 14 against 44 TWh; 0.96 in 2019). The fuel tech INDHFO00 made 216 PJ of heavy fuel oil in Germany in 2023
    and the industry burnt 25: 191 PJ, exactly the floor, produced and not used; 1,010 PJ over 27 regions. The UC on the
    aggregate (UC_COMPRD of INDFINOIL, a COM_AGG) counts the members' surplus as production, and the members INDHFO,
    INDLFO, INDLPG, INDNAP, INDRFG have LO balances: only the aggregate is FX, which binds nothing. The diagnose had
    not shown it: the balance row of INDHFO reads 0; `datapipe.diagnose.unburnt` now lists, by the flows, what is
    produced above what is consumed where the row shows no slack (the networks' losses appear there too: electricity,
    heat, gas grids). The bands of INDFINOIL, INDFINSOLID and INDGAS are on what is consumed since (UC_COMCON, a row per
    member, the right-hand side on the first: the template's CapIntermitt layout); TRAFINOIL, RSDFINOIL and COMFINOIL
    keep UC_COMPRD, their members have FX balances (transport's oil cells 22 of 29, the households' 14 of 18, the
    services' 11 of 15 in the sixty-second). And an aggregate's own record is never its production: barrier noise
    (1e-9) where nothing touched it, the surplus where something did; the base year is the sum of the members (test).
    Into the sixty-third regeneration (23 Dec 2026, 13:54).

What the sixty-second gate still misses, by carrier (the full BAU, 2023 / 2025): households: electricity 8 / 12 of 27
(the band is 0.95-1.05 and the gate's figure differs slightly from the constraint's: a solution resting on the bound
falls outside), ambient heat 1 / 0 of 16-17 (0.86-0.88 x, at its band's lower edge 0.85), solar thermal 0 of 7 (0.52-
0.61), heat 14 / 11 of 20, gas 12 / 13 of 19-20; services: electricity 9 / 7 of 29, gas 3 of 20 (0.83-0.89), heat 10 / 8
of 20 (0.87-0.89), ambient heat 1 of 11; industry: electricity 10 of 27, gas 6 of 24, coal 5 of 16, oil 1 of 22 (item
10), biomass 1 of 22 (1.21 x: above its path? it has no band), heat 11 of 14; transport: oil 22 of 29, bioenergy 4 of 22
(0.96 in total), electricity 8 of 15, gas 2 of 7 (0.37: CNG and LNG, unbanded); agriculture: biomass 2 of 8 (0.80).

**The sixty-third cycle (23 Dec 2026).** Industry's oil, solids and gas on what is consumed:

| | BAU `JRC_BAU_v5-20261223-143425` | NetZero `JRC_NetZero_v5-20261223-161459` | fast case `JRC_BAU_v5_fast25-20261223-143603` | s62 BAU |
|---|--:|--:|--:|--:|
| objective (MEUR, discounted) | 36,891,731 | not solved: OTHER_LIMIT | – | 36,916,323 |
| UC slack (MEUR, discounted) | 69,509 | – | – | 69,519 |
| gate 2019 | 349 of 532 | – | 347 of 531 | 348 of 532 |
| gate 2023 | 217 of 536 | – | 216 of 533 | 218 of 534 |
| gate 2025 (against 2024) | 205 of 537 | – | 196 of 537 | 201 of 535 |

The discarded heavy oil is gone (INDHFO left the flows' list), the floor on consumption was met without slack, and the
gate's industry oil went from 0.45 to 1.03 x Eurostat in total; its cells did not (4 of 22): on its own path a country
keeps its 2019 ratio (Austria 1.67 in 2019, Cyprus 1.62, France 0.79, Sweden 0.80), which is the IND port's to fix.
Industry's purchased heat fell to 0.72 and 0.51 x Eurostat as the oil came back (it has no band). NetZero's barrier
stopped at Gurobi's default of 250 iterations ("sub-optimal termination", objective 40,972,632 against 40,996,083 on
the sixty-second): the scenarios take `BarIterLimit=3000` since.

11. **The bands inside the gate's tolerance** (the sixty-fourth regeneration, 23 Dec 18:46). On the sixty-second BAU
    nearly every cell of the buildings' electricity sat on a band edge (0.949-0.951 or 1.050-1.054: 8 of 27 cells within
    5 % for the households, 9 of 29 for the services), because the band was the tolerance itself (0.95-1.05) and the
    constraint's quantity differs from the gate's figure by a fraction of a per cent. The Eurostat-based bands are now
    inside it: the buildings' electricity and road electricity 0.97-1.03, solar 0.98-1.02, wind 0.90-1.10, the biofuel
    shares 0.98-1.02; and the heat pumps' floor, on which every household sat (0.85-0.88 x Eurostat, 1 of 16 cells), is
    0.96. Open on the ambient heat: the band counts the space heaters' heat beyond their electricity and the new heat
    pumps' explicit ambient inputs, the gate every electric heater's heat (water heating included) shared with cooling;
    in France's and Finland's services the gate shows 1.45-1.52 x Eurostat with the band met, so the band's coverage is
    to align with `datapipe.validate.ambient_heat`.

   **The sixty-fourth cycle (23-24 Dec 2026).** BAU `JRC_BAU_v5-20261223-193715`: 36,913,684 (UC slack 77,190: the
   services' electricity cap in Estonia and Greece, 3.4 units; the rest as before); gate 348 of 532 / 277 of 538 / 262
   of 537. Cells within 5 % by sector, s63 -> s64: 2023: households 70 -> 103 of 135, services 37 -> 62 of 104, industry
   33 -> 34, transport 35 -> 36, agriculture 37; 2025: households 71 -> 102 of 137, services 32 -> 59 of 102. The
   households' electricity 26 of 27 and 25 of 27 cells (9, 12), their ambient heat 12 of 16 and 15 of 17 (1, 0); the
   services' electricity 29 of 29 and 28 of 29 (9, 7), their ambient heat 8 of 11 (1). (Its solve took 3 h 20 with
   the iteration limit at 3,000; the sixty-third's 80 min.) NetZero `JRC_NetZero_v5-20261223-230536` was submitted at
   23:05 with the same limit.

12. **The buildings' gas, district heat, coal and solar thermal heat, and transport's gas, on their paths** (the
    sixty-fifth regeneration, 23 Dec 23:33). What the sixty-fourth gate still misses in the buildings: the households'
    gas 9 of 19 cells (1.02 x Eurostat together) and 11 of 20, their district heat 14 of 20 and 10 of 20, their coal 0
    of 4, their solar thermal heat 0 of 7 (0.60 x: the stock's output falls while Eurostat's rose a fifth), their oil
    13 of 18 (their 2019 ratios); the services' gas 4 of 20 (0.87) and 4 of 20, their heat 8 of 20 (0.87) and 7 of 20,
    their oil 11 of 15; transport's gas 2 of 7 (0.37: CNG and LNG, unbanded). RSDGAS, COMGAS, RSDHET, COMHET, RSDCOA,
    COMCOA, RSDSOL, COMSOL and TRAGAS join MS_AGG on what is consumed (MS_CONS), within 0.97-1.03 of the path; solar
    thermal heat becomes a group of the buildings in the corridor's statistic (RA410). The households' coal dumped
    (RSDCOA 126-185 PJ produced and not used) should leave the surpluses with its corridor floor at 0. The band is
    0.97-1.03 since (was 0.98-1.03).

   **The sixty-fourth NetZero** (`JRC_NetZero_v5-20261223-230536`, 3,000 barrier iterations allowed): 40,991,752, UC
   slack 71,198, gate 348 of 532 / 277 of 538 / 262 of 537: its BAU's to the cell. The path bands hold NetZero to the
   same calibration years as the BAU, as they should.

   **The sixty-fifth fast case** (`JRC_BAU_v5_fast25-20261224-002457`): gate 347 / 304 / 295 (the sixty-fourth's:
   345 / 270 / 255). Households 116 of 135 cells within 5 % in 2023 (96) and 121 of 137 in 2025 (97): their gas 17 of
   19 and 19 of 20, their district heat 18 of 20 and 18 of 20, their solar thermal heat 6 of 7 and 6 of 7 (0.97 x), their
   coal 2 of 4 and 3 of 4; the services 86 of 104 (63) and 80 of 102 (59): their gas 19 of 20 and 19 of 20, their heat
   17 of 20 and 15 of 20. The new slack names the floors that cannot be met: the households' coal 103 units in 7 regions
   (the coal stoves retire faster than Eurostat's coal use falls), transport's gas 15 in Estonia and Sweden (CNG:
   Eurostat's rose, the model's fleet shrinks), the services' district heat 6.6 in Belgium, Estonia, Luxembourg and
   Slovakia, the services' coal 1.8. The coal of the buildings and transport's gas are capped only since (CAP_ONLY, apart
   from the base-year NO_LO; for the sixty-sixth cycle, armed to start when the sixty-fifth's NetZero is submitted:
   `datapipe/veda/slurm/chain_cycle.sh`); the services' heat floor stays (its slack is small). (The sixty-fifth's BAU
   full solve `JRC_BAU_v5-20261224-002316` waited in nic5's queue on priority from 00:23; the chain follows.)

13. **The scope of the IND port, measured.** `datapipe.industry_gap <case>` compares, by country and branch, the fuels
    the industry's processes take in with Eurostat's final consumption of the branch in the old convention (the
    branch in the process's name: IIS steel; IAL, ICU, INF non-ferrous metals; ICH, IAM, ICL chemicals; INM, ICM, ILM,
    IGH minerals; IPP paper; IOI the other industries; the fuel techs IND* left out; the heat bought is not compared:
    it reaches the branches through steam). On the sixty-fourth BAU's 2019, all regions together (PJ, model / Eurostat;
    `docs/data/v5_industry_gap_2019.csv`):

    | branch | coal | gas | oil products | biomass | electricity |
    |---|--:|--:|--:|--:|--:|
    | steel | 1,724 / 1,184 | 332 / 340 | 75 / 21 | – | 393 / 419 |
    | paper | 0 / 37 | 114 / 279 | 18 / 28 | 35 / 591 | 441 / 423 |
    | other industries | 44 / 98 | 771 / 1,339 | 348 / 526 | 183 / 334 | 1,811 / 1,777 |
    | chemicals | 38 / 116 | 537 / 843 | 272 / 322 | 19 / 21 | 675 / 676 |
    | minerals | 202 / 178 | 514 / 587 | 307 / 242 | 63 / 79 | 222 / 258 |
    | non-ferrous metals | 6 / 8 | 129 / 156 | 26 / 14 | – | 299 / 356 |

    Five gaps carry most of it: the paper branch's biomass (556 PJ: the black liquor loop, section 98), the other
    industries' gas (567) and oil (178) and biomass (151): the single-fuel process-heat and steam units whose stocks
    follow the template (section 49), steel's coal (+540: the blast furnaces' coefficients and the old convention's
    coke, sections 83, 101, 111), the chemicals' gas (306). Electricity matches everywhere but the non-ferrous metals
    (57 PJ) and minerals (36). With the path bands, each of these is kept through 2023 and 2025 (industry's 2019 ratios:
    48 of 139 cells), which is why the port comes first now.

14. **The old renewable-electricity-in-transport target, from 2030** (commit 9a7f0fe; `TUC_EU-ELCTRANSCONS-R`,
    `skip_until:2025` in `model/v5/uc_rebase.csv`). The published target (part of the transport renewables target) has 125
    units of slack in 16 regions in 2019 against the historical fleet; from 2020 its floor fought the vehicles' electricity,
    now held to Eurostat (`UC_CAL_ROADELC`): the model met it by pushing electricity through the charging stations and
    discarding it, 106 PJ in 2023 (`TRAELC_EV` produced and not used: Spain 63 PJ in 2023 for 2.6 into the cars, Italy
    47, Portugal, Croatia), the constraint's marginal +57 MEUR/PJ in Spain. The calibration years are on the statistics;
    the target applies from 2030, like the biofuel targets. On the sixty-sixth the commodity has left the surpluses.

15. **The coke ovens' activity is capped, no longer fixed** (commit c91c869; `datapipe/build/sup.py`, the v5 SUP
    builder's `Builder.csv`). The SUP template's coke-oven table (`~FI_T: FX`) fixes the ovens' activity at the 2010-2015
    values and at a 2030 projection (752 PJ in 31 regions); the v5 builder rewrote the inputs from Eurostat but carried
    those rows untouched, and with the base year 2019 TIMES held the 2015 level through the base period and interpolated
    it to 2030: coke was made to a 2010-era calibration against the 2019-2025 demand and discarded as supply coal. On the
    sixty-fifth BAU: `COACOK` 159 / 174 / 144 PJ produced and not used in 2019 / 2023 / 2025, `SUPCOA` 149 / 135 / 180
    (Poland 131 in 2023, Germany 78), `GASCOG` 44 in 2019; steel's coal 540 PJ above Eurostat in 2019 (item 13). Every
    dated `ACT_BND` row of the table is `LimType UP` now (checked in the three-region DD: no `FX` left on the activity).
    The sixty-sixth cycle ran it from the working tree, before it was committed: `COACOK`'s surplus gone, `SUPCOA` 63 /
    54 / 84, `GASCOG` 10; the BAU's objective 36,943,105 against the sixty-fifth's 37,496,961 (-1.5 %); the gate unmoved
    (348 / 306 / 303 against 347 / 306 / 304). What remains of the coal family in the BAU: `COABRO` 120 / 166 PJ and
    `COALIG` 87 / 99 in 2023 / 2025 produced and not used (Belgium, France, Portugal, Sweden...), `SUPCOA` 54 / 84; none
    of it in the NetZero, which burns no lignite. The bound that forces the mining is not found yet: the fixed activities
    left after 2019 are the electricity trade links (calibration), the year-less `BRF1` rows, and a year-less floor of 702
    on the district-heating heat pumps (`EEHP`) is worth a look.

16. **The sixty-fifth and sixty-sixth cycles (24 Dec 2026).** The sixty-fifth (the buildings' gas, district heat, coal
    and solar thermal heat and transport's gas on their paths; its BAU full solve waited four hours in nic5's queue): BAU
    `JRC_BAU_v5-20261224-002316` 37,496,961, UC slack 629,553, of which the households' coal floor 103 units in 7 regions
    (the stoves retire faster than Eurostat's coal use falls), transport's gas 15 (Estonia, Sweden: CNG, Eurostat's up and
    the model's fleet shrinking), the services' coal 1.8; gate 347 / 306 / 304. Its NetZero (`JRC_NetZero_v5-20261224-070207`)
    was not read: the sixty-sixth superseded it. The sixty-sixth (those three floors dropped: capped only; items 14 and 15
    in the model from the working tree): BAU `JRC_BAU_v5-20261224-074441` 36,943,105 (UC slack 122,706), gate 348 / 306 /
    303 of 532 / 529 / 532; NetZero `JRC_NetZero_v5-20261224-092322` 40,994,054 (111,462), 348 / 301 / 296; the fast case
    347 / 309 / 302. The households' cells within 5 % in 2023 / 2025 went from 103 / 102 (s64) to 120 / 121, the services'
    from 62 / 59 to 85 / 78, transport 36 / 33 to 32 / 37, industry 34 / 29 to 30 / 29 (s59, before the path bands: 158 / 136
    cells in all). The band slack left is small: the services' district heat 6.6 (BE, EE, LU, SK), the services' biomass 5.2
    (ES, FR, SI), Greece's industrial gas 5.0, Estonia's and Greece's electricity sales cap -5.1, Sweden's households' gas
    1.7. Where the gate fails now (BAU, cells above 1 TWh within 5 % by sector, 2023 / 2025): agriculture 37 / 38 of
    49 / 52, services 85 / 78 of 104 / 102, households 120 / 121 of 135 / 137, transport 32 / 37 of 73 / 74, industry 30 /
    29 of 126 / 128. Industry is the port's (item 13: gas -73 TWh, coal -83, heat -39 / -64); transport's bioenergy is
    below Eurostat in 17 countries (-24 TWh; item 17); the rest is a few cells each.

17. **Transport's biofuel as an energy band on the model's path** (commit 6fef138; `MS_FLO`, `flow_bounds`,
    `transport_bio`, `model_base_flows` in `datapipe/build/calibration.py`; the sixty-seventh cycle). On the sixty-sixth,
    transport's bioenergy was 5 of 22 cells within 5 % in 2023 and in 2025: every blend sat at its share floor (0.98 x
    Eurostat's share of the model's own blend output), the bioenergy at 0.84-0.94 x Eurostat in 17 countries (-24 TWh),
    although 2019 is right in 17 of 23. A share of what the model blends cannot hold the energy where the blend output
    differs from Eurostat's denominator (the bunkers' gas oil is in it: the Netherlands' transport oil at 1.02 x Eurostat
    in 2023, its bioenergy at 0.56 x). From 2023 the biofuel is banded like every other carrier: the blenders' total
    biofuel, the certificates of the blending processes (`GREENCERT-FIN` of `BLD*`, PJ; `UC_CAL_TRABIO` and
    `UC_CAL_TRABIOUP` in Corridor_Bands), within 0.97-1.03 x its 2019 value times Eurostat's change; the statistic is
    the gate's own (`transport_bio`: the balances of transport with the bunkers under the bioenergy codes of
    `datapipe.validate`, reproduced to the digit); 22 regions, none where the statistic is below the gate's 1 TWh in a
    banded year (Croatia's and Greece's 2023-2025 bioenergy is a reporting gap); the share bands (`UC_CAL_BIO*`,
    `UC_CAL_BIOUP*`) are 2019's alone. The table lists the banded regions only: the coefficient of a term applies to every
    region of the header, and a region without a bound would read "at most 0". Three experiments as overrides on the
    sixty-sixth's fast case (12 min each on nic6; `scenarios/JRC_BAU_v5_fast_trabio*`) led there:

    | experiment | 2019 | 2023 | 2025 | what it taught |
    |---|--:|--:|--:|---|
    | the sixty-sixth's fast case | 347 | 309 | 302 | |
    | `trabio`: a new constraint by parameters alone | 346 | 301 | 285 | TIMES never activated it (a UC needs the sets `UC_N` and `UC_R_EACH`, which parameter overrides do not write): only the share bands were switched off |
    | `trabio2`: the diesel's share constraints re-used (activated, with slack) | 334 | 320 | 311 | the design works in the calibration years (transport's bioenergy 14 and 16 of 22 cells, the band met without slack); but the re-used constraint has a 2019 equation and TIMES filled the new coefficient series back into it: the petrol certificates counted toward the 2019 diesel floor (13 cells of 2019 bioenergy lost, the diesel's at 0.71-0.92 x Eurostat) |
    | `trabio3`: as `trabio2`, the added terms at 0 in 2019 | 347 | 309 | 307 | the coefficient's year index behaves as a vintage: at 0 in 2019 the whole 2019 blender stock left the 2023 band (Poland's biofuel all in new E85 capacity, 35.8 PJ, none in diesel, 16.6 PJ of slack) |

    In the sheet the terms exist for 2023 and 2025 only; TIMES carries them to every vintage, as for the other bands, and
    no 2019 equation exists (none of the sheet's bands has a 2019 row in the results: checked). So the sheet should give
    the second attempt's calibration years with 2019 intact: about 347 / 320 / 311 on the fast case. Two working notes:
    a constraint added by parameter overrides must re-use one that a workbook activated; and a coefficient series of
    `UC_FLO` is filled backwards into the periods and vintages where it is undefined, so a 0 written for 2019 removes
    the base-year stock from a later band. The sixty-seventh cycle (30 Dec 14:33) carries the band and the corridor
    re-based on the sixty-sixth BAU's 2019 (the anchors moved by at most 2.5 %, in single regions: the sixty-fourth's
    and the sixty-sixth's 2019). To read: the transport bioenergy cells (6 and 5 of 22 before), `UC_CAL_TRABIO`'s slack,
    the biofuel plants built (HVO and BTL where the FAME blend cannot reach the path), the total.
    **The sixty-seventh fast case (30 Dec):** 347 / 318 / 309 (the sixty-sixth's 347 / 309 / 302), the band met
    without slack, transport's bioenergy 14 of 22 cells within 5 % in 2023 (6 before), 2019 intact. The model sat at
    the band's floor: France and Germany at 0.94 x Eurostat (their 2019 ratio, 0.97 and 0.98, times 0.97), just under
    the gate's 0.95. The biofuel band's floor is on the path itself since (BIO_BAND 1.0-1.03, commit e7c2d71): the
    lesson of the 2019 share band (BIO_MARGIN_BY_YEAR) applied here; for the sixty-eighth.

18. **The "non increasing import" constraints are floors** (commit e7c2d71; `UC_Coal_Imp_Growth`,
    `UC_Oil_Imp_Growth`, `drop` in `model/v5/uc_rebase.csv`; the sixty-eighth cycle). The coal family produced and not
    used in the sixty-sixth BAU (item 15: `COABRO` 120 / 166 PJ, `COALIG` 87 / 99 in 2023 / 2025, none in the NetZero)
    is imported, not mined: `IMPCOABRO` and `IMPCOALIG` bring in exactly what is left over (Portugal 50 + 50 PJ, its
    whole import; Belgium 84 + 99; France 36 + 132; 560 PJ in all in 2023), at 2.5-4.6 MEUR/PJ, and nothing bounds the
    import processes. What forces them is `Scen_UC-ELC/UCT1.csv`: "Non increasing Coal Import" and "Non increasing Oil
    Import", `ACT,GROWTH` on `IMPCOA*` and `IMPOIL*`, the terms dated 2017, the right-hand side 0, `LimType LO`: the
    activity of the import processes in a period at least the previous period's. The direction is the description's
    opposite, and the constraints bind in every v5 solve: on the sixty-sixth BAU the coal floor in 13 regions in 2019,
    29 in 2023, 28 in 2025, 31 in 2030 (marginals up to 13 MEUR/PJ), the oil floor in 22 regions in 2023 and 18 in 2030;
    on the NetZero the coal floor in 18-27 regions from 2025 to 2050, the oil floor in 20 in 2023 (marginal up to 6).
    Dropped, like `UC_FORECASTHEAT`: keeping them from 2030 is no option for a NetZero that could not lower its coal
    imports. They are the published model's own, most likely, not an accident of the moved base year: 2017 is not one of
    its milestones (2010, 2012, 2016, 2020, 2025, 2030, 2040, 2050, 2060), but TIMES honours terms dated off the
    milestones, as its accounting constraints dated 2015 and 2006 show (binding in its published results as in the v5
    ones); harmless while imports grew, the floors bite with the 2019 base year and in the NetZero. A correction to
    carry back to the published model (the README's list), with the question of intent: a cap on the growth of imports
    (the descriptions say "non increasing") would be the same constraints with LimType UP. The inventory behind this,
    `docs/data/v5_old_constraints.csv`: the 283 constraints of the DD that are not the v5's own, with their terms'
    years, the rebase rule and where they bind on the sixty-sixth pair (211 bind in the BAU; most are definitional or
    structural, the accounting ones and the CHP backup links). Checked as an experiment on the sixty-seventh fast case
    (`JRC_BAU_v5_fast_noimpgr`: both right-hand sides without floor): the gate unmoved (347 / 317 / 312 against
    347 / 318 / 309, cells at the 1.05 edge only), the objective too; in the fast case the lignite surplus does not
    occur (the full model's finer early periods carry it), so the test of the drop is the sixty-eighth's full solves:
    `COABRO` and `COALIG` must leave the surplus lists, the BAU's objective should fall.

19. **The district-heating heat-only plants floored in 2025 too** (commit 9a3f478; `datapipe/build/elc.py`; the
    sixty-eighth cycle). `datapipe.build.elc` writes `EEHP_DistHeating` (the heat-only plants of Eurostat's district
    heating balances: gas, coal, oil, waste, biomass, geothermal, solar) with the heat output of each year as an
    activity floor, in the template's logic, the template's five rows (2010-2014) carrying 2019-2023. Nothing in 2025:
    on the sixty-sixth BAU the plants' output stood at 710 PJ in 2019 (floor 705), 723 in 2023 (702), 285 in 2025 and
    793 in 2030, against Eurostat's 705, 702 and 717 (2024): a cliff between two calibration years, the heat-only
    boilers dropped in 2025 and back by 2030, with the district-heat bands (RSDHET, COMHET) holding the consumption
    and the services' heat floor taking 6.6 units of slack in Belgium, Estonia, Luxembourg and Slovakia. The rows of
    the last calibration year (the floor and every fuel's share) are now repeated for 2025 on 2024's statistics
    (`write_v5`'s `later`, decision D12): Germany 117.2 PJ, Poland 88.5, the three-region DD checked.

    **The sixty-eighth cycle was infeasible on it (31 Dec).** Its fast case and its BAU ended INFEASIBLE, and the
    NetZero run after them returned UNSUPPORTED (a failed BAU leaves it no base year); the watcher printed the
    sixty-seventh's stale numbers. The plants' stock (PASTI) was sized on the peak of 2019-2023, and Eurostat's 2024
    output is above that peak in nine countries (Spain 2.2 PJ against a stock of 0, Bulgaria +1.9, the Netherlands
    +1.2, Germany +1.1): a floor the stock cannot deliver. Two fast experiments settled it: the floor off, 346 / 317 /
    314; the stock re-based on the peak of 2019-2024 (`elc.py` now takes the later years' statistics into the peak,
    commit 79bbda7), **348 / 321 / 314**, feasible and the best fast case so far. Two lessons: a hard bound goes
    through a fast case before a cycle, as the bands did (the three-region check builds, it does not solve); and the
    diagnose files of a failed run are the previous run's (the verdict line first, always). The other two changes of
    the sixty-eighth (items 17 and 18) were in both experiments: the import floors dropped and the biofuel floor at
    1.0 gave 346 / 317 / 314 with the heat floor off (the sixty-seventh's fast case: 347 / 318 / 309). The sixty-ninth
    carries the three again, the stock fixed, and the IND port's step 1 if its experiment holds.

20. **The IND port's step 1: the branches' heat and the existing units on Eurostat's 2019 fuels** (commit d9ed305;
    `datapipe/build/ind_port.py`; the sixty-ninth cycle). The scope is item 13's and the plan section 49's ("first the
    subsector's total fuel, then its mix"). The existing single-fuel units (66: `I<branch>(PRC|STM)<fuel>00`, process
    heat and steam by fuel, in seven branches' files), whose STOCK `ind.py` scales with the branch's activity keeping the
    template's fuel mix, cannot close the gap alone: a stock burns only what the branch's processes ask for, and the
    total is the gap: on the sixty-seventh BAU's 2019, all regions together, the other industries burn 1,758 PJ against
    Eurostat's 2,459 (the units 1,555), Spain's industry 0.63 x Eurostat's fuel. A mix re-based at a constant total (an
    iterative proportional fit of the units' fuel matrix: the branches keep their heat, the country takes Eurostat's
    mix) takes the cells that were right by accident (Spain's biomass 1.00 to 0.60, Italy's oil 1.03 to 0.79) and gains
    none: tried as a diagnostic, not written. So both ends, per branch group (the other industries, chemicals,
    minerals, non-ferrous metals: the demand processes IOIDEMAND00, ICHDEMAND00, INMDEMAND00, INFDEMAND00) and country:
    the demand process's heat coefficients (IOIPRC, IOIHTH and their like) multiplied by k, so that the heat the
    fuel-burning units deliver is what they would deliver burning Eurostat's fuel (the branch's Eurostat use less what
    its other processes burn: the multi-fuel ones, the machine drives; the negatives at 0), the electric units' heat
    kept; and the units' stocks by carrier to that fuel (one factor for a carrier's units of the group, a 5 % margin;
    the delivered heat equals the demanded to the digit). k within 0.5-2: Eurostat's chemicals gas is largely feedstock
    (Poland's chemicals x 7.8 without the cap) and a branch whose other processes burn more than Eurostat's figure
    would lose its heat altogether (Switzerland's minerals x 0.00); where the cap bites every carrier keeps the
    branch's ratio, the mix right and the total short. EU-wide the other industries' units go from 935 to 1,232 PJ of
    gas, 340 to 452 of oil products, 181 to 278 of biomass (k 1.0-2.0 by country); paper is left to the black-liquor
    loop (section 98), steel to the furnaces' coefficients (section 83), the countries without units as they are. A
    manual step after `ind.py` (as the corridor's re-base), not in the chain. The three-region build checked; the base
    year's feasibility and the gate's industry cells (30 of 126 and 29 of 128 within 5 % in 2023 / 2025 on the
    sixty-sixth) are for the sixty-ninth's fast case: IMPNRGZ (heat short of its demand) and the industry cells are
    what to read first.

    **Its experiment (31 Dec; `JRC_BAU_v5_fast_indport`: the heat coefficients as VDA_FLOP and the stocks as PRC_RESID,
    on the sixty-eighth's model with the heat-only plants' stock fixed): no gain.** Feasible, the objective +3.3 % (the
    branches burn the fuel Eurostat says), and the gate 344 / 320 / 315 against 348 / 321 / 314 for the same model
    without it: the cells flip at the gate's edges both ways (France's bought heat 0.47 to 1.05 gained, Norway's
    electricity 1.04 to 1.06 lost, Italy's coal 1.15 to 0.96 gained, Slovakia's 0.98 to 0.95 lost), because the
    industry's gap is not in the single-fuel units: it is the multi-fuel processes' (steel's coal, the cement kilns,
    the paper machines, the chemicals' feedstock), which keep the template's coefficients, and the countries' totals
    stay short where k meets its cap. So the files are back to `ind.py`'s (commit 4baf733), the builder and its test
    stay, and step 1 is not worth a cycle alone: it belongs in step 2, the multi-fuel processes' coefficients, where
    the gap is. (A first version of the experiment scaled every input of the demand processes, electricity and machine
    drives included: 534 PJ of machine-drive service and 230 PJ of the chemicals' electricity as dummy imports in
    2019, the objective 14.9 m. The experiment is only as good as its generator.)


    **The map of step 2 (31 Dec, the sixty-seventh BAU's 2019, all regions together, PJ).** The residual after the
    units (Eurostat less the model, by branch and carrier): the other industries' gas +567, oil +165, biomass +143,
    coal +53; paper's biomass +555 (the black liquor, section 98) and gas +163; the chemicals' gas +306, coal +78;
    the minerals' gas +71, oil -68; the non-ferrous metals' gas +27; steel's coal -540 (the model burns more than the
    statistic: the blast furnaces' coefficients and the old convention's coke, sections 83, 101, 111), oil -54. It sits
    in few processes. Multi-fuel ones (the fuels a process takes, PJ): the blast furnace IISBLAFUR00 (coal 1,385, oil
    14) and the finishing mills IISFINPRO00 (coal 196, gas 278, oil 59); the chemicals' ICHOTH-NRG (oil 236, gas 83,
    coal 30, biomass 13); the other industries' IOIOTH-NRG (gas 87, biomass 61, oil 60, coal 19); the minerals'
    INMOTH-NRG (coal 59, oil 43), IGHHOLLOW00 (gas 65, oil 25), IGHRECYCL00 (gas 53, oil 16); paper's IPPLOWQUA00
    (gas 15, biomass 4). Single-fuel ones that are not units: the ammonia plants IAMADVPRO00 and IAMSTDPRO00 (gas 134
    and 130: feedstock and fuel), the sinter strand IISSINTER00 (coal 82), the pellets IISPELLET00 (39), the mechanical
    pulp IPPPUPMEC00 (gas 75). Step 2 is the coefficients of these by branch and country on Eurostat's residual, the
    fuels moved between carriers where a process takes several; steel's coal and paper's biomass are convention
    questions first (which coke and which black liquor the statistics count), the rest is calibration.
