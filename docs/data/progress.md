# Phase 0 progress log (autonomous run)

The working log of phase 0 (`docs/data/plan.md`, notes in `docs/data/phase0.md`): what the goal is, where it
stands, what runs right now and what comes next. Read this first when resuming (after a pause, a usage limit or a
wake-up): it is kept current after every step.

## Overall goal (the user, 29 Nov 2026)

A fully updated, working JRC-EU-TIMES: up-to-date data, a new base year (2019, decision D1), the known bugs and
gaps solved (corrections C1-C10 of the README become data fixes), and the tool ready with the original scenarios
and the possibility to adapt them for policy advice (the studio: scenarios, overrides, checks, runs, dashboard).
The route is the plan's phases (`docs/data/plan.md` section 4):

| Phase | Content | Done when | Status |
|---|---|---|---|
| 0 | workbooks as text, xl2times regenerates the published model, pipeline skeleton, validation | regenerated BAU and NetZero = published DD content and objective; `snakemake data` from nothing | **gate met** 30 Nov: BAU −6.4e-9, NetZero +5.4e-10 (below) |
| 1 (`docs/data/phase1.md`) | base year 2019 (B1-B8), milestones 2023 (detailed) and 2025 (on 2024's totals) calibrated (D12), driver-based demands (C1-C3), prices (G1), 2030/2040/2050 policy (H2, H3, H5, H6) → scenarios v5 BAU and NetZero | 2019 and 2023 within a few % of statistics by sector, fuel, country, 2025 against 2024's totals (D12); checks clean; solved without dummies or penalties | started: template anatomy; SUP builder reproduces the template (1 template bug found) |
| 2 | technologies (D1-D9), potentials (E1-E5), trade and grid (G3, G4), transport standards (H4), other UCs (H7) | each change run and explained | to do |
| 3 | time resolution and VRES integration (F1-F3) | strategy to be decided | to do |

## Phase 0 gate

The model rebuilt from the Veda workbooks (`model/veda/`, xl2times fork `ises-eu-times`) must be the published one:

| Case | Published objective (TIMES-OS + Gurobi) | Regenerated | Status |
|---|--:|--:|---|
| JRC_BAU | 47,007,790.077 | 47,007,789.776 (patch 31, −6.4e-9) | **met** (30 Nov) |
| JRC_NetZero | 54,575,413.099 | 54,575,413.129 (patch 31 + run folder's period ends, +5.4e-10) | **met** (30 Nov) |

Done when both regenerated cases solve to their published objective within solver tolerance (rel. diff. < 1e-6, as
`studio verify` reports), and the remaining DD differences are explained in `docs/data/phase0.md`.

## How a full check runs

0. Base-year fixes first, fast (phase1.md section 71): `./studio.sh check JRC_BAU_v5_fast --only C02,C03` (seconds),
   then `datapipe/veda/fast_debug.sh [scenario] [backend]` in the background (the v5 case cut to 2019-2020: solve,
   fetch, diagnose, the gate's 2019 table); a fix is tried as overrides on a scenario derived from
   JRC_BAU_v5_fast before it goes into the templates, and fixes are batched into one regeneration and full solve.
1. Fork changes: `xl2times/` (branch `ises-eu-times`), a regression test per failure (`xl2times/tests`), commit,
   `git push origin ises-eu-times`, then `rsync -a --delete --exclude .git --exclude __pycache__ xl2times/
   nic5:/scratch/ulg/thermlab/squoilin/TIMES/xl2times/`.
2. Quick check: `datapipe/veda/regenerate.sh JRC_BAU AT,BE,NO` (~12 min locally) → `tmp/regen/JRC_BAU_AT_BE_NO/compare_params.csv`.
3. Full runs: `ssh nic5 'cd /scratch/ulg/thermlab/squoilin/TIMES && sbatch xl2times-runs/run_{bau,nz}_full.sbatch'`
   (~36 min, nic5 batch; nic6 first if it has 56 free cores), then
   `datapipe/veda/slurm/after_full.sh <case> <job> <bau_full|nz_full> solve nic5` in the background: fetch the DD,
   build the run folder, submit the solve on nic6 (`./studio.sh run <case>_regen --on nic6`), compare the inputs.
4. Solve result: `./studio.sh status <run>`; `./studio.sh fetch <run> --as <name>` then compare costs with the
   published run (`data/JRC_BAU/results.parquet`: Cost_* by process) to find what moves the objective.

Wake-up: a session cron (every ~30 min) re-reads this file and resumes; every long command runs in the background
or under `timeout`.

## Now

- **31 Dec 2026 06:51: the sixty-ninth fast case read** (`JRC_BAU_v5_fast25-20261231-0617xx`): **348 / 321 / 314**
  (s67: 347 / 318 / 309), the objective 8,276,052, the band slack the same small items. All three of the batch hold:
  `COABRO` and `COALIG` have left the surplus lists (the import floors dropped; left: SUPCOA 112 / 99 PJ, GASBFG 165 /
  160, the steel works' gases); the heat-only plants deliver 708 / 714 / 717 PJ in 2019 / 2023 / 2025 (285 in 2025
  before); transport's bioenergy is within 5 % in 17 of 22 cells in 2023 (6 before the band, 14 with it at 0.97; France
  and Germany at 0.97). The BAU full solve `JRC_BAU_v5-20261231-061706` runs on nic5 since 06:17 (the queue is long:
  the sixty-seventh's NetZero, submitted 30 Dec 22:45, was still waiting at 06:50), NetZero after it, both read by the
  watcher (tmp/watch_netzero_s69.log).
- **31 Dec 2026 05:36: the sixty-ninth regeneration started** (`regen_pair.sh 69`): the sixty-eighth's batch again with the
  heat-only plants' stock fixed (the import floors dropped, the biofuel band's floor on the path, the heat-only plants
  floored in 2025; the fast case with the fix: 348 / 321 / 314). The IND port's step 1 is NOT in it: its experiment
  (`JRC_BAU_v5_fast_indport`) solved at +3.3 % with no gate gain (344 / 320 / 315): the industry's gap is the
  multi-fuel processes' (phase1.md section 138 item 20); the branch files are back to ind.py's (4baf733). To read:
  tmp/watch_{fast,netzero}_s69.log (the verdict lines first); `COABRO`/`COALIG` gone from the surplus lists, the
  heat-only plants' output in 2025, France's and Germany's transport bioenergy, the gate.
- **31 Dec 2026 05:05: the sixty-eighth cycle failed, the cause fixed.** Its fast case and BAU were INFEASIBLE and the
  NetZero after them UNSUPPORTED (no base year from the failed BAU); the watcher printed the sixty-seventh's numbers
  (the diagnose files of a failed run are the previous run's). Cause: the heat-only plants' 2025 floor against a stock
  sized on 2019-2023 (Eurostat's 2024 above the peak in nine countries). Fixed in `datapipe.build.elc` (the peak over
  2019-2024; commit 79bbda7): the fast case with the floor off 346 / 317 / 314, with the stock re-based 348 / 321 / 314.
  The sixty-ninth carries the sixty-eighth's batch again, with the IND port's step 1 if its experiment
  (`JRC_BAU_v5_fast_indport`: the heat coefficients and the stocks as overrides) holds.
- **31 Dec 2026 00:15: the IND port's step 1 built** (phase1.md section 138 item 20; commit d9ed305; for the sixty-ninth
  cycle): `datapipe.build.ind_port` sets, per branch group and country, the demand process's heat coefficients (k,
  0.5-2) and the existing single-fuel units' stocks so that the units burn Eurostat's 2019 fuel (the other industries'
  units: gas 935 to 1,232 PJ EU-wide). Found on the way: a stock alone cannot close the gap (the total is the gap:
  Spain's industry at 0.63 x), and a mix re-based at a constant total loses the cells right by accident. 154 tests,
  the three-region build checked (under the 8 GB cap; 7 GB is OOM-killed in xl2times since the evening). Untested on a
  solve: the sixty-ninth's fast case tells (IMPNRGZ, the industry cells).
- **30 Dec 2026 23:32: the sixty-eighth regeneration started** (`regen_pair.sh 68`): the "non increasing import"
  constraints dropped (item 18), transport's biofuel band with its floor on the path (item 17), the district-heating
  heat-only plants floored in 2025 (item 19). To read: tmp/watch_{fast,netzero}_s68.log; `COABRO` and `COALIG` gone from
  the surplus lists and the objective lower (the sixty-seventh BAU's: 36,923,834), transport's bioenergy cells (France,
  Germany), the heat-only plants' output in 2025 (285 PJ on the sixty-sixth), the services' heat slack; the gate
  (s67 BAU: 349 / 317 / 314).
- **30 Dec 2026 22:40: the sixty-seventh BAU solved**: `JRC_BAU_v5-20261230-151434` 36,923,834 (UC slack 122,675, the
  same small items, none on the biofuel band), gate 349 / 317 / 314 (s66: 348 / 306 / 303); its fast case 347 / 318 /
  309. The BAU waited 7 h in nic5's queue. The NetZero `JRC_NetZero_v5-20261230-224532` submitted 22:45, read by its
  watcher. Results: data/JRC_BAU_v5 (s67), data/JRC_BAU_v5_s67, tmp/*_s67_*.
- **30 Dec 2026 19:15: a third item for the sixty-eighth: the district-heating heat-only plants floored in 2025**
  (phase1.md section 138 item 19; commit 9a3f478): `datapipe.build.elc` wrote the floors for 2019-2023 only (the
  template's five rows); the plants' output fell from 723 PJ in 2023 to 285 in 2025 against Eurostat's 717 (2024),
  back to 793 in 2030. The 2023 rows repeated for 2025 on 2024's statistics; 153 tests; the three-region check under
  the 8 GB cap (the 7 GB one was OOM-killed in xl2times this time: the check needs the full 8). The sixty-eighth's
  batch is complete: the import floors dropped (item 18), the biofuel band's floor on the path (item 17), this.
- **30 Dec 2026 18:50: the "non increasing import" constraints are floors: dropped** (phase1.md section 138 item 18;
  commit e7c2d71): `UC_Coal_Imp_Growth` and `UC_Oil_Imp_Growth` (Scen_UC-ELC/UCT1, terms dated 2017, LimType LO) keep
  the coal and oil imports of a period at least the previous one's; binding in every v5 solve (the coal floor in 29
  regions in 2023 on the sixty-sixth BAU: 560 PJ of lignite imported and not used; 18-27 regions on the NetZero to
  2050). The fast case without them (`JRC_BAU_v5_fast_noimpgr`): gate 347 / 317 / 312 against 347 / 318 / 309. The
  batch for the sixty-eighth is ready (also: the biofuel band's floor on the path itself, BIO_BAND 1.0-1.03, after
  France and Germany sat at 0.94). Most likely the published model's own (TIMES honours terms dated off its
  milestones, as its accounting constraints dated 2015 show): a correction for the published model, with the question
  of intent (a cap on the growth of imports would be the same with LimType UP). Inventory of the 283 old constraints:
  docs/data/v5_old_constraints.csv.
- **30 Dec 2026 15:50: the sixty-seventh fast case read** (`JRC_BAU_v5_fast25-20261230-151614`): gate 347 / 318 / 309
  (s66: 347 / 309 / 302), the biofuel band met without slack, transport's bioenergy 14 of 22 cells in 2023 (6 before),
  2019 intact. The BAU full solve `JRC_BAU_v5-20261230-151434` has been pending in nic5's queue since 15:29 (as the
  sixty-fifth's); NetZero follows, read by the watcher (tmp/watch_netzero_s67.log).
- **30 Dec 2026 14:33: the sixty-seventh regeneration started** (`regen_pair.sh 67`): transport's biofuel as an energy
  band on the model's path (UC_CAL_TRABIO / UC_CAL_TRABIOUP: the blenders' certificates within 0.97-1.03 x its 2019
  value x Eurostat's change, 22 regions), the share bands 2019's alone, the corridor re-based on the sixty-sixth BAU's
  2019. To read: tmp/watch_{fast,netzero}_s67.log; the transport bioenergy cells (6 and 5 of 22 before; with the band
  live on the fast case: 14 and 16), `UC_CAL_TRABIO`'s slack, the biofuel plants built (HVO and BTL where FAME cannot
  reach the path), the gate (s66: 348 / 306 / 303; the fast case 347 / 309 / 302, about 347 / 320 / 311 expected).
- **30 Dec 2026 14:05: the biofuel band settled by three fast experiments** (`JRC_BAU_v5_fast_trabio`, `-2`, `-3`;
  phase1.md section 138 item 17): a constraint added by parameter overrides alone is never activated (TIMES needs its
  sets UC_N and UC_R_EACH: 346 / 301 / 285); re-using the diesel's share constraints (activated, with slack) gave 320 /
  311 in the calibration years but lost 13 cells of 2019 (TIMES filled the new coefficient series back into the re-used
  constraint's 2019 equation); the added terms at 0 in 2019 kept 2019 but emptied the band (the year index of UC_FLO
  behaves as a vintage: the 2019 blender stock left it). The sheet has neither problem: no 2019 equation, every
  vintage. Built, tested (152), checked on three regions (6fef138); the corridor re-based on the sixty-sixth's 2019
  (anchors moved at most 2.5 %, in single regions).
- **30 Dec 2026 13:31: the fast experiment `JRC_BAU_v5_fast_trabio` launched** (nic6, overrides on the sixty-sixth's
  fast case; tmp/fast_trabio.log): transport's biofuel as an energy band on the model's path (the blenders'
  `GREENCERT-FIN` within 0.97-1.03 x its 2019 value x Eurostat's change, 22 regions, 2023 and 2025), the share bands
  `UC_CAL_BIO*`/`BIOUP*` switched off there. Why: the share of the model's own blend output cannot hold the bioenergy
  where the blend output differs from Eurostat's denominator (the Netherlands: oil 1.02 x, bioenergy 0.56 x: the
  bunkers' gas oil); transport's bioenergy is below Eurostat in 17 countries in 2023 (-24 TWh) although 2019 is right
  in 17 of 23 (5 of 22 cells within 5 % in 2023 and 2025). To read: tmp/JRC_BAU_v5_fast_trabio_{diagnose.md,gate_<year>.csv}:
  the transport bioenergy cells (16 expected), the `UC_CAL_TRABIO` slack, the biofuel plants built. If it holds: into
  calibration.py, tests, three-region check, the sixty-seventh cycle.
- **30 Dec 2026 13:05: the sixty-sixth cycle read, the coke ovens committed** (c91c869; the change had been in the
  working tree when the sixty-sixth regenerated, so that cycle ran it): BAU `JRC_BAU_v5-20261224-074441` 36,943,105
  (UC slack 122,706), gate 348 / 306 / 303 of 532 / 529 / 532; NetZero `JRC_NetZero_v5-20261224-092322` 40,994,054
  (111,462), 348 / 301 / 296; the fast case 347 / 309 / 302. The sixty-fifth's BAU: 37,496,961, UC slack 629,553 (the
  households' coal 103, transport's gas 15, the services' coal 1.8), gate 347 / 306 / 304; its NetZero not read. Gone in
  the sixty-sixth: coke produced and not used (159 / 174 / 144 PJ), the charging stations' 106 PJ of discarded
  electricity, the coal and transport-gas floors' slack; supply coal's surplus halved (149 / 135 / 180 to 63 / 54 / 84
  PJ); the objective -1.5 %. The gate's failure is industry's now (30 of 126 cells in 2023, 29 of 128 in 2025), then
  transport's bioenergy (17 countries below Eurostat). Results on disk: data/JRC_BAU_v5 and data/JRC_NetZero_v5 (s66,
  the dashboard's), data/JRC_BAU_v5_s66, data/JRC_BAU_v5_s65, tmp/*_s66_*. Details: phase1.md section 138 items 14-16.
- **24 Dec 2026 01:03: the sixty-sixth cycle armed** (`chain_cycle.sh 66`: starts when the sixty-fifth's NetZero is
  submitted): the coal of the buildings and transport's gas capped only (their floors took 103 and 15 units of slack on
  the sixty-fifth fast case). To read first: the sixty-fifth's full solves (BAU `JRC_BAU_v5-20261224-002316` started
  00:23, NetZero after), then the sixty-sixth.
- **24 Dec 2026 00:45: the sixty-fourth NetZero solved** (`JRC_NetZero_v5-20261223-230536`, 3,000 barrier iterations):
  40,991,752, UC slack 71,198, gate 348 / 277 / 262 (its BAU's to the cell). The dashboard's NetZero is the sixty-fourth's.
- **24 Dec 2026 00:37: the sixty-fifth fast case read** (`JRC_BAU_v5_fast25-20261224-002457`): gate 347 / 304 / 295
  (s64's: 345 / 270 / 255); households 116 of 135 and 121 of 137 (96, 97), services 86 of 104 and 80 of 102 (63, 59);
  new slack: the households' coal floor 103 units (7 regions), transport's gas 15 (EE, SE), the services' heat 6.6.
- **23 Dec 2026 23:33: the sixty-fifth regeneration started** (`regen_pair.sh 65`): the buildings' gas, district heat,
  coal and solar thermal heat and transport's gas on their paths, on what is consumed (0.97-1.03); solar thermal heat a
  group of the buildings in the corridor's statistic. To read: the households' gas, heat, coal and solar cells (9 of 19,
  14 of 20, 0 of 4, 0 of 7 on the sixty-fourth), the services' gas and heat (4 of 20, 8 of 20), the RSDCOA surplus, the
  UC slack. The sixty-fourth NetZero (`JRC_NetZero_v5-20261223-230536`, 3,000 barrier iterations) solves meanwhile.
- **23 Dec 2026 23:00: the sixty-fourth BAU solved**: `JRC_BAU_v5-20261223-193715` 36,913,684 (UC slack 77,190), gate
  348 / 277 / 262 (s63: 349 / 217 / 205): households 103 of 135 and 102 of 137 (70, 71), services 62 of 104 and 59 of
  102 (37, 32). Results: data/JRC_BAU_v5 (s64, the dashboard's BAU), data/JRC_BAU_v5_s64, tmp/*_s64_*.
- **23 Dec 2026 19:50: the sixty-fourth fast case read** (`JRC_BAU_v5_fast25-20261223-193842`): gate 345 / 270 / 255 (s63's
  fast case: 347 / 216 / 196). The bands inside the tolerance did it: the households' electricity 26 of 27 cells within
  5 % in 2023 (9), 25 of 27 in 2025; their ambient heat 12 of 16 and 15 of 17 (1 and 0); the services' electricity 29 of
  29 and 28 of 29 (9, 7); households 96 of 135 and 97 of 137 (71, 72), services 63 of 104 and 59 of 102 (37, 30); UC
  slack the same small items. Built, tested and checked on three regions for the sixty-fifth (b2e8d86): the buildings'
  gas, district heat, coal and solar thermal heat and transport's gas on their paths, on what is consumed, the band
  0.97-1.03. To launch once the sixty-fourth's NetZero is submitted.
- **23 Dec 2026 18:46: the sixty-fourth regeneration started** (`regen_pair.sh 64`): the Eurostat-based bands inside
  the gate's tolerance (the buildings' and road electricity 0.97-1.03, solar 0.98-1.02, wind 0.90-1.10, the biofuel
  shares 0.98-1.02), the heat pumps' floor at 0.96, and 3,000 barrier iterations in the scenarios (the sixty-third
  NetZero stopped at the default 250). To read: the gate (s63: 349 / 217 / 205): the households' electricity cells (9
  of 27) and ambient heat (1 of 16) should follow; UC slack (69.5 k: the services' biomass floor in ES, FR, SI; the gas
  floor in EL; Estonia's services' electricity cap); whether NetZero solves.
- **23 Dec 2026 17:35: the sixty-third cycle**: BAU `JRC_BAU_v5-20261223-143425` 36,891,731 (UC slack 69,509), gate
  349 / 217 / 205; the fast case 347 / 216 / 196; NetZero NOT SOLVED (OTHER_LIMIT: 250 barrier iterations, sub-optimal
  termination at 40,972,632), its fetch read the sixty-second's. Industry's oil on consumption: the 1,010 PJ of discarded
  heavy oil gone, the floor met without slack, the gate's total 1.03 x Eurostat (0.45), its cells 4 of 22 (the 2019
  ratios). Results on disk: data/JRC_BAU_v5 (s63), data/JRC_BAU_v5_s63; data/JRC_NetZero_v5 is still the sixty-second's.
- **23 Dec 2026 13:54: the sixty-third regeneration started** (`regen_pair.sh 63`): industry's oil, solids and natural
  gas banded on what is consumed (UC_COMCON): on the aggregate's production the floor was met with 1,010 PJ of heavy
  fuel oil made and discarded (the gate's industry oil at 0.45 x Eurostat while the floor held). To read: UC slack,
  the gate's industry oil cells (1 of 22), `datapipe.diagnose`'s "Produced above consumed, by the flows" (INDHFO should
  leave it).
- **23 Dec 2026 12:00: the sixty-second cycle solved** (the corridor's own floors at 0): BAU `JRC_BAU_v5-20261223-093037`
  36,916,323 (UC slack 69,519: the oil caps' 135 units gone), NetZero `JRC_NetZero_v5-20261223-103029` 40,996,083
  (69,117); gate BAU 348 / 218 / 201, NetZero 348 / 209 / 198, the fast case 348 / 208 / 197 (s61: 348 / 204 / 198).
  Results on disk: data/JRC_BAU_v5 and data/JRC_NetZero_v5 (s62, the dashboard's), data/JRC_BAU_v5_s62,
  tmp/*_s62_*. Details and the next finding: phase1.md section 138.
- **23 Dec 2026 08:40: the sixty-second regeneration started** (`regen_pair.sh 62`): the sixty-first's model with the
  corridor's own production floors at 0 in the calibration years for every banded aggregate. They bound under the new
  caps (TIMES interpolates them between the corridor's 2019 and 2030 columns: Germany's services' oil at exactly the
  interpolated floor, 108.9 PJ in 2023 against a cap of 69) and were the sixtieth's infeasibility; the fast cases
  x61_noelc, x61_nogascap and x61_oilfree (overrides on the sixty-first, no regeneration, 12 min each on nic6) proved it:
  the oil's excess identical to the digit without the electricity bands or the gas caps. To read: the UC slack (644,490
  discounted on the sixty-first, of which the two oil caps 135 units), the gate (348 / 204 / 198).
- **19 Dec 2026 18:39: the sixty-first cycle solved** (the bands as user constraints, the biomass on consumption): BAU
  `JRC_BAU_v5-20261219-160116` 37,493,807 (UC slack 644,490), NetZero `JRC_NetZero_v5-20261219-171930` 41,573,674
  (644,088); gate BAU 348 / 204 / 198, NetZero 348 / 200 / 195, the fast case 348 / 198 / 198 (s59: 346 / 158 / 136,
  346 / 149 / 135, 349 / 159 / 144). Households +21 / +28 cells within 5 % in 2023 / 2025, transport +22 / +20, services
  +2 / +10, industry +1 / +4; the RSDBIO surplus gone. Results on disk: data/JRC_BAU_v5, data/JRC_NetZero_v5 (s61),
  data/JRC_BAU_v5_s61, tmp/*_s61_*. Gurobi's feasibility relaxation of the sixtieth matrix (nic6, diag/out_fast60):
  status 12, numerical trouble, as on an earlier model; the soft bands' slack is the diagnostic that works.
- **Working notes (19-23 Dec): a floor is read where it binds, not where it is declared.** The run folder's check
  compares LO and UP declared for the same year; TIMES interpolates the corridor's 2019 and 2030 columns into 2023 and
  2025, so a conflict there is silent. Any new bound of the calibration years on a corridor aggregate must come with
  the corridor's own floor at 0 there (the hard insert table does it for all of MS_AGG now). And an aggregate's
  VAR_Comprd is 0 in TIMES-OS's results where nothing touched it in that period: never read an aggregate's value from
  its own record without the members' sum as the fallback.
- **19 Dec 2026 15:20: the sixty-first regeneration started** (`regen_pair.sh 61`): the sixtieth's batch with its bands as
  user constraints (Corridor_Bands.csv: UC_COMPRD on the aggregate's production, slack priced like every UC), and the
  buildings' biomass banded on what the boilers burn (its production floor had been met by throwing the fuel away: 382
  PJ of RSDBIO in 2025 on the fifty-ninth fast case). To read first on the fast case: the UC slack by constraint (the
  bands that cannot be met, and where), then the gate as for the sixtieth. Gurobi's feasibility relaxation of the
  sixtieth fast case's matrix is queued on nic6 (`diag/diag_feasrelax_fast_nic6.sbatch`, job 201071, result
  `diag/out_fast60.csv`): the conflict at least cost.
- **19 Dec 2026 11:48: the sixtieth regeneration failed.** The fast case ended INFEASIBLE ("the model was built, and
  GUROBI ended with INFEASIBLE"), the BAU full solve OTHER_ERROR, NetZero UNSUPPORTED (its FIXBOH points at the BAU's
  result, which does not exist). The watchers' fetches then read the previous results and printed the fifty-ninth's
  numbers (349 / 159 / 144 and 37,305,572): a failed run leaves data/<scenario> as it was. Cause: the new bands as hard
  COM_BNDPRD bounds. On the fifty-ninth fast case industry's oil stood at 0.2-0.6 x the floors everywhere (France 23 PJ
  in 2025 against 128, Ireland 0.4 against 15): the existing oil-fired units are idle from 2023 (IOIPRCLFO00, the
  other industries' process heat: 52 PJ in 2019, none in 2023) and the model builds other-fuel units instead; whether
  the stocks, the start dates or the supply cannot take the oil back is what the relaxation will say. The calibration
  bands of the years after 2019 are user constraints since (a0c19be); a band that cannot be met is slack in the
  diagnose instead of a model that does not solve. The failed cycle's run folders (case_s60) were deleted.
- **19 Dec 2026 10:02: the sixtieth regeneration started** (`regen_pair.sh 60`; xl2times jobs on nic5, the watchers armed:
  the fast case `JRC_BAU_v5_fast25` on nic6 after the BAU's, the BAU full solve on nic5, NetZero on its 2019). The batch
  is docs/data/phase1.md section 138, read offline on the fifty-ninth results: E85 in the petrol biofuel band (it met the
  transport-oil floor at 85 % bio: Germany's transport bioenergy 2.46 x Eurostat); the corridor's transport oil with the
  biofuels blended; the milestone corridor on the model's own path, 0.98-1.03 (INDGAS replacing INDFINGAS, industry's
  oil, the households' and the services' oil both ways) and industry's annual gas cap dropped (under that floor in nine
  countries); the services' new appliances at the stock's 2019 intensity (SubRES_30's update rows still multiplied by the
  2010 coefficients: 1.2-6.8 x the stock's electricity per unit, the sector's electricity 1.21 x Eurostat in 2025); the
  households' and the services' electricity banded on Eurostat (UC_CAL_SELC*); Romania's transit floors at 0.5 x after
  2019. 149 tests, the three-region check through xl2times passed. To read on the fast case: UC slack and dummies (a band
  too tight shows there), "produced, not used" in 2023 (a floor met by boilers' heat thrown away), the gate's 2023/2025
  cells of transport, the buildings' electricity and oil, industry's oil.
- **Working notes (19 Dec): `calibration --write` copied the published sheet list over the overlay's** (every sheet the
  other builders add to Scen_ZATEMP_Calibration was dropped; it copies only when the overlay has none now), and a re-base
  of the corridor moves every anchor with the solve's 2019 (one country's RSDHET 3 x between the committed sheet and the
  fifty-ninth BAU): re-base it only when the base year has moved on purpose, never within a batch that bands fuels on it.
- **Handover (12 Dec 2026, end of the autonomous run): `docs/data/handover.md`** — where it stands, how to run a
  cycle (`datapipe/veda/slurm/regen_pair.sh <N>`), the calibration of 2023/2025, the open items in order of value.
- **Standing rule (CÉCI administrators, 3-4 Dec 2026): few ssh connections to the clusters.** Every ssh to nic5/nic6
  is multiplexed (`ControlMaster auto`, `ControlPath ~/.ssh/cm-%r@%h:%p`, `ControlPersist 10m` in `~/.ssh/config` for
  gwceci, nic5, nic6; the scripts check it: `require_mux`); a job is polled at most every 5 minutes (xl2times and
  full solves every 10), one loop per job, several commands in one ssh. `docs/data/clusters.md`.
- **Working rule (user, 11 Dec 2026): fewer cluster round trips.** A regeneration cycle (xl2times ~40 min, the fast
  case ~15, the BAU full solve ~65, NetZero on it ~70) is about 3 h: fixes are batched. Investigate several issues
  offline from the last results (data/JRC_BAU_v5_sNN, data/JRC_NetZero_v5), implement each with its own test, then
  one regeneration of BAU and NetZero; uncertain fixes first as override experiments on the fast case, several
  submitted at once (no xl2times; one watcher for all, polls >= 5-10 min); bisect with experiments if a batch fails.
- **Phase 0 gate MET for both cases** (30 Nov, 21:05): NetZero regenerated, with the run folder's period-end rule,
  solves to 54,575,413.129 against 54,575,413.099 published (+5.4e-10; nic6, 961 s). Details below and phase0.md.
- Phase 0 gate, BAU: MET with patch 31: 47,007,789.776 vs 47,007,790.077 published (-6.4e-9; BarHomogeneous=1,
  nic6). NetZero with patch 31: 54,839,997.5 (+4.85e-3; patch 31 moved it by -4,800 only): the gap is still all in the
  salvage value, with identical investments (new dwellings: same VAR_NCAP and Cost_Inv by period, salvage -5 %). The
  published NetZero DD re-solved with today's TIMES-OS (nic5, nic6) tells whether the data or the solver chain
  differs. Before: patches 29 and 30 gave BAU 47,014,393.8 (+1.40e-4) and NetZero 54,844,823.8 (+4.9e-3; patch 30 left
  both unchanged: the extra discount rates were on base-year processes without investments). NetZero's gap is all
  in the salvage value. Cause found: the fork wrote an end-of-life zero for a single stock with a default lifetime of
  30 where none is given (the tertiary fuel techs COM*00 and RSDHET00, 8 x 31 regions): their stock ended in 2040,
  while Veda writes no zero and TIMES keeps it. Patch 31 (fork 5151d9f, test): AT/BE/NO without new differences;
  full regenerations: none different (extras 699 BAU, 705 NetZero). BAU's solve stalled again with the scenario's
  options (barrier, no crossover: sub-optimal at 0.3 % gap); rerun with BarHomogeneous=1 on nic5 and nic6 (the first to
  start is kept), NetZero queued on both too.
- NetZero's gap found: the published DD re-solved today gives the published objective exactly, so the data differ;
  xl2times writes the period ends E of the default (BAU) periods for every case, and NetZero ran its own milestones
  with BAU's E(2060) = 2066 (Veda writes none there; TIMES computes 2065): the salvage value was discounted a year
  more. run_folder now empties a foreign E (test; phase0.md): `JRC_NetZero_regen-20261130-203841` solved to
  54,575,413.129 (+5.4e-10).
- nic5 is a second solve site (TIMES-OS + Gurobi 12, `--on nic5`); NetZero on nic5 reproduced nic6's objective.
- Phase 1, built so far (`model/v5/`, `docs/data/phase1.md` sections 6-11): base year 2019 and the D10 milestones,
  RSD, COM, IND (LibreOffice recalculation, interim until their Python ports: decision D11), TRA (Python: road, rail,
  aviation, navigation, bunkers; base-year BEVs), SUP, ELC, AGR, demand projection rescaled to 2019 (interim C1),
  prices from 2019 (World Bank, interim G1), power and CHP fleet to 2019 (JRC-IDEES PowerGen, B3).
- The full v5 model was infeasible (Iceland's tertiary cooking, negative PRC_CAPACT; RSD and COM now recalculate the
  EU-27 columns only, phase1.md section 12), then solved: 23,676,207 (BarHomogeneous=1, nic6), with dummies 2 % of
  the objective (unmet residential cooling, bunkers) and the 2010-calibrated UCs on the start year's slack.
- Unmet cooling fixed (phase1.md section 13, `datapipe/build/cooling.py`, test): the template gave every dwelling an
  air conditioner and SubRES_30's UPD gave all coolers its 2-7 h availability; now capacity from JRC-IDEES's
  households with cooling, availability from 2019's useful cooling (34-1,700 h; UK, CH, NO, IS from neighbours).
- The UC slack (`IMPDUCZ`) was free in v5 as in the published cases: every UC could be violated at no cost (all
  periods). Priced at 2222 in the v5 settings (phase1.md section 14, test).
- Base-year BEVs had no CAP2ACT (1 instead of 0.001: 1,000 times the mileage): 2019's cars ran on them (phase1.md
  section 16; tra.py fixed, test). The calibration corridors (Scen_ZATEMP_Calibration, 2015-based) analysed and a
  2019 re-base prepared (`calibration.py`), not applied until the base year matches Eurostat (section 15).
- No new technology in the base year (phase1.md section 17): SubRES processes with START <= 2019 were built in
  2019 (936 investments); `run_folder.py` bounds their 2019 new capacity at 0 for cases with a moved start year (test).
  Solving with all four fixes (regenerating 22:45, with E85, past investments and the fleet calibration fixes), after: `job-v5-JRC_BAU` (log `tmp/v5-JRC_BAU.log`, restarted 20:19; nic5 job 11453983):
  xl2times on nic5, then the solve on nic5 (`scenarios/JRC_BAU_v5.toml`, BarHomogeneous=1).
- 1 Dec 13:15: the BAU with the heat and gas calibration was infeasible because of the calibration corridor's gas
  floors (0.9 x the model's 2019, interpolated) above the new 2020/2023 Eurostat caps on the same COM_BNDPRD: 32
  conflicts in 19 regions (Finland's services gas 2023: floor 1.33, cap 0.59). The heat caps and the fleet were
  not the cause (surplus heat is dumped). `calibration.py` lowers the floors to at most 0.9 x Eurostat in
  2020/2023 (75 rows); `run_folder.py` now stops a build whose DD has a LO above its UP (2 s, before a solve).
  Tests; phase1.md section 33. Regenerating (`job-v5-JRC_BAU`, xl2times on nic5, solve on nic6).
- 1 Dec 13:20: geothermal dummies (largest base-year dummy) traced to Scen_UC_ElcPot's AU_ELC_GEOMIN (1 PJ in
  2006/2020); now at least 1.1 x Eurostat's 2019-2023 production (`powerplants.py`, test; section 34). Next
  regeneration. Open: services' district-heat share floors (RCUC-Lo_C) bind in most regions in BAU too and cost
  UC slack from 2019 (the published model's free slack hid them); to decide after the running solve.
- 1 Dec 13:25: the 2019 dummies of the buildings' energy services traced to the corridor: re-based on the
  previous solve's base year alone, its caps kept each solve's shortfall (Romania's services bio cap 0.21 PJ,
  Eurostat 4.3: idle boilers, dummy heat). Now LO on min(B, Eurostat), UP on max(B, Eurostat) (test;
  section 35). Regenerating with sections 33-35 (restarted 13:42 with sections 36-37 too, `job-v5-JRC_BAU`: xl2times on nic5, solve on
  nic6; the run folder now stops on a LO above its UP).
- 1 Dec 13:33: the new nuclear units on their dates (`nuclear.py`, `model/v5/nuclear_plans.csv`, test; section
  36): Olkiluoto 3, Flamanville 3 and Mochovce 3-4 were past capacity in 2019, Temelin 3-4 (cancelled), Hinkley
  Point C and Sizewell C built in 2023. In the regeneration.
- 1 Dec 13:40: the existing CHP fleet's heat-to-power ratios (NCAP_CHPR, every vintage) and the newest vintage's
  efficiencies from JRC-IDEES 2019 (`powerplants.py`, test; section 37): CHP heat at 2019 electricity 1,279 ->
  1,074 PJ. In the regeneration.
- 1 Dec 14:45: regeneration with sections 33-37 built (xl2times nic5 job 11455984; the run folder's bound check
  passed: no LO above its UP); solving on nic6: `JRC_BAU_v5-20261201-144505` (job 134164).
- 1 Dec 15:23: tenth v5 solve 38.40 M (dummies: energy 0.20 M from 0.58, demand 0.05 from 0.17, UC slack 0.21
  from 0.27); gate 181 of 557 cells within 5 % (147); industry heat 1.03 x Eurostat (2.46). Share UCs from 2020,
  services' district-heat floors dropped (uc_rebase patterns, test); UC1 and corridor rebuilt on this solve
  (section 38).
- 1 Dec 16:35: eleventh v5 solve 38.20 M (UC slack 0.06 M from 0.21; gate 171 of 558). Residential space-heat
  dummies from 2030 traced to UC_FORECASTHEAT (residential heating fuel use fixed to an external forecast in
  2030/2050), now dropped everywhere (section 39). Twelfth BAU (the eleventh's DD with the new rule) raced on nic6
  (`JRC_BAU_v5-20261201-163613`, kept) and nic5 (cancelled). The v5 NetZero with sections 33-39 built (bound check
  passed) and solving on nic5: `JRC_NetZero_v5-20261201-170258`.
- 1 Dec 18:10: twelfth v5 solve 37.73 M: every dummy now in 2019 (energy 0.08 M, demand 0.03, UC slack 0.06; 0.46 %
  of the objective); gate 168 of 558 (section 40). Next: the 2019 dummies (residential cooling first), industry's
  fuel mix (coal 1.65, oil 0.70), the NetZero result.
- 1 Dec 18:13: the flats' 2019 cooling dummy fixed: cooler capacity split by the dwelling types' cooling demand
  (`cooling.py`, test; section 41). Next regeneration.
- Open, 2019 services' heat and cooking dummies (about 15 units; Switzerland, Romania, Belgium): Romania's oil-fired
  stock needs about 7 PJ against Eurostat's 4.5 (the corridor binds); elsewhere every base-year heater runs at its
  availability (0.15) and the demand, floor area x Scen_ForecastDelHEAT_Tert's intensities, is a few % above the
  JRC-IDEES 2019 useful heat that sized the stock: the intensities to rescale on the stock.
- 1 Dec 18:19: the gate's industry in the old blast-furnace convention (plan B1; validate.py, test; section 42):
  industry coal 0.77 x Eurostat instead of 1.65 (France 42 against 44). Real industry gaps: Germany's coal,
  France's gas and oil; the IND template's fuel coefficients by process are 2010-era (not recalculated).
- 1 Dec 18:23: v5 NetZero (sections 33-39) solved 42.77 M, UC slack 0.12 M (1.05) (section 43). Thirteenth BAU
  (flats' coolers) built (bound check passed), solving on nic6: `JRC_BAU_v5-20261201-190914`.
- 1 Dec 19:37: thirteenth v5 solve 37.72 M: the cooling dummy gone; dummies and slack 0.42 % of the objective,
  all in 2019 but two UCs (section 44). Next: the IND template's fuel coefficients on JRC-IDEES 2019 (industry
  gas/oil/coal by country), the services' 2019 heat intensities.
- 1 Dec 19:42: the gate counts blended biofuel and ambient heat (validate.py, test; section 45): transport oil
  1.00, bio 0.65 (the 2019 blend below the actual), ambient heat 0.31/0.72; gate 176 of 559. Next: the 2019-2023
  biofuel blend from Eurostat, then the IND fuel coefficients.
- 1 Dec 19:44: the 2019-2023 biofuel blend calibrated on Eurostat (UC_CAL_BIODSL/GSL in a new sheet of
  Scen_ZATEMP_Calibration, test; section 46). Fourteenth BAU built (UC_CAL_BIO* in the DD as written), solving
  on nic6: `JRC_BAU_v5-20261201-202553`.
- 1 Dec 21:00: fourteenth v5 solve 37.80 M: transport bio 1.02, oil 0.99; gate 181 of 559; the Nordic 2019
  diesel shares (HVO) beyond the base-year blending: shares capped (section 47). Next: BAU and NetZero
  regenerations with sections 41-47 built (no bound conflicts), solves queued: BAU `JRC_BAU_v5-20261201-214620`
  (nic6), NetZero `JRC_NetZero_v5-20261201-215025` (nic5).
- 1 Dec 23:07: fifteenth v5 solve 37.71 M: UC slack 0.06 M again, dummies and slack 0.39 % of the objective;
  gate 180 of 559 (section 48). NetZero solving. Next: the IND fuel coefficients on JRC-IDEES 2019.
- 1 Dec 23:08: industry's fuel gap mapped by country and subsector (`docs/data/v5_industry_gap_2019.csv`);
  recalibration plan in section 49: industry's single-fuel units carry most gas and biomass; the new ones (01, no
  investment cost) are built in 2019 and the existing stocks by fuel are 2010's: stocks by fuel from Eurostat 2019
  first, 01 units out of the base year, then the multi-fuel coefficients.
- 1 Dec 23:17: second v5 NetZero 42.75 M (energy dummies 0.06 M, UC slack 0.12 M: aluminium and paper
  structure UCs; section 50). Both cases current with sections 33-47. Next: the industry recalibration.
- 1 Dec 23:17: industry plan, step order fixed (section 49): existing stocks by subsector and fuel from
  Eurostat/JRC-IDEES 2019, then no industry investment in 2019 (00 units without START and zero-cost 01 units
  invest in 2019 today), then the multi-fuel coefficients.
- 1 Dec 23:25: the existing industry stocks already follow the 2019 balance; the new units (01, 05,
  10...) are now out of 2019 (run_folder, test; section 51). Sixteenth BAU solving (the fifteenth's DD, nic6/nic5
  race).
- 2 Dec 00:24: sixteenth v5 solve 37.86 M: industry gas 0.97, oil 1.06, bio 0.89 x Eurostat; new 2019
  dummies (cement slag, minerals' heat, paper) and INDPRC share UCs' slack in 2019: the latter from 2020
  (uc_rebase; section 52). Seventeenth solving (nic5/nic6 race). Next: cement slag share, minerals' heat, paper.
- 2 Dec 01:25: seventeenth v5 solve 37.75 M: UC slack 0.06 M, dummies and slack 0.49 %; industry gas 0.95,
  oil 1.01, bio 1.20; gate 187 of 555 (section 53). Next: the 2019 cement slag and minerals' heat dummies.
- 2 Dec 01:27: the existing cement's slag share capped by the furnaces' slag (`cement.py`, test; section
  54). Eighteenth BAU and NetZero (sections 33-54) built, no bound conflicts; NetZero solving on nic6
  (`JRC_NetZero_v5-20261202-021348`), BAU raced on nic5/nic6.
- 2 Dec 02:42: eighteenth v5 solve 37.75 M (slag dummy halved: 6.3 Mt; gate 187 of 557); the zero slag
  shares were dropped by xl2times (0 values), now empty cells and no default (section 55). NetZero solving (nic6);
  nineteenth BAU regenerating since 02:52 (`job-v5-JRC_BAU`, solve nic5).
- 2 Dec 02:58: third v5 NetZero 42.79 M (UC slack 0.13 M: aluminium and paper structure UCs; section 56).
  The published cases violated 227 (BAU) and 245 (NetZero) UCs through their free slack, the structure UCs among
  them; v5 keeps them priced (section 56).
- 2 Dec 21:03: nineteenth v5 solve 37.73 M: the slag dummy gone; dummies and slack 0.44 %, all in 2019 but
  two UCs; gate 186 of 557 (section 57). Next: Iceland's ELCLOW, the services' 2019 heat, pulp and paper.
- 2 Dec 21:10: Iceland's ELCLOW dummy is a 2019 power shortage (dams 1.16 GW, template 2010); every
  region's hydro was the template's 2010 stock: EU-27 from JRC-IDEES 2019, Iceland from Eurostat (`powerplants.py`,
  test; section 58). Twentieth BAU and fourth NetZero (sections 33-58) built, no bound conflicts; NetZero solving on
  nic5 (`JRC_NetZero_v5-20261202-215349`), BAU raced on nic6/nic5.
- 2 Dec 22:53: twentieth v5 solve 37.95 M: Iceland's dummy gone, gate 190 of 557; the dam and run-of-river
  potentials below the 2019 stocks (UC slack 0.33 M), raised (section 59). Twenty-first BAU regenerating (nic6).
- 2 Dec 23:08: fourth v5 NetZero 42.99 M (slag gone; run-of-river potential slack, fixed by section 59; section
  60). Twenty-first BAU and fifth NetZero (sections 33-59) built, no bound conflicts; NetZero solving on nic5
  (`JRC_NetZero_v5-20261202-235034`), BAU raced on nic6/nic5.
- 3 Dec 00:50: twenty-first v5 solve 37.69 M: UC slack 0.06 M, dummies and slack 0.40 %; gate 188 of 557
  (section 61). NetZero solving. Next: the services' 2019 heat intensities, pulp and paper, Croatia and Cyprus.
- 3 Dec 00:53: the services' 2019 heat dummies traced to the floor-area demand above the recalculated
  building stock (new floor area built in 2019); 2019 demand now on the stock (`dwellings.py`, test; section 62).
  Twenty-second BAU regenerating (`job-v5-JRC_BAU`, solve nic6).
- 3 Dec 01:11: fifth v5 NetZero 42.72 M, UC slack 0.12 M (section 63).
- 3 Dec 01:11: open, the 2019 pulp and paper dummies (materials and demand, ~0.05 % of the objective): the
  IPP sheet's existing pulp mills short of the paper machines' pulp (Austria 2.16 Mt against 3.63; chemical pulp
  0.36) and the high-quality paper stock short of its 2019 demand (CH 0.22 against 1.0, NO, BE): a stock
  calibration of IPP on the 2019 demands, after datapipe.build.demand.
- 3 Dec 02:50: twenty-second v5 solve 37.68 M: Belgium's services dummies gone; dummies and slack 0.38 %;
  gate 189 of 557 (section 64).
- 3 Dec 02:53: the gate's bioenergy as Eurostat's components (BIOE does not close the sector totals; test;
  section 65): services 0.79 (was 0.28), households 1.26; gate 186 of 547. Next: households' bioenergy and gas
  (the UK's gas 1.29), industry coal (Germany), pulp and paper.
- 3 Dec 02:56: households' bioenergy excess traced to the heaters' headroom and the corridor's max anchor;
  the households' UP side now on Eurostat (test; section 66). Twenty-third BAU regenerating.
- 3 Dec 04:38: twenty-third v5 solve 38.05 M: households' bio 1.05 but 2019 dummies 0.41 M (cooking, water
  heating: the oil cap; the UK): only RSDBIO on Eurostat now (section 67). Twenty-fourth BAU regenerating.
- 3 Dec 06:30: twenty-fourth v5 solve 37.81 M (bio 1.05, dummies 0.17 M); the households' heaters scaled to
  1.05 x their fuel's 2019 useful heat (`heaters.py`, test; section 68). Twenty-fifth BAU regenerating.
- 3 Dec 08:16: twenty-fifth v5 solve 38.10 M: households' mix near Eurostat, gate 195 of 545, but 2019 space
  heat short (heat pumps' stock below JRC-IDEES): heaters scaled both ways (section 69). Twenty-sixth BAU regenerating.
- 12 Dec 23:24: **the run ends here** (the user's wrap-up). Fifty-ninth NetZero: 41,790,294, UC slack 41 k,
  gate 346, 149, 135. The final state, how to resume and the open items: docs/data/handover.md. Heartbeat stopped.
- 12 Dec 22:09: fifty-eighth NetZero 41,758,544 (gate 346, 123, 108); fifty-ninth BAU 37,305,572 (gate 346, 158,
  136), both fetched by hand at 4 GB; fifty-ninth NetZero `JRC_NetZero_v5-20261212-220321` solving (the last run).
- 12 Dec 21:13: fifty-ninth fast case read: gate 349, 159, 144 (best so far; agriculture 38/38 cells, was
  17/14); transport's bioenergy 1.2-1.5 x Eurostat (new, to read). Fifty-ninth BAU full and fifty-eighth NetZero solving.
- 12 Dec 20:55: wrap-up requested by the user: handover written (docs/data/handover.md); the watchers and the
  cycle launcher versioned (datapipe/veda/slurm/regen_pair.sh, after_regen.sh, netzero_on_bau.sh). Waiting for the
  fifty-eighth NetZero and the fifty-ninth cycle, then the heartbeat stops.
- 12 Dec 20:04: fifty-eighth BAU read: 37,272,218, UC slack 41 k, gate 346, 138, 114 (2025's services and
  industry lost cells: to read). Fifty-eighth NetZero submitted 20:03 (case frozen in case_s58); fifty-ninth
  regeneration started (section 137: transport's oil, agriculture's shares) with its watchers.
- 12 Dec 19:55: transport's oil in the milestone corridor and agriculture's shares in 2023/2025 (section 137,
  checked on three regions, tests); for the fifty-ninth regeneration, started once the fifty-eighth NetZero is submitted
  (its run folder must not be overwritten before).
- 12 Dec 19:43: fifty-eighth fast case read (section 136): UC slack 41 k (1.92 M), gate 349, 142, 122; the
  heat pumps and the services' heat on Eurostat. Next reads: transport, agriculture, services' 2025 electricity,
  industry's oil. Fifty-eighth BAU full solve running.
- 12 Dec 19:26: fifty-eighth regenerated, run folders through the bound check; BAU full solve
  `JRC_BAU_v5-20261212-185928` (nic5 job 11506456), fast case `JRC_BAU_v5_fast25-20261212-190111` on nic6.
- 12 Dec 19:12: fifty-seventh NetZero read (section 134): only the BAU's slack; gate 346, 129, 117.
- 12 Dec 18:08: fifty-eighth regeneration started (sections 134-135: the heat pumps' explicit ambient heat, the
  services' heat per floor area); fifty-seventh NetZero still solving (case frozen in case_s57).
- 12 Dec 18:08: fifty-seventh BAU read: 39,268,236 (1.92 M of it the heat-pump floor's slack, fixed), gate 346,
  132, 122, no wind slack after 2025. The services' heat per floor area on Eurostat's change in 2023/2025 (section
  135, checked on three regions, test). 144 tests pass. Fifty-eighth regeneration next (sections 134-135).
- 12 Dec 17:12: fifty-seventh fast case read (section 134): gate 350, 133, 120; wind slack gone; industry gas
  0.82 (0.77), coal 0.88 (1.08); the heat-pump floor took 450 units of slack: it missed the new heat pumps' explicit
  ambient input (RSDAHT/RSDGHT), now added (test), for the fifty-eighth. Fifty-seventh full BAU solving.
- 12 Dec 16:56: fifty-seventh regenerated, both run folders through the bound check; BAU full solve
  `JRC_BAU_v5-20261212-164914` (nic5 job 11506323), fast case `JRC_BAU_v5_fast25-20261212-165101` on nic6.
- 12 Dec 16:03: fifty-sixth NetZero read (section 131): only the BAU's slack; gate 346, 134, 116.
- 12 Dec 15:58: fifty-sixth NetZero solved: 42,050,234 (its watcher fetches and reads it); fifty-seventh
  regenerations running again with their watchers.
- 12 Dec 15:58: the fifty-seventh NetZero run folder stopped on 3 bounds with LO > UP (industry solids: the
  corridor's interpolated floor above the new 2023/2025 cap; section 133): their floor 0 in the calibration years (test);
  BAU's xl2times cancelled, both regenerations restarted (fifty-seventh, second start).
- 12 Dec 15:11: fifty-seventh regeneration started (BAU and NetZero; sections 130-132: wind potentials from 2030
  and the high-wind class on history, wind band 0.85-1.15, industry's gas held, the heat pumps); watchers as before.
  Fifty-sixth NetZero still solving (case frozen in case_s56).
- 12 Dec 15:11: heat pumps held to Eurostat's ambient heat in 2023/2025 (section 132, test); the fifty-seventh
  batch checked through xl2times on AT, BE, NO (the heat-pump UC's +1/-1 rows, industry's gas bounds, the potentials'
  and the old stock's periods); 143 tests pass. Fifty-seventh regeneration next (sections 130-132).
- 12 Dec 15:00: fifty-sixth BAU read (section 131): 37,434,323, UC slack 120 k (the wind potentials, their
  rule not in it yet), gate 346, 139, 130. Norway's potential after 2025 below history: the high-wind class from 2030
  raised to what history built (test). Next regeneration (57th) batch: sections 130-131. Fifty-sixth NetZero solving
  (`JRC_NetZero_v5-20261212-144835`).
- 12 Dec 14:20: fast case rerun with the wind potentials from 2030: their slack gone (UC slack 52 k); gate 346,
  136, 124. Fifty-sixth BAU full solve running on nic5, NetZero after it.
- 12 Dec 14:13: fifty-sixth fast case read (section 130): the old-stock slack gone, transport electricity on Eurostat
  (74 TWh vs 70), PV 202 GW (148), wind on history; gate 348, 138, 125. Next batch (built, tested): wind potentials
  from 2030, wind band 0.85-1.15, industry gas held to Eurostat in 2023/2025 (Corridor_Milestones). Fast case rerun
  with the potentials' rule running; fifty-sixth BAU full solve on nic5.
- 12 Dec 14:03: fifty-fifth NetZero read (section 129): only the BAU's slack and dummies (its own UC slack < 0.1);
  gate 348, 135, 118. Fifty-sixth BAU full solve and fast case running.
- 12 Dec 13:56: fifty-fifth NetZero solved: 44,149,579 (on the BAU's 2019; its fetch waits for the heavy-job slot).
  Fifty-sixth BAU regenerated, full solve `JRC_BAU_v5-20261212-135216` on nic5 (job 11506128), fast case starting;
  fifty-sixth NetZero's run folder ready.
- 12 Dec 13:01: fifty-sixth regeneration started (BAU and NetZero; the batch of section 127: PV and wind generation,
  the non-coal fleet kept through 2025, road electricity; the old-stock rule of section 128); watchers: the fast case
  `JRC_BAU_v5_fast25` after the BAU's, then its full solve and NetZero on its 2019. The fifty-fifth NetZero still
  solving (its case frozen in tmp/v5/JRC_NetZero/case_s55).
- 12 Dec 13:00: fifty-fifth BAU read (section 129): objective 39,494,076 (2.35 M of it the old stock's constant
  slack); gate 2019 348 of 532, 2023 135 of 537, 2025 vs 2024 123 of 544 (54th: 348, 123, 57); 2023/2025 industry
  and transport short (0.91/0.88 of Eurostat: new efficient devices, the EVs); new dummy: Sweden's paper (France keeps
  its wood in 2019; open). NetZero on its 2019 submitted 12:33 (`JRC_NetZero_v5-20261212-123337`, nic5).
- 12 Dec 11:56: BAU full solve running on nic5 (started about 11:39; done about 12:45), then NetZero on its 2019.
- 12 Dec 09:57: BAU full solve pending on nic5 (resources; expected start 10:26, done about 11:30), then NetZero.
- 12 Dec 09:55: fast case rerun on the fixed run folder: gate 2019 348 of 531, 2023 143 of 536, 2025 vs 2024 131 of
  545 (54th: 348, 123, 57). The old dwelling stock's slack (442 units) remains: UCR_OldStock's 2020 point migrates into
  the base period 2019-2021 (exactly one year of demolition); a constant on a fixed stock, the BAU full solve runs on;
  rule UCR_OLDSTOCK-* skip_start_year added for the next regeneration (section 128, test).
- 12 Dec 09:45: the first D12 fast case (2019-2025) showed 442 units of UC slack on the old dwelling stock (2.35 M)
  and 2019 households 5-13 % lower: 12 million dwelling retrofits (START 2020-2021) were built in 2019, since the base
  period now runs to 2021 and the base-year bound stopped at START 2019. Fixed (bound up to the base period's end,
  section 128, test); the full BAU solve on the old run folder cancelled, both run folders rebuilt from the same DD,
  BAU resubmitted (`JRC_BAU_v5-20261212-093746`, nic5 job 11505748), fast case rerunning on nic6, NetZero watcher
  restarted (it solves NetZero on the new BAU's 2019). Before the fix: 2023 140 of 537, 2025 vs 2024 127 of 545.
- 12 Dec 09:26: fifty-fifth BAU regenerated (D12 milestones); full solve `JRC_BAU_v5-20261212-092139` on nic5
  (job 11505730), fast case `JRC_BAU_v5_fast25-20261212-092323` on nic6 (C02 ok, C03 3 cells 0.0 short); NetZero's
  xl2times still running.
- 12 Dec 08:57: next batch ready (section 127; built, tested, committed, not in the fifty-fifth): (1) solar and wind
  generation 0.95-1.05 x Eurostat in 2023/2025 (`generation.py`); (2) the existing non-coal power fleet without early
  retirement through 2025 (`retirement.py`: the template allowed it from 2021, the model retired Germany's gas CHP and
  built 19 GW of new combined cycles); (3) road electricity 0.95-1.05 x Eurostat in 2023/2025 (`roadelc.py`: the
  model's 74 TWh in 2023 against 19). It goes into the fifty-sixth regeneration once the fifty-fifth is read. 138 tests
  pass.
- 12 Dec 08:44: fifty-fifth regeneration running (the first with D12; xl2times jobs 11505304 BAU, 11505303
  NetZero on nic5; watchers: the fast case `JRC_BAU_v5_fast25` after the BAU's, then the full solve and NetZero on its
  2019). Meanwhile (section 127, `datapipe/capacity.py`): the model builds almost no PV or wind before 2030 (2023: PV
  148 GW against Eurostat's 247, onshore wind 160 against 202) and replaces retiring thermal stock with new gas; next
  batch: PV and wind held to Eurostat's capacity in 2023 and 2025, thermal new build capped by history's.
- 12 Dec 08:40: D12 implemented (section 126): the milestones without 2020 (periods 2019-2021, 2022-2024, 2025-2027),
  `settings.CALIBRATION` read by every year-keyed builder, demands of 2023 and 2025 (on 2024) from Eurostat's change,
  corridor caps and trade bounds on 2019/2023/2025, the biofuel blend two-sided in all three (the blenders' floors and
  the EU biofuel targets from 2030: 2023's transport bioenergy was 1.2-1.8 x Eurostat), the gate's 2025 against 2024
  (54th BAU's baseline: 57 of 549 cells). Fifty-fifth regeneration next, fast case `JRC_BAU_v5_fast25`.
- 12 Dec 08:23: **decision D12 (user): calibration years 2019 (detailed base), 2023 (detailed check: JRC-IDEES and
  Eurostat), 2025 on Eurostat's 2024 totals until 2025 is published; 2020 dropped as a milestone** (9 periods; plan.md
  D10/D12, phase1.md section 126). The fifty-fifth regeneration (with 2020) stopped. Doing: the milestones and every
  year-keyed builder (demands, corridor sheets, biofuel band, trade bounds) moved to 2019/2023/2025, fast cases
  `JRC_BAU_v5_fast` (2019, 2023) and `JRC_BAU_v5_fast25` (2019, 2023, 2025), the gate's 2025 against 2024, then the
  fifty-fifth regeneration (BAU and NetZero). Next: the 2020-2024 investments on history.
- 12 Dec 07:52: the 2020/2023 calibration, step 1: each demand's 2020 and 2023 on its balance line's change in Eurostat
  (section 124): on a 2019-2023 fast case the cells within 5 % 2020 177 -> 189, 2023 117 -> 143, no new slack;
  adopted, fifty-fifth regeneration. The households' weather (section 125) built but not used: the model's households
  fall from 2019 to 2020 on their own (its 2020-2023 investments, not fixed to history), and a milder year deepened it.
  Next: the 2020-2023 investments on history (power fleet, heaters, cars), then the weather.
- 12 Dec 07:11: fifty-fourth NetZero: 42,082,467, UC slack 577 (5,215; Ireland's target gone). After batches 1-2:
  BAU UC slack 333, NetZero 577; the dummies left are the IND port's 2019 items and Switzerland's services heat. Next:
  the 2020-2023 milestones on their statistics (gate 165 and 123 cells), then the IND port.
- 12 Dec 05:56: fifty-fourth full solve: 37,408,333, UC slack 333 (2,521), gate 348 of 532. NetZero on it running
  (`JRC_NetZero_v5-20261212-054823`).
- 12 Dec 05:10: fifty-fourth fast case (sections 122-123): UC slack 2,414 -> 226 (the UK's LPG/CNG caps gone; left:
  Belgium's chemical pulp, the car size shares of Malta and Romania, Bulgaria's copper routes, all < 0.1), gate
  345 of 531. The fifty-fourth BAU full solve running; NetZero follows.
- 12 Dec 04:01: batch 2, part 2: the UK's LPG/CNG slack: tra.build has no stock outside JRC-IDEES, so the UK's,
  Norway's, Switzerland's and Iceland's fuel caps stay at 2011 against fleets that run at their limit; the caps apply
  from 2023 there (uc_rebase, as the gasoline floor; section 123, test). Batch 2 (122-123) regenerating.
- 12 Dec 03:28: read: Switzerland's services heat is not a capacity shortfall: in every country the services'
  heaters give exactly their buildings' need (NCAP_PASTI x the space-heat INPUT, Building_stock; a 1.01 floor would
  have scaled every country's), and in Switzerland some cannot run (geothermal in hospitals and sport buildings: the
  COMGEO supply); the shortfall (6 % in hospitals, about 1 PJ in all) needs Switzerland's statistics (SFOE, not
  fetched): parked. Next: the UK's transport on Eurostat (its fleet and the fuel caps from one source).
- 12 Dec 03:01: batch 2, part 1: Ireland out of the interconnection target, as its sheet's note says (NetZero's
  last own slack; section 122, test). Next in batch 2: Switzerland's services heat, the UK's transport on Eurostat.
- 12 Dec 02:48: fifty-third NetZero (on its base year): 42,118,749; its own slack left:
  Ireland's interconnection 2050-60 (0.9); the rest is the BAU's (the UK's vehicle fleet, small shares).
- 12 Dec 01:26: fifty-third full solve: 37,411,135, UC slack 2,521 (6,979), gate 348 of 532; NetZero on it running
  (`JRC_NetZero_v5-20261212-012512`).
- 12 Dec 00:30: fifty-third fast case (sections 119-121): gate 346 of 531 (344), UC slack 4,422 -> 2,414, Norway's
  crude steel gone. Portugal's clinker stays: its kilns' heat burns coal under a 1.38 PJ solids cap (Eurostat counts
  its petroleum coke as oil): the IND port. The fifty-third BAU full solve running; NetZero follows.
- 11 Dec 23:38: the experiment: Norway's dummy crude steel gone, the gate (344) and industry (47 of 139) unmoved:
  the industry solids' base-year LO dropped (section 121, test). Batch (sections 119-121) regenerating as the
  fifty-third (BAU and NetZero); Switzerland's services heat and the UK's transport next.
- 11 Dec 23:25: experiment `JRC_BAU_v5_fast_indlo` (the industry solids' LO dropped in 2019, all regions) running on
  nic6, against the fifty-second fast case (344 of 532). France's coke-oven gas (0.5 PJ: no Eurostat line, its
  template uses above its ovens' output) and Czechia's domestic aviation (2030+, < 0.1) left for later.
- 11 Dec 22:55: read (batch): Norway's dummy crude steel (0.11 Mt) is forced coal: its corridor's industry solids LO
  (INDFINSOLID 24.2 PJ in 2019: min(previous solve, FC_IND_E + TI_BF_E), the latter with its ferro-alloy reductants,
  which the model has no solid-fuel user for) makes the finishing mills produce 0.63 Mt of steel against a demand of
  0.51, on dummy crude steel, and a cyclone smelter burn 3.1 PJ. Fix to decide with the batch: the industry solids'
  LO capped at what the modelled processes need, or the LO side relaxed for industry (section 78: industry's
  calibration is in its coefficients); either moves the gate's industry cells, so it goes with a fast-case test.
- 11 Dec 22:30: batch, part 2 (not yet regenerated): the kilns at least 1.01 x the clinker (Portugal's dummy clinker;
  section 120, test). Iceland's cement demand (no kiln since 2012) and the clinker share above 1 left for the IND port.
- 11 Dec 21:55: read (batch): Switzerland's services space heat (dummies 0.1-0.3 PJ in hospitals, schools, retail,
  restaurants): its heaters are the template's 2015 fleet, every one at its availability cap (AFA 0.15), short of
  the 2019 need (the building processes' consumption of NR_ES-*-SPHEAT, from Switzerland's service floor area); fix:
  heaters scaled to 1.01 x that need from the building tables (floor area x specific heat), as heaters.scale for the
  households; Switzerland has no JRC-IDEES nor Eurostat (SFOE not yet fetched).
- 11 Dec 21:28: batch, part 1 (not yet regenerated): Finland's machine-drive fuel caps, Lithuania's centralised
  electricity share and the PHEV charging links after the calibration years (uc_rebase.csv; section 119, test).
  Next in the batch: Ireland's interconnection, Swiss services' heat, France's coke-oven gas, clinker (IS, PT),
  Norway's crude steel, Czechia's domestic aviation; then one regeneration.
- 11 Dec 20:58: read (offline, for the next batch): the UK's LPG/CNG vehicle slack is a fleet mismatch: its car
  output's marginal value is at the penalty (2,240), the LPG and CNG caps bind at the slack price; the caps come from
  `tra.fuel_shares(build())` (the template's stock: CNG share 0, LPG 0.09 %) while the model runs other UK stocks
  (LPG cars at their AF limit, some CNG). The fix is the open item "the UK's, Norway's, Switzerland's and Iceland's
  transport on Eurostat" (their fleets and the caps from one source).
- 11 Dec 20:55: read: the "calcined alumina" dummies (MALCAL) are aluminium for the finishing plants: Sweden's
  smelters give 0.025 of its 0.12 Mt (JRC-IDEES: 120 kt primary, no secondary), the Netherlands' routes 0.23 of 0.26;
  the route stocks against JRC-IDEES's outputs, for the IND port (section 106's overrides to check in the recomputed
  cells). Open next: Ireland's interconnection target (NetZero 2050-60), the 2020-2023 milestones.
- 11 Dec 20:45: fifty-second NetZero: 42,127,398, Norway's dummy gas gone (energy dummies = the BAU's); UC slack
  9,884. Its own left: Ireland's interconnection 2050-60, calcined alumina 2025-50, Czechia's domestic aviation.
- 11 Dec 19:56: fifty-second BAU full solve: 37,419,349, the fifty-first's objective exactly (section 118 changes
  nothing in BAU: no steel-gas plant was built there); gate 351 of 532 (an equally optimal 2019, 349 before). NetZero
  on it running (`JRC_NetZero_v5-20261211-193229`).
- 11 Dec 17:46: Norway's dummy ELCBFT: a steel-gas power plant built where no blast furnace is: no new EUSTIIS* in
  the 16 regions without one (section 118, `steelgas.py`, test). Fifty-second BAU and NetZero regenerating.
- 11 Dec 17:40: fifty-first NetZero (116-117, on its base year): 42,126,948, UC slack 39,216 -> 9,900 (nuclear,
  aluminium, pulp gone). Its own left: Ireland's interconnection 2050-60, Norway's ELCBFT 2050-60, calcined alumina,
  Czechia's domestic aviation, Malta's navigation. Next: those, then the 2020-2023 milestones.
- 11 Dec 16:56: fifty-first BAU full solve: 37,419,349, UC slack 12,673 -> 6,979 (the nuclear slack gone; what is
  left is 2019-2023), gate 349. NetZero (sections 116-117, on its base year) running (`JRC_NetZero_v5-20261211-162719`).
- 11 Dec 15:32: decided: NetZero's three structure floors (primary aluminium, inert anodes, mechanical pulp) bound
  nothing from 2030 (section 117, `netzero.py`, test); BAU keeps them. NetZero regenerated alone with sections 116-117
  (the fifty-first BAU's base year is unchanged); its solve follows the fifty-first BAU's.
- 11 Dec 14:40: NetZero's largest slack left: the industry structure floors TUC_ISTRUC_PUP-MEC (mechanical pulp share,
  2050, ten countries) and ALU-HHE (primary aluminium share of alumina, 2025-60, eight; Germany 0.19 -> 0.16): BAU
  follows the template's mix, NetZero restructures. The published NetZero ignored them (its UC slack was free; priced
  at 2222 since section 14). Option under study: relax these floors after the calibration years in NetZero only.
- 11 Dec 14:24: the nuclear life-extension retrofits may retire early (RCAP_BND puts them in PRC_RCAP): their 20
  years outlived the licence path, UC slack 2050-60 (section 116, test). Fifty-first BAU and NetZero (FIXBOH)
  regenerating.
- 11 Dec 14:21: NetZero on the BAU's base year (FIXBOH) solved: 42,196,046, its 2019 the BAU's (gate 349), UC slack
  45,115 -> 39,216; its own 2019 slack gone. Left: nuclear 2050-60, mechanical pulp 2050, primary aluminium and inert
  anodes 2025-60, Ireland's interconnection, Norway's ELCBFT 2060, calcined alumina (section 114).
- 11 Dec 14:10: the fiftieth BAU against Eurostat for the other calibration years (the gate covers 2019-2023):
  2020 165 of 534 cells within 5 % (transport 12 of 72: the model has no COVID year, Eurostat's transport -28 %),
  2023 123 of 539; 2019 349 of 532 (industry 49 of 139, its gap 479 TWh; the other sectors 73-84 %). Next big items:
  the 2020-2023 milestones on their statistics, industry's coefficients (the IND port, D11), NetZero clean.
- 11 Dec 13:26: fiftieth full solve: 37,430,516, gate 349 of 532 (best; 344), UC slack 12,673. NetZero on its base
  year (FIXBOH 2019) running on nic5 (`JRC_NetZero_v5-20261211-130901`).
- 11 Dec 12:30: fiftieth fast case: gate 344 of 532 (341), transport bioenergy 17 of 23 (14). The fiftieth BAU full
  solve runs on nic5 (`JRC_BAU_v5-20261211-121311`); NetZero's run folder ready with FIXBOH 2019, to be solved on it.
- 11 Dec 11:31: both fiftieth xl2times jobs failed: nic5's home over its 200k-file quota (the xl2times cache, 6.8k
  pickles, on top of miniforge3's 271k entries). The cache now on scratch (fork XL2TIMES_CACHE, v5_full.sh; the
  pickles moved, home 195k files; section 115). Both regenerations restarted.
- 11 Dec 11:15: resumed after a pause (4 Dec 17:40 - 11 Dec; the heartbeat cron ended after its 7 days): section 114
  committed, the fiftieth BAU and NetZero (FIXBOH=2019, SKIP_SOLVE=1) regenerations started (sections 110-114; the
  2019 biofuel floor at the share). Watchers: tmp/s110/after_regen.sh 50 (case_s50, the fast case on nic6) and
  tmp/s110/netzero_fixboh.sh (the BAU full solve on nic5 read into tmp/JRC_BAU_v5_s50_*, then NetZero on its result
  folder, read into tmp/JRC_NetZero_v5_s50_*).
- 4 Dec 17:40: NetZero's 2019 drifts from BAU's (foresight within the corridor; its 2019 UC slack): NetZero now on
  the BAU's base year, TIMES's FIXBOH (run_folder --fixboh, studio run --env TIMES_POINTS=..., v5_full.sh FIXBOH and
  SKIP_SOLVE; section 114, test). Fiftieth BAU and NetZero regenerating from one commit; NetZero solved after the
  BAU's full solve, on its result folder.
- 4 Dec 17:33: forty-ninth full solve (sections 110-112): 37,429,929, gate 344 of 532 (best; 337), dummies energy
  3,874 (7,848), materials 1,033 (4,212), demand 6,421, UC slack 12,726.
- 4 Dec 17:13: NetZero full solve (sections 104-111): 42,214,654.298873, the forty-eighth "BAU"'s objective exactly
  (section 113 confirmed); UC slack 45,115 (57,863): nuclear 2050-60, mechanical pulp 2050, primary aluminium
  2019-60, OCGT twins 2019, CH/LT centralised electricity, Ireland's interconnection; dummies Norway's ELCBFT 2060,
  calcined alumina, France's raw iron 2019. Gate 332 of 533.
- 4 Dec 16:48: the forty-eighth BAU full solve (42.21 M) solved NetZero's data: the cluster backend copied each run
  folder to studio/cases/<folder name>, BAU's and NetZero's are both `case`, and NetZero's upload replaced the files of
  the pending BAU job. Each run now has its own copy (cases/<run_id>/<case>; section 113, test); the forty-eighth's
  results renamed INVALID; the forty-ninth full solve (110-112) and NetZero's are sound (each read its own).
- 4 Dec 16:45: forty-ninth fast case (section 112): gate 341 of 532 (328); transport bioenergy 14 of 23 within 5 %
  (2), gap 53.8 -> 22.6 TWh. The 2019 biofuel floor at Eurostat's share (1.0, was 0.97): next regeneration.
- 4 Dec 15:50: transport's bioenergy (21 gate cells, 52.9 TWh) traced to the petrol blender's uniform floors (bio-ETBE
  7.6 % of the mass, counted whole as biofuel) and the E5 wall's cheap ethanol: 9 % bio everywhere (Italy 29.7 PJ
  against 1.3). The 2019 blend now two-sided on Eurostat (0.97-1.03 x), the floors from 2020 (section 112,
  `blending.py`, test). Forty-ninth regeneration running (`regen-v5-JRC_BAU`; then case_s49 and its fast case on nic6,
  tmp/s110/after_regen.sh); the forty-eighth full solve (nic5) and NetZero's (`JRC_NetZero_v5-20261204-153504`,
  sections 104-111, nic5) running, each with one watcher at 600 s.
- 4 Dec 15:45: forty-eighth fast case (sections 110-111): the dummy iron, Austria's coke-oven gas and the cooking
  dummies gone (fast dummies 8,326); gate 328 of 534 (329): industry's coal below the gate's old-convention statistic
  in AT, FI, ES, BE, Austria's other industries on the freed solids (section 111). The forty-eighth full solve runs on
  nic5 (`JRC_BAU_v5-20261204-153020`, case_s48); NetZero's xl2times on nic5.
- 4 Dec 14:53: forty-seventh full solve (nic5, section 109): 37,462,228, gate 337 of 533 (best so far; the
  forty-sixth 334), dummies 18,624, UC slack 12,758.
- 4 Dec 15:05: NetZero regenerating with sections 104-111 (`regen-v5-JRC_NetZero`, xl2times nic5, solve nic5); the
  forty-eighth BAU regenerating (`regen-v5-JRC_BAU`; then its case frozen as case_s48 and its fast case on nic6 by
  tmp/s110/after_regen48.sh); the forty-seventh full solve running on nic5. Read meanwhile: the high-quality paper
  dummies (BE, NO; 6,577 of IMPDEMZ) are the pulp mix: Belgium's chemical pulp held by its black liquor's fixed share
  in the paper heat (2.14 PJ, Eurostat's), the mix's share UC on slack: the IND port's pulp chain (mix, black liquor,
  trade). The nuclear life-extension slack in 2060 (BG, FR, SK): retrofits of 20 years bought in the 2040s outlive
  the licence path's 0 from 2052 (open).
- 4 Dec 14:45: the forty-sixth's dummy iron (MISRIR: AT, FI, FR, ES) traced to the corridor's industry solids: the
  other iron and steel processes burnt the template's solids (finishing mills' coke, the old balance's residual:
  Austria 28.3 PJ against FC_IND_IS_E's 6.8), which held the blast furnaces at 0.85-0.97; now on FC_IND_IS_E at
  their stock (section 111, test); their coke-oven gas likewise (Austria's dummy gas). The forty-eighth regeneration
  restarted with sections 110 and 111 (14:40).
- 4 Dec 14:25: the households' cookers with an EFF of 0 (Italy's, Croatia's, Slovakia's biomass: dropped by xl2times,
  their cooking on dummies) on JRC-IDEES's useful / final energy; the rebuilt RSD sheets also change the split of the
  heaters' output between stock and availability (same output by fuel; the committed sheets were not reproducible
  from the template), kept (section 110, test). Forty-eighth regeneration next.
- 4 Dec 14:08: forty-sixth full solve (nic6): 37,462,565, gate 334 of 534 (best so far), dummies 18,642, UC slack
  12,765 (section 110). The forty-seventh full solve runs on nic5.
- 4 Dec 14:02: forty-seventh fast case: gate 329 of 534, agriculture 44 of 56 (40), its gap 12 TWh (22).
- 4 Dec 13:52: the forty-sixth full solve runs on nic6 (its nic5 copy cancelled); forty-seventh regeneration done
  (13:41, section 109): its fast case queued on nic6, its full solve on nic5 only (case_s47; no race: one job).
- 4 Dec 12:29: the UK's and Norway's agriculture on a proxy's structure (France's, Sweden's) reconciled with their
  Eurostat totals (section 109, test). Forty-seventh regeneration next; the forty-sixth full solve racing.
- 4 Dec 12:24: forty-sixth fast case (agriculture's fuels): gate 325 of 535, agriculture 40 of 56 (25), its gap 22 TWh
  (55). Next: the UK's and Norway's agriculture split.
- 4 Dec 12:22: forty-sixth regeneration done (sections 105-107): its fast case on nic6; the forty-fifth full solve,
  queued over an hour on both clusters, cancelled (superseded); the forty-sixth's raced nic5/nic6 (case_s46).
- 4 Dec 12:04: forty-fifth fast case (aluminium): its floors without slack; gate 310 of 538 (without pipelines).
- 4 Dec 11:52: the forty-fifth fast case had not run: its watcher waited on `pgrep -f "fast_debug.sh ..."`, which
  matched the watcher's own command line (and the next one's): both waited forever. Restarted, the watchers now wait
  on a PID file. Forty-fifth fast case running; forty-sixth regeneration's xl2times on nic5.
- 4 Dec 11:22: forty-fifth regeneration done (aluminium, section 106): its fast case running, its full solve raced
  nic5/nic6 (case_s45); forty-sixth regeneration (agriculture's fuels, section 107) started.
- 4 Dec 10:59: the gate's transport without pipeline transport (the model has none; tying the compressors to its
  pipeline throughput was tried and reverted: 6-33 %); transport gap 163 -> 145 TWh (section 108; open for phase 2).
- 4 Dec 10:55: forty-fourth v5 solve 37.50 M (nic6): gate 320 of 541 (best; 302), agriculture 25 of 56.
- 4 Dec 10:35: agriculture's fuels reconciled with Eurostat (JRC-IDEES's gas includes biogas: Germany's 23.5 PJ now
  bioenergy; carriers scaled to FC_OTH_AF_E; section 107, tests). Forty-fifth regeneration (aluminium) running.
- 4 Dec 10:25: forty-fourth fast case (agriculture re-based): gate 296 -> 312, agriculture 9 -> 25 of 56 within 5 %,
  its gap 83 -> 55 TWh. Next: agriculture's biogas and biofuels (JRC-IDEES's gas and diesel include them).
- 4 Dec 10:22: forty-fourth regeneration done (section 105): its fast case running, its full solve raced nic5/nic6
  (case_s44); forty-fifth regeneration (section 106) started.
- 4 Dec 09:48: the aluminium routes on JRC-IDEES (Poland's Hall-Heroult, Greece's and Sweden's primary, no inert
  anodes), their floors lowered (section 106, test). Forty-fourth regeneration (section 105) running.
- 4 Dec 09:40: NetZero v5 solve 42.20 M (nic6): gate 296; UC slack 57,863 (aluminium and pulp structure floors,
  nuclear 2050-2060, the OCGT twins, Ireland from 2050), late dummies (Norway's ELCBFT 2060). Next: those.
- 4 Dec 09:21: agriculture's projection kept the 2010 Reference's level (Germany 33 PJ against 153): re-based on
  JRC-IDEES/Eurostat 2019 (section 105, test). Forty-fourth regeneration next.
- 4 Dec 09:14: forty-third v5 solve 37.44 M: gate 302 of 540, 2019 dummies 6.96 PJ, UC slack cost 12,789 (Italy's
  floors gone). Next: agriculture (9 of 56 cells within 5 %), the dummies and slack left; NetZero's full solve racing.
- 4 Dec 09:08: NetZero v5 regenerated: fast case 297 of 541, dummies as BAU's, one slack of its own (the OCGT
  low-availability twins UC, 1.8 in 2019); its full solve raced nic5/nic6 (case_nz1).
- 4 Dec 08:46: the CÉCI administrators' request (too many ssh connections through gwceci): ssh multiplexed for
  gwceci, nic5, nic6 (checked), `require_mux` in the scripts, polls every 5-10 minutes (section 104,
  docs/data/clusters.md).
- 4 Dec 08:20: NetZero v5 regeneration started (the first since 2 Dec: sections 71-103 in it; the gate needs both
  cases), its fast case after.
- 4 Dec 08:18: forty-second v5 solve 37.44 M (nic5): gate 302, Ireland's interconnection slack gone, nuclear only 2060
  (UC slack cost 40,608 -> 16,001). Forty-third full solve racing.
- 4 Dec 08:10: the UK's LPG vehicles' slack traced to its template fleet (2.4 x its demand): the UK's, Norway's,
  Switzerland's transport on Eurostat is open (as their households, section 82).
- 4 Dec 08:09: forty-third fast case: Italy's steel floors without slack (UC slack 4,422); left Finland's chemicals
  and the UK's LPG vehicles. Forty-second full solve running on nic5, forty-third's raced nic5/nic6 (case_s43).
- 4 Dec 07:11: forty-second fast case: base year unchanged (296), UC slack 7,626; Italy's steel share floors lowered
  with the routes (section 103, test). Forty-second full solve racing.
- 4 Dec 06:53: forty-second regeneration done (06:42, section 102): its fast case and its full solve queued (the full
  solve raced nic5/nic6 on case_s42).
- 4 Dec 05:59: UC slack: the reactors' extension path in steps (Bulgaria, Romania, Slovenia), Ireland's
  interconnection weight inside its table (section 102, tests). Forty-second regeneration next.
- 4 Dec 05:55: forty-first v5 solve 37.48 M (nic6), gate 302 of 541, industry gap 454 TWh (508), 2019 dummies 6.95
  PJ (8.6). Next: the UC slack left (Ireland's interconnection, the nuclear life extensions, Italy's steel floors).
- 4 Dec 05:20: forty-first fast case (sections 100-101): gate 296 of 541, industry gap 437 TWh (484), dummy iron
  1.2 Mt (8.5), UC slack 8,871 (20,758; the wind's gone). Full solve raced nic5/nic6 (case_s41).
- 4 Dec 04:28: the thirty-ninth and fortieth full solves cancelled, superseded (the thirty-ninth's nic6 copy had
  just started); forty-first regeneration (sections 100-101) running, its fast case after.
- 4 Dec 04:25: fortieth fast case (steel routes): gate 294, industry gap 484 TWh (491), but 8.5 Mt of dummy iron:
  the furnaces capped by the corridor's old-convention solids and their 2010-era coefficients. Corridor's industry
  solids FC_IND_E + TI_BF_E, the furnaces' coke and coal per tonne from TI_BF_E, overrides of tables' constants
  now written (section 101, test). Forty-first regeneration (sections 100-101) next.
- 4 Dec 03:57: UC slack: the wind fleet of 2000 on the 2000 vintage (the 1970-1990 shares were dead or retired in
  2020: Germany 51.1 GW against 54.2), the onshore potentials at half the existing fleet (section 100, test).
  Fortieth regeneration (steel routes) running; the thirty-ninth full solve queued on both clusters.
- 4 Dec 03:40: thirty-ninth fast case (sections 95-97): dummies' cost energy 8,049 -> 3,737, materials 4,857 -> 593
  (pulp, Romania's coke-oven gas, services' heat gone); gate 300 -> 292 (cells at the 5 % edge; Sweden's services' oil
  1.22: the national blend share). Thirty-ninth full solve racing; fortieth regeneration (steel routes) running.
- 4 Dec 03:30: IND template mapped for its port (section 99); the steel routes on JRC-IDEES (Germany 55 % electric
  against 30 %, Austria without blast furnace): Germany's blast-furnace iron 12.7 -> 22.1 Mt, Austria's 0 -> 6.2
  (`ind.route_overrides`, test). Thirty-ninth regeneration done (03:06): full solve queued on nic5, fast case
  running; fortieth (section 99) next.
- 4 Dec 03:15: the unmet paper (Belgium 0.67 Mt, Norway 0.62) traced to the black-liquor loop: the paper boilers'
  fixed Eurostat fuel shares against the template's pulp mix (section 98): for the IND port, with section 95.
- 4 Dec 03:00: thirty-eighth v5 solve 37.46 M (nic6), gate 304 of 541 (best; 289), services 88 of 113 within 5 %
  (71), their gap 82 TWh (120); 2019 dummies 8.6 PJ (9.8); Romania's import slack gone. Thirty-ninth regeneration
  (sections 95-97): xl2times on nic5.
- 4 Dec 02:35: thirty-eighth fast case (trade, services): gate 300 of 541 (282), services 88 of 113 within 5 % (71),
  their gap 82 TWh (120); Romania's slack and services' dummies gone. Sweden's and France's small services' heat
  dummies: liquid biofuels now with the oil devices, the buildings' corridor counts them the same (section 97,
  test; corridor rerun on the 37th solve). Thirty-eighth full solve raced nic5/nic6 (case_s38); thirty-ninth
  regeneration (sections 95-97) next.
- 4 Dec 02:15: Romania's coke-oven gas dummy: the fork dropped a region's 0 INPUT where the template's default is
  of another year (2010 column, 2019 base): fixed (fork 452b962, test; section 96). In the thirty-ninth
  regeneration with sections 95-96.
- 4 Dec 02:00: thirty-seventh v5 solve 37.39 M (nic6), gate 289 of 542 (best; 254), households 117 of 140 within 5 %,
  their gap 62 TWh (145); 2019 dummies 9.8 PJ (pulp, Romania: fixes in the 38th-39th). The race's loser was left
  queued on nic5: `studio stop` only interrupts a running solver, a queued job needs `stop --hard` (cancelled).
- 4 Dec 01:55: pulp experiments read (section 95): the caps alone remove the pulp dummies (gate 280); the JRC-IDEES
  mix cuts the industry gap 497 -> 458 TWh (Germany's and Italy's bioenergy) but stalls on the black-liquor chain,
  left to the IND port. `paper.py`: recovered-paper caps on the 2019 need (test). In the thirty-ninth regeneration.
- 4 Dec 01:45: the thirty-seventh full solve runs on nic6 (nic5 expected 07:00; its copy stopped). Pulp traced:
  no pulp trade, the template's fixed pulp mix (Austria 85 % recycled) against 2005 recovered-paper caps (AT, CZ,
  DE, HU, SK); virgin pulp far from JRC-IDEES (Germany 9.6 Mt against 2.3, Finland 4.9 against 11.6). Two fast
  experiments on nic6: `_pulpcap` (caps to the 2019 need) and `_pulp` (virgin pulp on JRC-IDEES, recycled the rest).
- 4 Dec 01:25: the thirty-seventh full solve still queued on nic5 (priority) after 27 min: a copy raced on nic6
  (`JRC_BAU_v5-20261204-012227`, case_s37), the first to start kept. Thirty-eighth regeneration: xl2times queued on
  nic5 (job 11469179).
- 4 Dec 01:10: thirty-seventh case's fast solve (device efficiencies, section 92): gate 282 of 542 (246), households
  116 of 140 within 5 % (79), their gap 74 TWh (151); dummies: pulp 2.4, Romania's CHP gas 0.9 and services' heat.
  Thirty-seventh full solve on nic5 (case frozen as case_s37); thirty-eighth regeneration (sections 93-94) running.
- 4 Dec 01:02: the services' JRC-IDEES reconciled with Eurostat by country and carrier (Romania's oil 2.8 x, the
  cause of its services dummies; France's 2.3 x; section 94, tests); dwellings now after com. Thirty-seventh
  regeneration done at 00:55: full solve on nic5 (job 11469169), fast case submitted; thirty-eighth next.
- 4 Dec 00:47: the trade with the countries outside the model on Eurostat's partner flows (Romania's 2019 imports
  31.7 PJ from the 2010s' projections, Eurostat 7.5; 7 new partner processes; Russia and Belarus 0 from 2025;
  section 93, test). In the thirty-eighth regeneration, after the thirty-seventh's fast case.
- 4 Dec 00:40: thirty-sixth v5 solve 37.42 M, gate 254 of 544 (best; 237), households 82 of 140 within 5 % (65),
  their gap 145 TWh (183); 2019 dummies 9.8 PJ; UC slack: Romania's import cap 11.3, Ireland's interconnection 5.7.
  Thirty-seventh regeneration (section 92) on nic5, its fast case next.
- 4 Dec 00:13: the households' device efficiencies on JRC-IDEES (heat pumps, water heaters, cookers: the households
  burned more fuel than Eurostat for the same useful energy; section 92). Thirty-seventh regeneration next;
  thirty-sixth full solve racing on nic5/nic6.
- 4 Dec 00:08: thirty-sixth case's fast solve: gate 246 (230), the households' electricity within 5 % in 22 of 27
  countries (8); dummies 9.5 PJ. Thirty-sixth full solve on nic5.
- 3 Dec 20:19: thirty-first v5 solve 37.39 M (lowest so far), 2019 dummies 35.2 PJ (the UK's 26, fixed in the 32nd),
  gate 197; households' gap 261 TWh (325). Thirty-second regenerating (sections 85-86).
- 3 Dec 20:22: thirty-second case's fast solve: 2019 dummies 8.5 PJ (lowest), Norway's households on Eurostat; the UK's
  electricity 0.82 (the heaters' headroom lets the dear fuel give way; section 87). Thirty-second full solve on nic5.
- 3 Dec 20:27: the UK's and Norway's water heaters and cookers scaled both ways, missing fuels seeded (the UK's
  biomass water heaters; section 88). Thirty-third regeneration after the thirty-second full solve.
- 3 Dec 21:22: thirty-second v5 solve 37.34 M (lowest), 2019 dummies 9.0 PJ, gate 199. The households' electricity low
  across countries (the heaters' 5 % headroom let the cheap fuels take it): headroom 1 %, both ways everywhere;
  the UK's and Norway's water heating and cooking rows mapped by dwelling process (section 89). Thirty-fourth
  regeneration running.
- 3 Dec 22:20: thirty-fourth case's fast solve: gate 229 (196), households 63 of 140 within 5 % (29); dummies 12.5 PJ
  (dwelling groups short at 1 % headroom): devices fitted to fuels and dwelling groups (section 90). Thirty-fifth
  regeneration next; thirty-fourth full solve on nic5.
- 3 Dec 22:56: every country's lighting and appliances on JRC-IDEES, appliance by appliance (Hungary's were 0.70 x,
  France's 1.21 x; section 91). Thirty-fifth regenerating (section 90), thirty-fourth full solve on nic5.
- 3 Dec 23:11: thirty-fourth v5 solve 37.39 M, gate 237 of 544 (best; 199), households 65 of 140 within 5 %, gap 183
  TWh; thirty-fifth fast: 230, dummies 9.5 PJ. Thirty-sixth regeneration (appliances, section 91) next.
- 3 Dec 19:33: the UK's and Norway's appliances on Eurostat, the appliance projection from the base year's demands
  (Switzerland's 2020 jump gone; section 86). Thirty-second regeneration (sections 85-86) next.
- 3 Dec 19:29: thirty-first case's fast solve: the UK's household gas 293 TWh (279), but 26 PJ of its space heat short:
  the weather adjustment (0.915 in 2019) now in `outside.py`'s target (section 85). Next: the UK's and Norway's
  appliances on Eurostat (Norway's 61 PJ against 35). Thirty-first full solve on nic5.
- 3 Dec 18:34: thirtieth case's fast solve: gate 196, the UK's electricity and bioenergy on Eurostat, but its space
  heat partly a dummy and its gas 1.25 x: the space heaters' efficiency is EFF x ACTFLO (0.68 for the UK's gas),
  fixed in `outside.py` (section 84). Thirty-first regeneration running.
- 3 Dec 17:36: the UK's and Norway's households on Eurostat's end uses (`outside.py`, section 82): Norway's space heat
  56 -> 118 PJ, its cooking 18 -> 2.5, the UK's water heating and cooking down; their devices calibrated like the
  EU-27's. Thirtieth regeneration next (sections 79, 81, 82).
- 3 Dec 17:29: twenty-ninth v5 solve 37.63 M (Malta's heat-pump slack, fixed), 2019 dummies 11.3 PJ, gate 199 of 545;
  solar water heaters without headroom (section 81). Next: the UK's and Norway's household demands on Eurostat's
  end uses (section 80; the stock x per-dwelling input is 2 x the model's demand, to understand first).
- 3 Dec 17:23: the gate's gaps by sector (section 80): industry 505 TWh (52 of 139 cells), households 325 (31 of 140;
  the UK's gas 344 vs 279), services 120, transport 163, agriculture 83. The UK's and Norway's households keep
  2010 inputs: their demands and devices to Eurostat's end uses (nrg_d_hhq) next; then the IND port (D11).
  Twenty-ninth full solve on nic6 (job 138996).
- 3 Dec 16:40: twenty-ninth case's fast solve: 2019 dummies 10.8 PJ (19.8), Cyprus, Greece, Slovenia, Italy, Malta clear;
  Malta's seeded heat pumps over its capacity caps (66 units of slack): seeded at the median availability now
  (section 79). Left: Romania, Norway, pulp, Switzerland's services, industry's process heat. Twenty-ninth full
  solve on nic5 (job 11467821).
- 3 Dec 16:32: industry's corridor on Eurostat alone tried on the fast case and rejected (dummies 19.8 -> 24.8 PJ,
  materials short; section 78): industry's calibration belongs to the IND port (D11); Germany's industry coal is at
  half of Eurostat's in the gate. Twenty-ninth regeneration running.
- 3 Dec 15:55: twenty-eighth v5 solve 37.44 M (27th: 37.77), 2019 dummies 20.0 PJ (72.5), gate 203 of 545 (best so far);
  slack: Romania's import cap 11.3, Ireland's 15 % interconnection target 5.7 (phase1.md section 75). Twenty-ninth
  regenerating (sections 76-77; xl2times nic5 job 11467758), the fast loop after it.
- 3 Dec 15:27: next batch ready (sections 76-77): the existing fleet's availability caps raised to 1.1 x 2019's capacity
  factors (they were 2010's; Cyprus's power short); the households' water heaters and cookers with 5 % headroom,
  heat pumps seeded where JRC-IDEES has them and the template none (Greece, Slovenia, Croatia, Cyprus...). Open:
  pulp (stocks, import), Romania's industry, Norway's electric heating, the residual-load twins on islands.
  Twenty-eighth full solve running on nic5 (job 11467685); twenty-ninth regeneration next.
- 3 Dec 14:52: twenty-eighth BAU regenerated (sections 72-74); its fast case (7 min end to end): 2019 dummies 19.8 PJ
  (71.6 on the twenty-seventh), grid trade back (1,757 PJ of line flows), gate 195 of 544 (fast). Left: Romania's
  industry over-consuming (electricity 1.19, gas 1.16, coal 1.37 x Eurostat; its import cap takes 8.8 PJ of slack),
  Cyprus's power short all year (value 1,946), pulp 2.3 PJ, small cooking and water-heating stocks (C03), space
  heat in Greece, Slovenia, Norway, Malta. Full solve on nic5 (job 11467685).
- 3 Dec 14:07: twenty-seventh v5 solve 37.77 M (26th: 37.81), gate 193 of 545; its 2019 against the fast case on the same
  DD: dummies 72.5 vs 71.6 PJ, 435 of 514 gate cells within 1 %, 466 within 5 % (phase1.md section 71). Twenty-
  eighth regenerating (xl2times nic5 job 11467576); the fast loop follows it automatically.
- 3 Dec 10:10: twenty-sixth v5 solve 37.81 M: energy dummies 0.16 M, households' mix near Eurostat, ambient
  heat 0.86; the biomass cap dropped (heaters do it), corridor on this solve (section 70). Twenty-seventh BAU next.
- 3 Dec 14:03: electricity trade was blocked by the residual-load method once its slack was priced (imports counted
  as variable supply; 169 PJ of grid flows in 2019 against 1,465 PJ of Eurostat imports): UC_VAR4_IMP dropped and
  the trade calibrated on Eurostat 2019-2023 (`trade.py`; section 74; fast experiment: Switzerland's dummies gone,
  2019 dummies 43.6 -> 28.1 PJ). Twenty-eighth BAU regenerating with sections 72-74 (`regen-v5-JRC_BAU`, light
  unit; heavy steps capped). Twenty-seventh solving on nic6 (fidelity check of the fast case on the same DD).
- 3 Dec 13:37: fast debugging loop built and verified (section 71: the v5 case cut to 2019-2020, 4 min on 16 cores
  against 57 min on 40; UC slack the full solve's). First reading: the Nordic space-heat dummies are the
  winter peak's 8.37 % share inherited by the 12 countries without an observed peak (section 72, `loadcurve.py`;
  fast experiment 71.6 -> 43.6 PJ of dummies), Croatia's are its wood, outside the wood trade (section 73,
  `biomass.py`). Twenty-seventh BAU solving on nic6 (job 137565, its case frozen in tmp/v5/JRC_BAU/case_s27);
  twenty-eighth regenerating with both fixes (`job-v5-JRC_BAU`). Next: the fast case on it; CH's services.
- 1 Dec 09:00: ninth v5 solve 39.25 M (UC slack 0.27 M; gate 147 of 557 cells within 5 %; phase1.md section 30).
  v5 NetZero chain running (nic5 job 11455171). Since: the gate's measure counts industry's autoproducer fuel
  (Eurostat's convention), and the heat and gas calibration bounds are re-based on Eurostat 2019/2020/2023 (industry
  bought 374 PJ of derived heat in Germany's 2019 against 179). That BAU regeneration was infeasible: the fleet's
  2010 availabilities, fixed, forced the CHP heat; now upper bounds. Regenerating (nic5 job 11455531) (phase1.md
  section 31). The first v5 NetZero solves: 44.68 M (UC slack 1.05 M: electrolyser floors, now from 2023; services'
  district-heat floors; section 32).
- 1 Dec 07:30: eighth v5 solve 39.72 M (UC slack 0.64 M, gate 148 of 557 cells). Next regeneration: pumped
  storage's storage part and potential, coal cap from 2023, trade calibration dropped, non-EU car sizes from 2020
  (phase1.md section 29).
- 1 Dec 05:45: seventh v5 solve 41.06 M (UC slack 1.27 M, gate 148 of 558 cells). Next regeneration running (nic5
  job 11454896): LOWAF companions' life 1, Sweden's district-heat forecast dropped (phase1.md section 28).
- 1 Dec 03:50: sixth v5 solve 53.10 M (gate table 151 of 558 cells within 5 %). Next regeneration with share UCs on
  the model's base year, vehicle fuel caps from 2019, old dwelling paths through 2019 (phase1.md section 27).
- 1 Dec 02:30: fifth v5 solve 55.15 M (68.21 before; gate table 122 of 555 cells within 5 %). Next regeneration
  running (nic5 job 11454637) with: corridor anchored on the model's base year, policy targets from 2020, district-heat
  shares and car size shares from 2019 (phase1.md sections 24-26).
- 1 Dec 01:10: the narrowed base-year rule solves to 68.21 M (no more dummy wood); the building demands now start
  from the 2019 stock (dwellings.py, phase1.md section 23). UC re-base started (`model/v5/uc_rebase.csv`, applied by
  run_folder; section 24): heat-pump minima and gasoline-car shares lose their pre-2019 points, adequacy and minimum
  dispatchable share apply from 2020, car size shares from the 2019 fleet (tra.py). v5 regenerating (02:05, nic5 job
  11454449). Before: v5 BAU solved (1 Dec 00:00,
  nic6): 82.85 M, the base year 2019 on dummies (wood, dwellings, biomass, heat-pump and
  power-calibration UCs): what the published model built in 2011-2016 has no 2019 stock in v5 (phase1.md section
  22). Gate table: 119 of 556 cells within 5 %. Experiment running: `JRC_BAU_v5_inv` (investment allowed in 2019,
  nic6 job 133032).
- Tools for reading each solve: `datapipe.diagnose <case>` (dummies, UC slack, first-period investments, dumped
  energy, costs) and `datapipe.validate <case> --carriers --year 2019` (the gate's table: 78 of 573 cells within 5 %
  on the first, buggy v5 solve).
- Next: read that solution (dummies, UC slack at its price, where the 2015 corridor binds; the base year's
  aggregates against Eurostat 2019 = the calibration gap), then calibrate the base year and re-base the 2010-calibrated UCs on 2019 (UC_CO2_CARS, the
  CO2TARGET 2030 UCs, UC_VAR4_IMP, adequacy, refineries, DAC, synthetic fuels), bunkers and materials, the projections
  of D3 and D5, the Python ports of RSD/COM/IND (D11).
- Local machine: heavy jobs only through `scripts/capped.sh` (MemoryMax 8G, no swap, 2 GB log cap, one at a time;
  verified to OOM-kill at the limit); cluster pipelines as systemd user units (they survive a Claude restart).

## Open differences (AT, BE, NO test, patch 26: 143,421 of 143,467 published values the same, none different)

- IMPNRGZ (Veda's dummy energy import): its NCAP_TLIFE 10, NCAP_AFA UP 0.2 and FLO_DELIV of electricity are not
  written (the wildcards are resolved before the dummy imports' flows exist). No effect: the dummy import is used
  the same in both solutions (activity cost 105,113 published, 105,127 regenerated).
- FLO_EMIS of 2006 of SubRES_10's industrial processes (INDCO2P, INDCXFN): equal to the 2010 values that are
  there, so no effect.
- VDA_FLOP of 1 on a few synthetic-fuel outputs (SYNMTAH, BIOMTAH), FLO_BND on flows outside the topology,
  PRC_RESID end-of-life zeros: no effect on the model.
- Fixed since: RPT_OPT (patch 26: the run-file switches, Cost_NPV in the results again).

## Log

- 30 Nov 19:30-20:10: v5 BAU read (dummies 2 %: residential cooling); cause traced to the coolers' capacity and
  SubRES_30's UPD; `cooling.py` builder, test; v5 BAU regenerating.
- 30 Nov 10:00-11:10: patch 30; phase 1: TRA, demand rescaling, prices, power fleet, base-year switch and the v5 build
  chain (`build_v5.sh`, `base_v5.sh`, `v5_full.sh`); smoke tests on AT/BE/NO.
- 30 Nov 09:00-10:00: after a restart, patch 29 (zero INPUT/OUTPUT, TFM_AVA flows) validated on AT/BE/NO, full runs
  submitted; NetZero patch 28 solved (54,553,655). Evaluator on LibreOffice, RSD v5 built in 35 s.
- 30 Nov 00:20-08:50: a pycel RSD build logged 55 GB and swapped the machine; the desktop app wedged until a restart.
- 29 Nov, morning: full regenerations 99.9 % of the values; BAU infeasible in presolve. Causes fixed one by one:
  trade parameter order (patch 14-15), ESR bunker term (16-17), Attrib_Cond over the whole case (18).
- 29 Nov 13:00: patch 19 (UC slack in COM_GRP). First feasible regenerated BAU: 39,568,541 (15.8 % low).
- 29 Nov 13:30-14:10: cost comparison with the published run → patches 20-25 (own-workbook conditions, commodity
  conditions, COST as ACT_COST, CEFF on default groups, emission outputs in wildcards, CEFF updates leave EFF,
  all-zero emission flows). AT/BE/NO: no different value left. Each with a regression test (18 in the fork).
- 29 Nov 14:07: full BAU and NetZero regenerations with patch 25 on nic5.
- 29 Nov 14:40: patch 26 (RPT_OPT); the 2006 emission factors and IMPNRGZ attributes checked: no effect.
- 29 Nov 14:50: full runs, patch 25: no different value left in either case; solves queued on nic6.
- 29 Nov 15:05: patch 27 (BY_Trans conditions), patch 28 (trade-link flows for wildcards).
- 29 Nov 17:40: phase 1, SUP builder (`datapipe/build/sup.py`): coal mining and coke ovens reproduced exactly,
  pipelines except LT/LV, where the template divides by Moldova's supply (a MATCH bug).
- 29 Nov 17:00: solves wait in nic6's queue (start ~20:30); phase 1 started: template anatomy
  (`scripts/template_anatomy.py`, `docs/data/phase1.md`).
- 29 Nov 15:50: patch-25 BAU solved to 36.80 M: the include order of the run file, not the data (fixed).
- 29 Nov 15:35: patch 28 (trade-link flows for wildcards, on the link's side; NetZero's UCE_LimitAll terms);
  full runs with patches 26-28 submitted.
- 29 Nov 14:45: phase 0 (c) pipeline: DESNZ (DUKES 1.1, UK balance 1998-2025) and World Bank (GDP, population,
  37 regions) fetchers, in Snakemake; `snakemake -c2 data --forceall` runs all 18 steps.
