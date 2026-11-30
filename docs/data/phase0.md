# Phase 0 — the model rebuilt from its workbooks

Phase 0 of the data plan (`docs/data/plan.md`, section 4) makes the model's inputs reproducible before any of them
changes: the 154 Veda workbooks of JRC-EU-TIMES as text in git, a free tool that turns them into the DD files TIMES
reads, and a gate — **the regenerated BAU must be the published one** (same DD content, same objective). Then every
data update of phases 1-3 is a diff of CSV files plus a rerun of this chain, and nobody needs a Veda licence.

## 1. The chain

```
model/veda/<workbook>/<sheet>.csv      the workbooks as CSV, one file per sheet, _workbook.json per workbook
   │  datapipe/veda/csv2xlsx.py        (back to .xlsx: xl2times reads Excel; checked: the same tables)
   ▼
veda-model/*.xlsx                      the workbooks (submodule: our fork of KanORS-E4SMA/EU_TIMES_Veda2.0)
   │  datapipe/veda/case_files.py      the workbooks of a case: those of its run file's DD files, plus SysSettings,
   │                                   BY_Trans, the VT_* base-year templates, Sets and the trade links
   │  xl2times (patched, below)        → output.dd, ts.dd, milestonyr.dd
   │  datapipe/veda/run_folder.py      → a run folder: the published run file with these DD files in place of Veda's
   ▼
scripts/dd2parquet.py + datapipe/veda/compare.py   the inputs, compared with the published DD files value by value
```

The CSV copy is a faithful source: xl2times on the 154 workbooks rebuilt by `csv2xlsx.py` gives the same DD as on
the original workbooks (AT, BE: every value equal to 9 significant digits; 28 of 161,000 differ beyond the 10th, from
how Excel stored formula results), once `csv2xlsx.py` writes a text starting with "=" (Val_Cond `=2006`) as text
rather than as a formula.

`datapipe/veda/regenerate.sh <case> [AT,BE | all]` runs it all:

```bash
datapipe/veda/regenerate.sh JRC_BAU            # two regions, ~2 min, 3 GB: the quick check after a change
datapipe/veda/regenerate.sh JRC_BAU all        # the 31 regions: ~30 GB, ~20 min; on nic5 (hmem), see section 4
```

The comparison takes each key's effective value (the last one, as GAMS reads the files), upper-case keys, and leaves
out the interpolation options (year 0), which Veda and xl2times write differently but TIMES reads the same way.

## 2. xl2times, and what it had to learn from Veda

