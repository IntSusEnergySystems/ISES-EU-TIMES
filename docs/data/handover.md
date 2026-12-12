# Handover: the JRC-EU-TIMES update, end of the autonomous run of 29 Nov - 12 Dec 2026

What this is: the state of the update of JRC-EU-TIMES (the user's goal, 29 Nov 2026: "a fully updated, working
version of jrc-eu-times with up-to-date data, a new base year and all the bugs or gaps solved, ready with the
original scenarios and the possibility to adapt them for policy advice"), how to run it, and what comes next. The
plan is `docs/data/plan.md` (phases 0-3, decisions D1-D12); the detailed notes are `docs/data/phase0.md` and
`docs/data/phase1.md` (sections 1-137); the running log is `docs/data/progress.md` (newest first, section "Now").

## 1. Where it stands

| Phase | Status |
|---|---|
| 0: the published model rebuilt from the Veda workbooks (CSV + the xl2times fork) | **gate met** (30 Nov): BAU and NetZero regenerated and solved to the published objectives (-6.4e-9, +5.4e-10) |
| 1: base year 2019, calibration years 2023 and 2025 (D12), demands, prices, 2030-2050 policy | **in progress**: BAU and NetZero (v5) solve; 2019 two thirds of the gate's cells, 2023/2025 a quarter (below) |
| 2: technologies, potentials, trade and grid, other UCs | to do |
| 3: time resolution and VRES integration | to do (strategy to be decided) |

The updated model is `model/v5/` (an overlay on `model/veda/`, the published workbooks as CSV), built by the Python
builders of `datapipe/build/` (`all.py` runs them in order), read by the xl2times fork (`xl2times/`, branch
`ises-eu-times`) into DD files and solved with TIMES-OS + Gurobi on the CÉCI clusters through the studio
(`./studio.sh`). Milestones (D10, revised by D12): 2019, 2023, 2025, 2030, 2035, 2040, 2045, 2050, 2060; periods
2019-2021, 2022-2024, 2025-2027, then 5 years. `datapipe/build/settings.py` CALIBRATION `{2019: 2019, 2023: 2023,
2025: 2024}` says which statistics' year each calibration milestone is held to.

The last full solves (12 Dec 2026; s59, the latest, is the model as committed):

| | BAU s59 `JRC_BAU_v5-20261212-205449` | NetZero s59 `JRC_NetZero_v5-20261212-220321` | BAU s58 | NetZero s58 |
|---|--:|--:|--:|--:|
| objective (MEUR, discounted) | 37,305,572 | 41,790,294 | 37,272,218 | 41,758,544 |
| UC slack (discounted) | 41 k | 41 k | 41 k | 41 k |
| gate: (country, sector, carrier) cells above 1 TWh within 5 % of Eurostat, 2019 | 346 of 532 | 346 of 532 | 346 of 532 | 346 of 532 |
| 2023 | 158 of 533 | 149 of 533 | 138 of 536 | 123 of 536 |
| 2025 (against Eurostat 2024) | 136 of 540 | 135 of 538 | 114 of 540 | 108 of 538 |

The UC slack left is Romania's 2025 import floor (10.1 units) and items below 0.1; the dummies (~110 k discounted) are
2019's IND items and Switzerland's services heat (section 4). s59 has sections 136-137 (transport's oil, agriculture's
shares) on top of s58; its transport bioenergy is too high (E85, section 4 item 1). NetZero sits below the BAU in
2023/2025: it restructures under its policies there too (the calibration bands hold the totals, not the mix of new
investments).

The phase-1 gate (plan.md, D12): 2019 and 2023 within a few % by sector, fuel and country; 2025 against Eurostat's
2024 totals; BAU and NetZero without dummies or penalties. Not met yet: see section 4.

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

1. **E85 and the transport-oil floor** (found on the fifty-ninth fast case, phase1.md section 137): the new TRAFINOIL
   floor is met with E85 (TRAGSLE85, a member of the aggregate, 85 % ethanol): Germany's transport bioenergy 2.46 x
   Eurostat in 2025, Poland's 2.2 x. Put the E85 blender (BLDGSLE85, TRAGSLE85) into the petrol biofuel band
   (calibration.py BLENDS / biofuel_sheet), or cap E85 at history in 2023/2025, then rerun a cycle. Agriculture's
   shares (also section 137) worked: 38 of 53 cells within 5 % in 2023 (17 before).
2. **The 2025 services**: their electricity 1.21 x Eurostat's 2024 on the fifty-eighth fast case and 19 of 106 cells
   within 5 % (24 before section 135): the services' heat-pump band (0.85-1.15 x 2024's ambient heat) with less heat to
   deliver after the heat-intensity step; check the band against the lower heat, or widen it in 2025.
