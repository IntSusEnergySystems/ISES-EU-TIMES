# Handover: the JRC-EU-TIMES update, 23 Dec 2026 (sessions of 19-23 Dec on the fifty-ninth state)

What this is: the state of the update of JRC-EU-TIMES (the user's goal, 29 Nov 2026: "a fully updated, working
version of jrc-eu-times with up-to-date data, a new base year and all the bugs or gaps solved, ready with the
original scenarios and the possibility to adapt them for policy advice"), how to run it, and what comes next. The
plan is `docs/data/plan.md` (phases 0-3, decisions D1-D12); the detailed notes are `docs/data/phase0.md` and
`docs/data/phase1.md` (sections 1-138); the running log is `docs/data/progress.md` (newest first, section "Now").
The previous handover (12 Dec 2026) ended on the fifty-ninth cycle; this one adds the sixtieth to the sixty-second
(phase1.md section 138).

## 1. Where it stands

| Phase | Status |
|---|---|
| 0: the published model rebuilt from the Veda workbooks (CSV + the xl2times fork) | **gate met** (30 Nov): BAU and NetZero regenerated and solved to the published objectives (-6.4e-9, +5.4e-10) |
| 1: base year 2019, calibration years 2023 and 2025 (D12), demands, prices, 2030-2050 policy | **in progress**: BAU and NetZero (v5) solve; 2019 two thirds of the gate's cells, 2023 and 2025 38-40 % (below), from 30 % and 25 % on the fifty-ninth |
| 2: technologies, potentials, trade and grid, other UCs | to do |
| 3: time resolution and VRES integration | to do (strategy to be decided) |

The updated model is `model/v5/` (an overlay on `model/veda/`, the published workbooks as CSV), built by the Python
builders of `datapipe/build/` (`all.py` runs them in order), read by the xl2times fork (`xl2times/`, branch
`ises-eu-times`) into DD files and solved with TIMES-OS + Gurobi on the CÉCI clusters through the studio
(`./studio.sh`). Milestones (D10, revised by D12): 2019, 2023, 2025, 2030, 2035, 2040, 2045, 2050, 2060; periods
2019-2021, 2022-2024, 2025-2027, then 5 years. `datapipe/build/settings.py` CALIBRATION `{2019: 2019, 2023: 2023,
2025: 2024}` says which statistics' year each calibration milestone is held to.

The last solved cycle is the sixty-second (23 Dec 2026); the sixty-third (23 Dec 13:54) runs with industry's oil,
solids and gas banded on what is consumed and is to be read first:

| | BAU s62 `JRC_BAU_v5-20261223-093037` | NetZero s62 `JRC_NetZero_v5-20261223-103029` | BAU s59 (12 Dec) |
|---|--:|--:|--:|
| objective (MEUR, discounted) | 36,916,323 | 40,996,083 | 37,305,572 |
| UC slack (discounted) | 69,519 | 69,117 | 41 k |
| gate: (country, sector, carrier) cells above 1 TWh within 5 % of Eurostat, 2019 | 348 of 532 | 348 of 532 | 346 of 532 |
| 2023 | 218 of 534 | 209 of 534 | 158 of 533 |
| 2025 (against Eurostat 2024) | 201 of 535 | 198 of 534 | 136 of 540 |

Cells within 5 % by sector on the sixty-second BAU (2019 / 2023 / 2025): agriculture 44 / 37 / 38 of 56 / 49 / 52,
services 85 / 37 / 30 of 113 / 104 / 102, industry 48 / 33 / 28 of 139 / 126 / 128, households 117 / 71 / 72 of
140 / 135 / 137, transport 54 / 35 / 32 of 74 / 73 / 74. The sixty-second is the dashboard's (data/JRC_BAU_v5,
data/JRC_NetZero_v5).

