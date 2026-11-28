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
veda-model/*.xlsx                      the workbooks (KanORS-E4SMA/EU_TIMES_Veda2.0 clone; not in git)
   │  datapipe/veda/case_files.py      the workbooks of a case: those of its run file's DD files, plus SysSettings,
   │                                   BY_Trans, the VT_* base-year templates, Sets and the trade links
   │  xl2times (patched, below)        → output.dd, ts.dd, milestonyr.dd
   │  datapipe/veda/run_folder.py      → a run folder: the published run file with these DD files in place of Veda's
   ▼
scripts/dd2parquet.py + datapipe/veda/compare.py   the inputs, compared with the published DD files value by value
```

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
JRC workbooks; once running, 69.5 % of the published parameter values came out the same. The fork (`xl2times/`, not
in git; its changes in `scripts/patches/xl2times/`, applied with `git am`) reproduces what Veda does:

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
| auxiliary ACT_EFF, conditional inserts, EFFX, CUM, blank cells, FLO_SHAR/FLO_BND groups, regional topology | **99.4 %** | **99.3 %** |

JRC_NetZero, the same chain (`regenerate.sh JRC_NetZero`): 99.4 % of its 100,599 published values (AT, BE), with
the same differences as BAU plus 8 UC_ACT terms; its `roadtransport_life_shaping.dd` has no workbook but is empty.

What still differs (BAU, AT, BE; 99,399 published values):

| Item | Records | Why | Matters? |
|---|--:|---|---|
| UC_IRE | 400 | trade links to regions outside the two-region test, and dummy-import terms of a few UCs | no (test artefact) |
| FLO_EMIS | 385 extra, 18 missing | ENV_ACT = 0 written by xl2times, not by Veda | no (zeros) |
| NCAP_START | 52 | CCS and some hydrogen processes start 2025/2100 instead of 2030; not traced yet | a little (CCS from 2030) |
| FLO_BND | 36 extra | bounds on flows not in the topology (commercial retrofits) | no (TIMES ignores them) |
| VDA_FLOP | 29 extra | zero flows of a supply process | no |
| PRC_RESID | 25 extra | end-of-life zeros | no |
| ACT_BND, UC_COMPRD, RCAP_BND, NCAP_DRATE, CAP_BND | 10-20 each | not traced yet | to check |
| Sets: TOP, COM_GMAP | 233, 227 extra | emission outputs whose factor is 0 (ENV_ACT = 0: Veda writes neither), and fuels of base-year rows whose values are all in regions left out of the two-region test | no |

## 4. The full model

The 31 regions need ~30 GB of memory: nic5's hmem partition (`tmp/run_bau_full.sbatch`, also kept at
`nic5:/scratch/ulg/thermlab/squoilin/TIMES/xl2times-runs/`): the fork is copied there (`rsync --exclude .git`), the
workbook list (`case_files.py`) too, and the job writes `xl2times-runs/bau_full/`. The run folder is built locally with
`run_folder.py` (`tmp/xl2times/case_bau_full`) and solved with the studio: `./studio.sh run JRC_BAU_regen --on nic6`
(`scenarios/JRC_BAU_regen.toml`: the published objective as reference).

## 5. The pipeline skeleton

`Snakefile` + `datapipe/config.yaml`: `snakemake -c4 data` rebuilds `data/sources/` (Eurostat datasets through
`datapipe/eurostat.py`; pypsa-wal's downloads linked by `datapipe/pypsa_wal.py` with their versions and URLs from
pypsa-wal's `versions.csv`: JRC-IDEES 2023, technology-data v0.14.0, powerplantmatching 0.8.1, SFOE balances,
ENSPRESO, ERA5 degree days); `snakemake -c1 validate` writes `docs/data/validate_<scenario>.md`
(`datapipe/validate.py`: final energy by sector, the system Sankey's flows into the end-use sectors, against
Eurostat's FC_*_E). Not there yet: DESNZ (the UK after 2019; Eurostat has it to 2019, the base year) and the World
Bank fetcher, which phase 1 needs only for the non-EU regions' GDP.
