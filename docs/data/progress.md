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
| 0 | workbooks as text, xl2times regenerates the published model, pipeline skeleton, validation | regenerated BAU and NetZero = published DD content and objective; `snakemake data` from nothing | in progress (below) |
| 1 (`docs/data/phase1.md`) | base year 2019 (B1-B8), milestones 2020-2023/24 calibrated, driver-based demands (C1-C3), prices (G1), 2030/2040/2050 policy (H2, H3, H5, H6) → scenarios v5 BAU and NetZero | 2019-2023 within a few % of statistics by sector, fuel, country; checks clean; solved without dummies or penalties | started: template anatomy; SUP builder reproduces the template (1 template bug found) |
| 2 | technologies (D1-D9), potentials (E1-E5), trade and grid (G3, G4), transport standards (H4), other UCs (H7) | each change run and explained | to do |
| 3 | time resolution and VRES integration (F1-F3) | strategy to be decided | to do |

## Phase 0 gate

The model rebuilt from the Veda workbooks (`model/veda/`, xl2times fork `ises-eu-times`) must be the published one:

| Case | Published objective (TIMES-OS + Gurobi) | Regenerated | Status |
|---|--:|--:|---|
| JRC_BAU | 47,007,790.077 | 39,568,541 (patch 19) | patches 20-25 running |
| JRC_NetZero | 54,575,413.099 | not solved yet | patches 20-25 running |

Done when both regenerated cases solve to their published objective within solver tolerance (rel. diff. < 1e-6, as
`studio verify` reports), and the remaining DD differences are explained in `docs/data/phase0.md`.

## How a full check runs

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

- Patch-25 BAU solve: sub-optimal stop (numerical trouble) at 36,800,597, every region at 0.78-0.80 of its
  published objective while the undiscounted costs (Cost_Act, Cost_Flo, Cost_Fom, Cost_Inv) match within 1 %:
  a uniform 1.05^-5, i.e. discounted to 2010 instead of 2015. Cause: `run_folder.py` put `output.dd` before
  TIMES's declarations (`initsys.mod`, `initmty.mod`), where the reference reads its timeslices only; data read
  there (G_DYEAR) is reset. Fixed (the DD files at the reference's own include points, with a test);
  36,800,597 x 1.05^5 = 46.97 M vs 47.01 M published.
- Patch-25 NetZero solved: 42,514,872 (include-order bug too): x 1.05^5 = 54.26 M vs 54.58 M published (-0.6 %,
  before patches 26-28).
- Patch 28, full: BAU 1,525,698 of 1,526,163 values the same, NetZero 1,543,529 of 1,543,994, none different
  in either; BAU peak memory 75.4 GB again.
- Running: solves with the fixed run file queued on nic6 (`JRC_BAU_regen-20261129-163827`, job 128294;
  `JRC_NetZero_regen-20261129-161253`, job 128288); nic6 is full, starts estimated ~21:45-22:00. nic5 has Gurobi
  13.0, Julia 1.11, Python 3.11 but no TIMES-OS yet: a second solve site to set up for phase 1's many runs.
- Next: the patch-28 objectives, which should now match (solves expected to start ~19:00).
- Meanwhile, phase 1 (`docs/data/phase1.md`): `model/v5/` overlay and its table writer; SUP builder
  (`datapipe/build/sup.py`): mining, extraction, coke ovens, pipelines reproduced from the template's dump, then
  written from Eurostat 2015-2019, with the flexible refinery's shares; ELC builder (`datapipe/build/elc.py`):
  district heating reproduced (1,107 values) and written for 2019-2023; JRC-IDEES 2023 reader; AGR builder
  (844 values reproduced, 2019 written). RSD: the template evaluated by its own formulas (pycel; every template's
  Veda-table formulas reproduced), JRC-IDEES 2023 mapped into its 1,863 input cells; its circular reference
  (dwelling stocks scaled to the heating stock) iterated to a fixed point. Next: COM, then TRA, IND.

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