3. **Industry's oil** (0.61 x Eurostat in 2023, 0.55 in 2025): no floor yet, because INDHFO, INDLFO, INDLPG ... have LO
   balances (a floor could be met by dumping); options: their balances FX in the calibration years, or floors on the
   oil-using processes' flows. Industry's 2025 lost cells in the fifty-eighth (27 -> 23): read with it.
4. **The 2019 dummies (IND port, D11)**: paper demand in Sweden and Croatia (5.9 PJ; France keeps its wood for power in
   2019, Sweden's pulp falls short: phase1.md section 129), Iceland's and Portugal's clinker, France's coke-oven gas,
   Latvia's industry heat (2023-2025), Switzerland's services heat (needs SFOE data); IMPDEMZ ~97 k discounted.
5. **Romania's 2025 import floor** (10.1 units of slack): its 2024 transit (imports and exports both at the floor) is
   beyond the model's timeslices; widen its band or drop the floor where both directions bind.
6. **The non-EU countries' statistics**: the UK (DESNZ: datapipe/desnz.py exists), Norway, Switzerland, Iceland have no
   Eurostat after 2019 (or none): no 2023/2025 bands for them yet.
7. **The power fleet**: the 2019 thermal fleet (JRC-IDEES PowerGen) is above Eurostat's capacities (coal 184 GW against
   112, oil 68 against 26; section 127), and gas capacity 297 GW in 2023 (the kept stock + new plants for adequacy):
   check the stock's definitions and the adequacy constraint.
8. **The households' weather** (weather.py, section 125: built, not in the build's order) once the 2020-2024 investments
   are on history.
9. **Switch 2025 to Eurostat's 2025 balance** when published (~Feb 2027): `CALIBRATION[2025] = 2025` in settings.py,
   refresh data/sources/eurostat (datapipe/eurostat.py), rebuild (demand, calibration --annual and --milestones, trade,
   extratrade, generation, roadelc, heatpumps, services_heat, agr), regenerate. JRC-IDEES has no 2024/2025 (agr.py and
   services' heat use JRC-IDEES 2023's structure on Eurostat's totals).
10. Then the plan's remaining phase-1 items (D11 Python ports of RSD/COM/IND, driver-based demands D3, prices G1,
    the 2030-2050 policy H2-H6), and phases 2-3.
11. Tooling: xl2times takes ~40 min and ~76 GB for one change; incremental builds per scenario workbook would cut a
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

## 6. The last results (12 Dec 2026, 23:24)

- The fifty-ninth cycle (sections 136-137 on top of everything before) is the state of the committed model: BAU
  37,305,572, NetZero 41,790,294 (on the BAU's 2019 by FIXBOH); the fast case `JRC_BAU_v5_fast25-20261212-205630`
  349 / 159 / 144 cells within 5 % (2019 / 2023 / 2025), the full BAU 346 / 158 / 136, NetZero 346 / 149 / 135.
- Results on disk: data/JRC_BAU_v5 and data/JRC_NetZero_v5 (s59, the dashboard's), data/JRC_BAU_v5_s55 ... _s59 (the
  BAU of each cycle), tmp/JRC_{BAU,NetZero}_v5_s<N>_{diagnose.md,gate_<year>.csv}, tmp/fast_debug_s<N>.log; run
  folders tmp/v5/JRC_{BAU,NetZero}/case_s<N>; the runs' registry runs/registry/*.json.
- Progress over the day (2023 / 2025 cells of the full BAU): 123 / 57 (s54, before D12) -> 135 / 123 (s55) -> 139 / 130
  (s56) -> 132 / 122 (s57, the heat-pump floor's slack) -> 138 / 114 (s58) -> 158 / 136 (s59); 2019 stays at 346-348:
  the remaining 2019 gaps are template issues (the IND port, D11, and the non-EU countries' statistics).
- Nothing is running: the heartbeat was stopped after this read (the user's wrap-up); the clusters have no job of ours.
