# Phase 0 progress log (autonomous run)

The working log of phase 0 (`docs/data/plan.md`, notes in `docs/data/phase0.md`): what the goal is, where it
stands, what runs right now and what comes next. Read this first when resuming (after a pause, a usage limit or a
wake-up): it is kept current after every step.

## Goal (the phase-0 gate)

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

- nic5 jobs 11448140 (BAU) and 11448141 (NetZero), xl2times at patch 25, started 14:07; their chains
  (`tmp/regen/after_bau.log`, `tmp/regen/after_nz.log`) submit the nic6 solves when they end.
- Next: read both objectives; if a gap remains, compare costs by process with the published run
  (`./studio.sh fetch`, then the Cost_* comparison of 29 Nov) and fix the cause in the fork.

## Open differences (AT, BE, NO test, patch 25: 143,410 of 143,467 published values the same, none different)

- IMPNRGZ (Veda's dummy energy import): its NCAP_TLIFE 10, NCAP_AFA UP 0.2 and FLO_DELIV of electricity are not
  written (the wildcards are resolved before the dummy imports' flows exist).
- RPT_OPT (11 reporting switches) missing: no Cost_NPV in the regenerated results (reporting only).
- FLO_EMIS of 2006 of SubRES_10's industrial processes (INDCO2P, INDCXFN): the 2010 ones are there.
- VDA_FLOP of 1 on a few synthetic-fuel outputs (SYNMTAH, BIOMTAH), FLO_BND on flows outside the topology,
  PRC_RESID end-of-life zeros: no effect on the model.

## Log

- 29 Nov, morning: full regenerations 99.9 % of the values; BAU infeasible in presolve. Causes fixed one by one:
  trade parameter order (patch 14-15), ESR bunker term (16-17), Attrib_Cond over the whole case (18).
- 29 Nov 13:00: patch 19 (UC slack in COM_GRP). First feasible regenerated BAU: 39,568,541 (15.8 % low).
- 29 Nov 13:30-14:10: cost comparison with the published run → patches 20-25 (own-workbook conditions, commodity
  conditions, COST as ACT_COST, CEFF on default groups, emission outputs in wildcards, CEFF updates leave EFF,
  all-zero emission flows). AT/BE/NO: no different value left. Each with a regression test (18 in the fork).
- 29 Nov 14:07: full BAU and NetZero regenerations with patch 25 on nic5.