What changed since the fifty-ninth (phase1.md 138): E85 in the petrol biofuel band (transport's bioenergy was 1.2-1.5 x
Eurostat); the corridor's transport oil counting the biofuels blended; the bands of the calibration years on the
model's own path (0.98-1.03 of its 2019 value x Eurostat's change), as user constraints (Corridor_Bands.csv):
INDGAS, TRAFINOIL, INDFINOIL, RSDFINOIL, COMFINOIL both ways, INDFINSOLID capped, RSDBIO and COMBIO on what the
sector's devices burn (their production floor had been met by throwing the fuel away: 382 PJ in 2025); the services'
new appliances at the 2019 stock's intensity (they took 1.2-6.8 x its electricity per unit); the households' and the
services' electricity within 0.95-1.05 x Eurostat; Romania's transit floors at 0.5 x; the corridor's own production
floors at 0 in the calibration years (interpolated by TIMES between 2019 and 2030, they bound under the new caps and
made the sixtieth cycle infeasible). Three cycles to get there: the sixtieth infeasible (the bands as hard bounds),
the sixty-first with 135 units of slack on two oil caps (the corridor's floors), the sixty-second clean of them.

The phase-1 gate (plan.md, D12): 2019 and 2023 within a few % by sector, fuel and country; 2025 against Eurostat's
2024 totals; BAU and NetZero without dummies or penalties. Not met yet: section 4.

## 2. How to run it

Environment: Python in `.venv/` (`.venv/bin/python`); every file on `/sylvain/mount` (never the local SSD); heavy
local jobs only through `scripts/capped.sh` (systemd-run with a memory cap, one at a time; `--mem 8G` for the
three-region xl2times check, `--mem 5-6G` otherwise); the full model (31 regions, ~76 GB for xl2times) only on the
clusters. Cluster etiquette (CÉCI administrators): ssh multiplexed (ControlMaster), a job polled at most every 5-10
minutes, one loop per job (`docs/data/clusters.md`). nic5's home has a 200k-file quota: caches on scratch
(XL2TIMES_CACHE).

- Build the overlay: `.venv/bin/python -m datapipe.build.all [--only a,b] [--skip c]` (order in `all.py`; RSD, COM, IND
  still recalculate their templates with LibreOffice, decision D11: run it under `scripts/capped.sh`).
- Steps that need a solved case (not in `all`): `datapipe.build.calibration --write` (the corridor re-based on a
  solve's 2019), `--annual` (the heat/gas caps and the biofuel band of the calibration years, no solve needed),
  `--milestones <case>` (Corridor_Milestones: industry's gas and solids, transport's oil in 2023/2025, from
  data/<case>'s 2019), `--drop-lo`; `datapipe.build.services_heat` and `datapipe.build.demand` read the last
  regenerated DD (tmp/v5/JRC_BAU/case/output.dd) for their 2019 values.
- Tests: `scripts/capped.sh --mem 6G tests .venv/bin/python -m pytest -q -x tests/` (145 tests, ~4 min).
- Check new sheet layouts through xl2times before a cycle: `scripts/capped.sh --mem 8G check datapipe/veda/build_v5.sh
  JRC_BAU AT,BE,NO` (~8 min), then look for the new parameters in tmp/v5/JRC_BAU_AT_BE_NO/dd/output.dd.
- One cycle (BAU + NetZero regenerated, the fast case, the full solves, NetZero on the BAU's 2019, all read):
  `datapipe/veda/slurm/regen_pair.sh <N>` (~3 h; logs tmp/v5-JRC_{BAU,NetZero}.log, tmp/watch_{fast,netzero}_s<N>.log).
  It wraps `v5_full.sh` (xl2times on nic5, the run folder, the BAU solve), `after_regen.sh` (freezes the BAU case, runs
  the fast case `JRC_BAU_v5_fast25`: 2019, 2023, 2025, ~15 min on nic6) and `netzero_on_bau.sh`. The run folder
  (`datapipe/veda/run_folder.py`) stops a build with a LO above an UP (bound_conflicts.log): read it, fix the sheet.
- Read a solve: `./studio.sh fetch <run>`, `.venv/bin/python -m datapipe.diagnose <scenario>` (dummies, UC slack,
  base-year investments), `datapipe.validate <scenario> --carriers --year <y> --out <csv>` (the gate; 2025 is compared
  with 2024 by default, `--own-years` otherwise), `datapipe.capacity <scenario>` (power capacity against Eurostat).
- Experiments without xl2times: a scenario TOML with `base` and an `overrides.csv` (parameter, indices, value), solved
  as a fast case (`datapipe/veda/fast_debug.sh <scenario>`); UC structure changes need a regeneration.

## 3. What the calibration of 2023 and 2025 consists of (D12, phase1.md sections 124-137)

Each held to Eurostat's value of the milestone's statistics year (2025: 2024), the base year 2019 being the stocks':

- demands: each demand's 2023 and 2025 = its 2019 base x its balance line's change in Eurostat (demand.py, section 124);
- the corridor's heat and gas caps, the biofuel blend both ways (the blenders' floors and the EU biofuel targets from
  2030), the electricity trade bounds (calibration.py, trade.py, extratrade.py; section 126);
- solar and wind generation (0.95-1.05; wind 0.85-1.15 for the weather), the potentials of new wind from 2030 and the
  high-wind class at least what history built (generation.py, powerplants.py; sections 127, 130, 131);
- the existing non-coal power fleet without early retirement through 2025 (retirement.py, section 127);
- road electricity (roadelc.py, 127), the buildings' ambient heat from heat pumps (heatpumps.py, 132, 134), the services'
  heat per floor area (services_heat.py, 135), industry's gas and solids and transport's oil (Corridor_Milestones,
  130, 133, 137), agriculture's fuel shares (agr.py, 137);
- UC rules for the base period (uc_rebase.csv: the old dwelling stock, the wind potentials, the EU biofuel targets ...)
  and the base-year investment bound up to the base period's end, 2021 (run_folder.py, section 128).

## 4. Open items, in order of value

1. **Read the sixty-third cycle** (started 23 Dec 13:54; tmp/watch_{fast,netzero}_s63.log): industry's oil on what
   it burns should lift its cells (1 of 22) or show slack where the idle oil units cannot take it; the UC slack was
   69.5 k on the sixty-second (the services' biomass floor in ES, FR, SI: 5.7 units; industry's gas in EL: 5.5;
   Estonia's services' electricity cap: 1.9). `datapipe.diagnose` lists the slack by constraint and, new, what is
   produced above what is consumed by the flows (INDHFO 1,010 PJ on the sixty-second: the floor met by discarding heavy
   oil). The method for anything odd: an experiment as overrides on a fast case (12 min on nic6: `./studio.sh new
   <name> --base JRC_BAU_v5_fast25 --overrides <csv>`, then `datapipe/veda/fast_debug.sh <name> nic6`; the index orders
   in the DD: UC_RHSRT is region.uc.year.lim, COM_BNDPRD region.year.commodity.timeslice.lim).
2. **2019's industry (48 of 139 cells)** and therefore its 2023/2025: the bands keep a calibration year at its 2019
   ratio, so what is wrong in 2019 stays wrong; the fix is the IND port (decision D11: the template's multi-fuel
   coefficients by subsector on JRC-IDEES 2019, sections 49, 78, 83) or at least its fuel coefficients. Industry's
   cells by carrier in 2019: electricity 18 of 28, gas 5 of 27, coal 5 of 20, oil 6 of 24, biomass 3 of 23.
3. **2019's other dummies** (IMPNRGZ 11.9 k, IMPMATZ 2.4 k, IMPDEMZ 97 k discounted): paper demand in Sweden and
   Croatia (phase1.md section 129), Iceland's and Portugal's clinker, France's coke-oven gas, Latvia's industry heat
   (2023-2025), Switzerland's services heat (needs SFOE data).
4. **The buildings' heat demand against Eurostat's fuels**: the households' district heat 0.61-0.72 x Eurostat in
   Austria, Norway, Belgium, the Netherlands (2023), their gas 0.04 in Finland and 0 in Norway, the services' coal
   0.06 in Germany, solar thermal 0.5-0.65 everywhere (RSDSOL00's output falls while Eurostat's rose 20 %): the stock
   of the 2020-2024 investments (heaters, heat pumps, solar) to be put on history, as D12 asks (the power fleet's
   retirement rule, section 127, is the model).
5. **Energy produced and not used in the calibration years** (diagnose, new sections): SUPCOA 148 PJ (coal and coke
   supplied and not used, 10 regions), RSDCOA 127-185 PJ (the households' coal: a floor met by dumping?), COABRO
   99-141, COACOK 130-160, GASBFG 340 (the steel works' gas, flared: plausible), TRAELC_EV 106 (ES, HR, IT, PT: the
   charging stations run at their capacity's full load). Each is a forced production upstream or a fixed rate to find.
6. **The non-EU countries' statistics**: the UK (DESNZ: `datapipe/desnz.py`, DUKES 1.1 fetched to 2025: flows Domestic,
   Commercial, Industry, Transport by fuel), Norway, Switzerland, Iceland have no Eurostat after 2019 (or none): no
   2023/2025 bands for them, and the gate leaves them out. DUKES as changes since 2019 on Eurostat's 2019 levels
   would give the UK its bands (GCV against Eurostat's NCV cancels in a ratio).
7. **The power sector in the calibration years**: generation by fuel against Eurostat (nrg_bal_peh; mind the SIEC 2020
   codes: lignite is under C0220 there, nuclear N900H) and the 2019 thermal fleet above Eurostat's capacities (coal 184
   against 112 GW, oil 68 against 26; section 127).
8. **Romania's 2025 import floor**: its floors are at 0.5 x since section 138 (was 10.1 units of slack): to confirm on
   the sixty-second.
9. **The households' weather** (weather.py, section 125: built, not in the build's order) once the 2020-2024
   investments are on history.
10. **Switch 2025 to Eurostat's 2025 balance** when published (~Feb 2027): `CALIBRATION[2025] = 2025` in settings.py,
    refresh data/sources/eurostat (datapipe/eurostat.py), rebuild (demand, calibration --annual and --milestones, trade,
    extratrade, generation, roadelc, heatpumps, services_heat, agr), regenerate. JRC-IDEES has no 2024/2025.
11. Then the plan's remaining phase-1 items (driver-based demands D3, prices G1, the 2030-2050 policy H2-H6), and
    phases 2-3.
12. Tooling: xl2times takes ~40 min and ~76 GB for one change; incremental builds per scenario workbook would cut a
    cycle to minutes for SuppXLS-only batches (the user asked; not done).

## 5. Working rules learnt

- Batch several fixes per regeneration; test each (a regression test per failed run); check new sheet layouts on
  three regions first; read the fast case before trusting the full solve.
- A band derived from what a solved case uses can miss what the model would build: the heat-pump floor first counted
  only the stock (section 134). Derive sets from the processes' definitions (names, descriptions, commodities).
- A floor on an aggregate is only real where its members' balances are FX (else it can be dumped).
- Data points at non-milestone years migrate into the period that holds them (UC_RHS* without an option: section 128);
  the base period now spans 2019-2021.
- Freeze a case before the next regeneration overwrites it (case_s<N>, registry repointed; the scripts do it).
- progress.md timestamps from `date`, newest entries first.

## 6. The last results

- The sixty-third cycle (23 Dec 2026, 13:54) is running: industry's oil, solids and gas on consumption. When read:
  tmp/JRC_{BAU,NetZero}_v5_s63_{diagnose.md,gate_<year>.csv}, tmp/fast_debug_s63.log; data/JRC_BAU_v5_s63.
- The sixty-second (23 Dec 2026): results on disk in data/JRC_BAU_v5 and data/JRC_NetZero_v5 (the dashboard's, until
  the sixty-third is fetched over them), data/JRC_BAU_v5_s62, tmp/JRC_{BAU,NetZero}_v5_s62_*, tmp/fast_debug_s62.log;
  run folders tmp/v5/JRC_{BAU,NetZero}/case_s62. The sixty-first likewise (case_s61, data/JRC_BAU_v5_s61).
- The three experiments of 19 Dec (scenarios/x61_*: no electricity bands, no gas caps, no oil caps): data/x61_*,
  tmp/x61_*_{diagnose.md,gate_<year>.csv}.
- The sixtieth cycle failed (infeasible: the bands as hard bounds): its three runs stay in the registry as NOT SOLVED.
- Disk (23 Dec): 92 GB free on /sylvain/mount (it was 975 MB on 19 Dec). The clusters have no job of ours once the
  sixty-third's are done.
