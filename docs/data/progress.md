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
| JRC_BAU | 47,007,790.077 | 46,979,268.81 (patch 28, −6.1e-4) | patch 29 running |
| JRC_NetZero | 54,575,413.099 | 54,553,655.41 (patch 28, −4.0e-4) | patch 29 running |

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

- Patch 28 solved: BAU 46,979,269 (−6.1e-4), NetZero 54,553,655 (−4.0e-4). The gap: 385 extra input flows in the
  regenerated BAU (zero-valued INPUT rows made flows, and a SubRES process switched off by TFM_AVA kept its SubRES
  flows); Scen_EmisCO2's ETS factors (Pset_CI) and the 0.12 industry discount rate followed them, and the fuels
  were usable. Patch 29 (fork 97afecf, tests): an INPUT/OUTPUT of 0 is no flow on that side; TFM_AVA 0 drops the
  module's flows. AT/BE/NO: 143,422 of 143,467 values the same, none different; the 39 extra flows left there are
  an artifact of the 3-region subset (share rows with values only in other countries look like declarations).
- The BAU regeneration on nic6 ran out of memory (104 GB): xl2times sized its pools by the node's 384 CPUs (192
  workers with a copy of the data each). Fixed in the fork (73c5d20: allocated CPUs, at most 8 workers; test).
- Running (systemd user units, survive a Claude restart): full regenerations with patch 29, BAU on nic6 (job 130086),
  NetZero on nic5 (job 11449181); `after-JRC_BAU-p29`, `after-JRC_NetZero-p29` fetch, build the run folders, solve
  on nic6 and compare (`tmp/after_<case>_p29.log`, `systemctl --user status after-*`).
- Phase 1: the template evaluator now recalculates with LibreOffice (pycel dropped: it ignored OFFSET targets; see
  `docs/data/phase1.md` section 6); RSD, COM and IND v5 written (2019 from JRC-IDEES 2023 and nrg_bal_c; `datapipe/build/{rsd,com,ind}.py`), by
  LibreOffice recalculation: an interim step and the reference for their Python ports (decision D11: the final model
  is CSV + Python only). Transport built in Python (`tra.py`: road, rail, aviation, navigation, bunkers from JRC-IDEES 2023;
  new base-year BEVs; aviation freight's swapped intra/extra-EU fixed). Base-year switch written (`settings.py`, fork 1914006 reads ~Milestoneyears; `build_v5.sh`), first
  v5 smoke test on AT, BE, NO solved (1.13 M); demand projection rescaled to the 2019 levels (`demand.py`,
  interim C1); COM appliance stocks fixed (penetration rates had been read). v5 smoke test solves on the right periods (run file
  milestones fixed); prices from 2019 (`prices.py`, World Bank) removed the oil arbitrage (2.15 M); still demand
  dummies for a few demands and UC slack on 2030 CO2 targets and UC_VAR4_IMP. Power fleet from JRC-IDEES 2023 PowerGen (`powerplants.py`, B3). Next: re-basing 2010-calibrated constraints, the unmet demands one by one. Then B4 stocks; the base-year switch; then the Python ports of RSD/COM/IND.
- Local machine: heavy jobs only through `scripts/capped.sh` (systemd-run, MemoryMax 8G, no swap, 2 GB log cap, one at
  a time; verified to OOM-kill at the limit) (the desktop app wedged
  after 8-14 GB jobs on 28-30 Nov; crash investigation of 30 Nov).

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