[xl2times](https://github.com/etsap-TIMES/xl2times) (ETSAP, MIT licence) reads Veda workbooks; it is tested on the
DemoS models, not on a model of JRC-EU-TIMES's size and age. Run as released (commit 5537def), it stopped on the
JRC workbooks; once running, 69.5 % of the published parameter values came out the same. The fork (`xl2times/`, a
submodule: [squoilin/xl2times](https://github.com/squoilin/xl2times), branch `ises-eu-times`) reproduces what Veda does:

| Veda behaviour | Effect in JRC_BAU (AT, BE) |
|---|---|
| Workbook reading: BookRegions_Map names filled down and compared in upper case; a lone AllRegions column; BOH/EOH in year ranges; `*` comment rows in commodity columns; process sets `.PRE.`, `.DMD.`, `STGTSS`; a cell with only spaces is empty | the model reads at all; IIS costs (a `" "` above the value row) |
| Tag defaults with list values (`~TFM_INS-TS: Region=AT,BE,...`) and region lists in `~TFM_DINS` | data for all listed regions, not the first one |
| `TOP_CHECK` (I, O, A) in transformation tables, for every attribute with a process and a commodity | 9,091 delivery costs, 2,400 flow shares, 3,000 efficiencies not invented |
| UC slack: `<UC>_` / `<UC>-` imported by `IMPDUCZ`, ±1 in every UC's LHS in the start year | 1,396 commodities, 1,762 UC_IRE terms (free: README section 4.1) |
| `~TFM_UPD`/`~TFM_MIG`: a TimeSlice selects records; the record's commodity is whatever column holds it (INPUT: Comm-IN); a missing year is the start year; an EFF update leaves CEFF records alone; a given Year2 is kept | heat pumps' seasonal COP, the HDD scenario's availability factors (900 values), industry inputs (no 9999 placeholders), car efficiencies |
| Val_Cond (`=2006`, `<2010`, `>0.001`) and Attrib_Cond (`-PRC_RESID`, `COM_PROJ` + `>0.001`), the first no longer mistaken for a formula | start years 2006 → 2011, EV sales shares only on new cars, COM_TAXNET on the demands |
| Region columns override AllRegions in the same row | car load factors (PRC_ACTFLO) |
| Tables Veda reads and xl2times did not: `~TFM_UPD-N`, `~COMAGG_R1C2`, `~PRCCOMEMI`, `~TFM_TOPINS` | COM_AGG, industry CO2 factors, topology inserts |
| INPUT/OUTPUT rows with a CommName (base-year templates) are topology | iron and steel processes had no inputs |
| In base-year templates, a row's flows are in the topology of the regions where the row has a value (a row with no value anywhere declares them everywhere) | industry processes had every fuel of every country as an input |
| No base-year process in a region where its EFF is 0 | electricity autoproducers exist only where they produce |
| ACT_EFF 0 on auxiliary flows (Comm-IN-A); no VDA_FLOP of 1 on the primary output; EFFX as FLO_FUNCX; CUM from BOH; end-of-life zero of a zero stock; group defaults of FLO_SHAR, FLO_BND, NCAP_AFAC/AFCS | ambient heat outside heat pumps' efficiency; the rest as written by Veda |
| Default timeslice levels: CHP DAYNITE, heat plants SEASON (xl2times knew only ELE) | 868 CHP and 837 heat plants (full model) ran on annual averages |
| A process whose ACTFLO is given on a default group (CommName DEMO) has that group as PCG | the base-year road vehicles' occupancy was ignored (717 processes) |
| An IRE process in no trade link is an import from IMPEXP (or an export); dummy imports for every declared NRG/MAT commodity; UC slack commodities declared in every region | ambient and ground heat for heat pumps (MINRENAHT, MINRENGHT) had no supply |
| Sets given as attributes are written (PRC_FOFF; END as PRC_NOFF from the year after to EOH); year ranges keep the labels BOH and EOH (year 0 would be an interpolation option); FLO_CUM from BOH to EOH | new nuclear units closed after their END year; the gas-network dummy imports off; no shale gas (FLO_CUM 0) |
| Wildcards on outputs see emission outputs, including those inserted by an earlier scenario (Scen_EmisCO2 → ZIETASSUMPTIONS: START 2030 for `*SCO2N` producers) | CCS plants from 2030, not 2025 |
| The UC topology check knows the trade links' flows | the base-year trade calibration UCs (UCE_Base-Imp/Exp-Calib) had no terms on the links |
| The ACTFLO group is the PCG only where the ACTFLO has a value; a base-year INPUT/OUTPUT of 0 is no flow unless it overrides another value | road vehicles by region; coke ovens without their zero inputs |
| A pattern of exclusions only (`-BIOETHA, -BIOEMHV` in Pset_CO) selects every item but those, flow or not | NetZero's efficiency target counted the exports |
| Fuel-based emissions (VDA_EMCB) make the fuels' consumers emit, for the UC topology check | the 2030 non-ETS CO2 cap counted the international bunkers (its −1 × TRA_Bunk TRACO2N term was dropped): a second cause of infeasibility |
| A lone limit type in a tag is the limit type (`~FI_T: FX`); a year after a tilde in a tag (`~UC_T: UC_COMPRD~2011`) fills only rows without their own Year | coke ovens' activity fixed, not capped; the industry gas-share UCs' 2025 coefficients |
| A trade scenario may set data of any trade workbook's objects, and a module's workbooks apply in their order whatever the table types (ScenTrade_02's `~TFM_DINS-AT` after ScenTrade_01's `~TFM_INS`) | **the regenerated BAU was infeasible**: electricity lines fixed to a positive capacity in 2010 and to 0 in 2015 (ScenTrade_01's values, which ScenTrade_02 replaces) |
| Attrib_Cond looks at the records of the whole case in the row's region: data tables, DINS and the unconditional inserts of every scenario, also later ones; a base-year or SubRES transformation file reaches only its own module's processes (BY_Trans's `E*`) | **a third cause of infeasibility**: Norway's gas CHPs got RCAP_BND FX 0 to 2020 (a no-retirement rule for processes without CAP_BND, which a later scenario gives them) against a fixed 2018 capacity below their residual one; and 150 PRC_CAPACT of new power plants, when BY_Trans's `E*` counted for them |
| UC slack commodities are their own commodity groups (in COM_GRP, as in Veda's base.dd) | 50 domain violations in TIMES-OS |
| A condition on the attribute the row itself sets does not see its own workbook's inserts of it; one on another attribute does | the nuclear units' 2010 NCAP_COST, FIXOM and VAROM (189 units: their "-NCAP_COST" rows sit beside unconditional rows of 2020-2050), while Power_from_JRC-IDEES-2015's retirements still follow its own CAP_BND |
| Attrib_Cond and Val_Cond select processes only: a row of commodities keeps them all | REN_Accounting's COM_TAXNET (COM_PROJ >0.001) on every demand of its Cset, as published (129 demands projected at 0) |
| COST is ACT_COST outside imports, exports and mining | H2TOBRF's ACT_COST (31 regions) |
| CEFF~MATI is the efficiency of the default group `<process>_MATI` (a user group in Other_Indexes, as CG_ETHA, is not) | **the cement finishing process was unused**: its efficiency sat on its output ICM, and the cement demand went to the dummy imports (5.3 M of the objective) |
| Wildcards on outputs see the emission outputs that transformation tables insert by pattern (Scen_EmisCO2's ELCSCO2N for `EU*,PU*,CO*` with `*CCS*` descriptions), not those of a zero emission factor | ZIETASSUMPTIONS' START 2030 and the 0.12 discount rate of CCS power plants (they came at 2025 and 0.09), and the industrial gas CHPs at 2015, not 2030 |
| A CEFF update leaves the EFF (activity efficiency) records alone, as an EFF update leaves the CEFF ones | the base-year ground heat pumps keep their EFF of 3 (Scen_UC_RSD-COM's COP_HP factors are for the new heat pumps' CEFF) |
| A flow of a data table whose emission factors are all 0 is no flow (no topology, no FLO_EMIS); zeros inserted by transformation tables stay | CHPINDCSGAS15's INDSCO2N of 0 made it a `*SCO2N` producer (START 2030 instead of 2015); 450 extra zero emission factors and 225 extra topology records (AT, BE, NO) |
| RPT_OPT's Other_Indexes `NCAP~1` is the item and the option | the 11 run-file switches (Cost_NPV reported again) |
| A base-year or SubRES transformation file's Attrib_Cond sees the base-year and SubRES data only | BY_Trans's CUM 0 of the reserves without COST reaches Norway's MINOILRSV2, which only a scenario prices (the regenerated BAU drew on it) |
| Wildcards on inputs and outputs see the trade links' flows, on the link's side (an export's input in its origin, an import's output in its destination); patterns of exclusions only mark no side | NetZero's UCE_LimitAll_EE32_5 counts the French nuclear export links (28 terms) |
| In any data table, a row whose INPUT/OUTPUT values in a region are all 0 has no flow there (no topology, no data), whatever else the row holds (AF, costs); a 0 in one region of a row with a value for all regions keeps the flow and its 0 | 385 extra input flows in the full BAU: non-energy use (NEUDEMAND00) and navigation fuels, coke ovens' inputs where 0, SubRES_10's INDCOK of the cement kiln ICMDRYPRD01 and INDGAS of the arc furnace IISELAFUR01; Scen_EmisCO2's ETS factors (Pset_CI) and the 0.12 industry discount rate (Pset_CI `IND*`) followed them |
| A SubRES process made unavailable by its `~TFM_AVA` loses that module's flows, also where the process exists in the base year | ICLSTDPRO01 kept SubRES_10's ICLHTH → SYNH2CT flows (without data) |
| Pset_CI is matched in the row's region: a process keeps a transformation row only where it has such an input there | ZIETASSUMPTIONS_DRATE's 0.12 on 33 industry processes without IND* input in that country; emission factors on fuels not used there |
| A single stock's end-of-life zero only where a lifetime is given (no default lifetime) | the tertiary fuel techs COM*00 and RSDHET00 lost their stock in 2040: NetZero +0.5 % (salvage value -6 %), BAU +1.4e-4 |

One bug of xl2times's case selection was ours: `case_files.py` dropped the DD names ending in "ts" (meant for the
timeslice file), so `newhouses_and_retrofits` was missing.

## 3. Where it stands

Two regions (AT, BE), JRC_BAU, after each step: values the same as published, of the published ones.

| Step | Parameters | Sets |
|---|--:|--:|
| xl2times as released (full model, 31 regions) | 69.5 % | 60.4 % |
| reading fixes, process sets | 88.2 % | 86.8 % |
| TOP_CHECK, UC slack, region lists, update timeslices | 89.6 % | 95.4 % |
| PRCCOMEMI, COMAGG, TOPINS, the missing retrofit workbook | 93.9 % | 96.0 % |
| effective commodity in updates, Val_Cond, AllRegions override | 94.0 % | 96.0 % |
| topology from INPUT/OUTPUT rows | 96.5 % | 99.3 % |
| Year2 kept, Attrib_Cond | 98.4 % | 99.3 % |
| auxiliary ACT_EFF, conditional inserts, EFFX, CUM, blank cells, FLO_SHAR/FLO_BND groups, regional topology | 99.4 % | 99.3 % |
| timeslice levels, PCG of vehicles, IRE imports, OFF sets, FLO_CUM, emission outputs in wildcards | **99.5 %** | **99.4 %** |

The full model (31 regions, BAU), with every patch including UC terms on trade links (patch 10): **99.9 % of the
1,526,163 published parameter values the same** (1,523,945; 705 different, 1,513 missing, of which FLO_EMIS 279 and
ACT_CUM 249), 99.4 % of the 772,828 set records. The two-region test does not show trade between other regions, so
the full run found what it could not: the UC_IRE terms on the electricity and gas links (base-year trade
calibration), the dummy imports of unused commodities, the ambient-heat supply.

JRC_NetZero, the same chain (`regenerate.sh JRC_NetZero`): 99.4 % of its 100,599 published values (AT, BE), with
the same differences as BAU plus 8 UC_ACT terms; its `roadtransport_life_shaping.dd` has no workbook but is empty.

What still differs (BAU, AT, BE; 99,399 published values):

| Item | Records | Why | Matters? |
|---|--:|---|---|
| UC_IRE | 400 | trade links to regions outside the two-region test, and dummy-import terms of a few UCs | no (test artefact) |
| FLO_EMIS | 385 extra, 18 missing | ENV_ACT = 0 written by xl2times, not by Veda | no (zeros) |
| NCAP_START, NCAP_DRATE | 10, 6 | a few processes of scenario-inserted data not traced yet | a little |
| FLO_BND | 36 extra | bounds on flows not in the topology (commercial retrofits) | no (TIMES ignores them) |
| VDA_FLOP | 29 extra | zero flows of a supply process | no |
| PRC_RESID | 25 extra | end-of-life zeros | no |
| ACT_BND, UC_COMPRD, RCAP_BND, CAP_BND | 10-20 each | coke-oven bounds FX vs UP, a few industry UC coefficients 0, retirement years of a few power plants, trade-line bounds 0: not traced yet | to check |
| Sets: TOP, COM_GMAP | 233, 227 extra | emission outputs whose factor is 0 (ENV_ACT = 0: Veda writes neither), and fuels of base-year rows whose values are all in regions left out of the two-region test | no |

### The objective, and an infeasibility found on the way

The first full regeneration (99.9 % of the values) was **infeasible** — Gurobi's presolve found it in a second. The
pre-run checks of the studio found nothing (they look for missing data, not contradictions); the two-region model
solved (HiGHS, locally: `scenarios/JRC_BAU_regen_AT_BE.toml`), so the contradiction was in data outside AT and BE;
Gurobi's IIS (`ResultFile=*.ilp`) did not finish in two hours on 6.7 million rows. Looking at which bounds the
regeneration made *tighter* than published (rather than all differences) gave it: 116 capacity bounds of electricity
lines fixed to 0 in 2015-2020 after a positive fixed capacity in 2010, because xl2times applied ScenTrade_01 after
ScenTrade_02 (one module, and `~TFM_INS` records were appended after `~TFM_DINS` ones). The studio's check C11 now
looks for such cases. The model was still infeasible: the 2030 non-ETS CO2 cap lacked its bunker term (above), so
the international bunkers' emissions counted against national targets, which the UC slack (2010 only) cannot cover.

It was still infeasible after that. `scripts/feasrelax.py` finds such conflicts directly: TIMES-OS writes the model's
matrix with TIMES's names (`TIMES.py run <case> --no-solve --jacobian`, a GDX), and Gurobi's feasibility relaxation
of it (a slack on every row and bound, their sum minimised, barrier without crossover) lists the rows and bounds that
must give way (`datapipe/veda/slurm/diag_feasrelax_nic6.sbatch`, 15 minutes on nic6). Total violation 0.458: the
Norwegian gas CHPs' capacity fixed at 0.271 in 2018 against a residual capacity of 0.5 that RCAP_BND FX 0 keeps
until 2020, i.e. the Attrib_Cond rule above.

With that rule (patch 18) the regenerated BAU **solved** (nic6, 745 s): 39,568,541, 15.8 % below the published
47,007,790. The results, compared with the published run's by cost and process (`data/JRC_BAU_regen_p19`, the
studio's `fetch`), pointed at the rest: 5.3 M of dummy imports of cement (ICM: the CEFF~MATI rule above), and twice
the published export revenue of synthetic gasoline (EXPOILGSL, from the methanol route S_CCUS_EMISMEOH_H2_LOWAF fed
by captured CO2), because CCS power plants came five years early with a lower discount rate (the emission-output
rule above). Neither showed in the parameter comparison as missing values: the first was an index (ACT_EFF on ICM
instead of ICMFINPRO01_MATI), the second a few values (NCAP_START, NCAP_DRATE) among 1.5 million.

With patches 20-25 the regenerated BAU had no different parameter value left, yet solved to 36.80 M: every
region at 0.78 of its published objective, while the undiscounted costs by type matched within 1 %. The factor is
1.05^-5: the costs were discounted to 2010, not 2015. `run_folder.py` had put `output.dd` at the run file's first
`$BATINCLUDE`, the timeslices', which TIMES reads before its declarations (`initsys.mod`, `initmty.mod`) reset
what was read before them, G_DYEAR among it. The DD files now go where the reference reads its own (test in
`tests/test_datapipe.py`).

Each failure gets a regression test (`xl2times/tests/test_transforms.py` for the fork's rules: Attrib_Cond's scope,
the UC slack groups, the own-workbook rule, commodity conditions, COST, CEFF groups, emission outputs in wildcards;
the studio's check C11 for capacity bounds that drop within a lifetime).

### Patch 29 (zero-valued inputs, TFM_AVA flows) and NetZero

With patch 29 the regenerated NetZero's topology is the published one exactly, and every parameter value present in
both is the same. It solves to 54,844,824 (+4.9e-3; patch 28: 54,553,655, -4.0e-4): the investment, activity, fixed
and flow costs are within 0.2 % of the published (patch 28: up to 9 % off), the whole gap is the salvage value
(-273,164 of 4.35 M, -6.3 %: fewer late investments in PV, hydro, new dwellings, electric cars). Checked and ruled
out: the 1,326 extra non-zero emission factors (all on flows outside the topology, or particulate matter on
activity), the extra regions of UC_LIM_P2X and UC_INTERCONN_INV_EU (no terms there in either model), the gas storages'
extra PRE mapping and NEUDEMAND00's timeslice level (both already in patch 28), elastic demands (not active: no base
prices, no TIMESED), the methanol processes' VDA_FLOP of 1 on their primary output (Veda writes it when the PrimaryCG
is given in mixed case, e.g. "SYNMtaH"; redundant in TIMES). Remaining suspect: the 33 extra NCAP_DRATE of 0.12 on
industry processes (ZIETASSUMPTIONS_DRATE's Pset_CI `IND*`), and the run itself (to be compared with BAU, patch 29).

### Patches 30 and 31: the BAU gate met

Patch 30 (Pset_CI by region) left both objectives as they were (the discount rates were on base-year processes that do
not invest). Patch 31 (end-of-life zeros only with a lifetime) closed BAU's gap: **47,007,789.776 against
47,007,790.077 published, -6.4e-9** (nic6, Gurobi 13, barrier with BarHomogeneous=1: the scenario's plain barrier
stalls at 0.3 % on this model, as it did on patch 30's). NetZero with patch 31: 54,839,997.5 (+4.85e-3), still all
in the salvage value.

### NetZero: the period ends (run folder)

The published NetZero DD re-solved with today's TIMES-OS (nic6) gives 54,575,413.0994181, the published objective
exactly: the solver chain is not the cause. The salvage values of identical investments (new dwellings: same VAR_NCAP,
same Cost_Inv) were about 5 % lower, the signature of one more year of discounting, and the last period's discount
weight (Time_NPV of 2060) was 1.180 against 1.097. Veda writes the period ends `E` of the definition it generates: in
the published BAU (2060 -> 2066) but none in NetZero, which has periods of its own (2010, 2011, 2016, ..., 2060); TIMES
recomputes every period end from the milestones except the last, which it keeps when it is given (within 15 years of
milestone + 15), and computes otherwise (2065 for NetZero). xl2times writes SysSettings' active definition for every
case, so the regenerated NetZero ran on its own milestones with BAU's E(2060) = 2066: a horizon one year longer.
`datapipe/veda/run_folder.py` now empties E when its years are not the run's milestones (test
`test_run_folder_empties_period_ends_of_other_periods`); BAU, whose E matches, is unchanged. **NetZero: 54,575,413.129
against 54,575,413.099 published, +5.4e-10** (nic6, BarHomogeneous=1, 961 s). With BAU's -6.4e-9, the phase-0 gate
is met for both cases: the open chain (workbooks as CSV, the xl2times fork, TIMES-OS) rebuilds the published model.

## 4. The full model

The 31 regions need ~75-100 GB of memory (nic5 jobs ask 150 GB) and 35 minutes with the patches (30 GB before: the update queries copy the
data table per module; worth optimising): nic6 with 56 cores × 1.9 GB (faster; check its free cores first) or nic5's batch partition with 100 GB (the hmem queue can take hours). The batch scripts are in `datapipe/veda/slurm/` (the clusters' scratches are separate: copy the fork, `veda-model/` and the workbook lists to the one used); `datapipe/veda/slurm/after_full.sh` waits for the job, fetches the DD files, builds the run folder, submits the solve and compares (`tmp/run_bau_full.sbatch`, also kept at
`nic5:/scratch/ulg/thermlab/squoilin/TIMES/xl2times-runs/`): the fork is copied there (`rsync --exclude .git`), the
workbook list (`case_files.py`) too, and the job writes `xl2times-runs/bau_full/`. The run folder is built locally with
`run_folder.py` (`tmp/regen/JRC_BAU/JRC_BAU_regen`, the layout of `regenerate.sh`) and solved with the studio: `./studio.sh run JRC_BAU_regen --on nic6`
(`scenarios/JRC_BAU_regen.toml`: the published objective as reference).

## 5. The pipeline skeleton

`Snakefile` + `datapipe/config.yaml`: `snakemake -c4 data` rebuilds `data/sources/` (Eurostat datasets through
`datapipe/eurostat.py`; pypsa-wal's downloads linked by `datapipe/pypsa_wal.py` with their versions and URLs from
pypsa-wal's `versions.csv`: JRC-IDEES 2023, technology-data v0.14.0, powerplantmatching 0.8.1, SFOE balances,
ENSPRESO, ERA5 degree days); `snakemake -c1 validate` writes `docs/data/validate_<scenario>.md`
(`datapipe/validate.py`: final energy by sector, the system Sankey's flows into the end-use sectors, against
Eurostat's FC_*_E). Also fetched: DESNZ's DUKES 1.1, the UK's aggregate balance 1998 onwards (`datapipe/desnz.py`:
the spreadsheet found on its chapter page by name, as its address changes with each edition; Eurostat stops the UK
in 2019), and World Bank GDP and population of the 37 regions (`datapipe/worldbank.py`, API v2, no key). The whole
`data` target reruns through Snakemake (`snakemake -c2 data --forceall`, from the raw caches in `data/raw/`).
