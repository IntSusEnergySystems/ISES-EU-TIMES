# Handover: the JRC-EU-TIMES update, 24 Dec 2026, 01:10 (sessions of 19-24 Dec on the fifty-ninth state)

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

Both v5 cases last solved on the sixty-sixth cycle (24 Dec 2026; read 30 Dec): the buildings' gas, district heat,
coal and solar thermal heat and transport's gas on their paths (the sixty-fifth), the households' and services' coal
and transport's gas capped only, the old renewable-electricity-in-transport target from 2030 and the coke ovens'
activity capped (the sixty-sixth; phase1.md section 138 items 14-16). The sixty-seventh cycle (30 Dec): BAU `JRC_BAU_v5-20261230-151434` 36,923,834 (UC slack 122,675), gate 349 / 317 /
314; the fast case 347 / 318 / 309; its NetZero `JRC_NetZero_v5-20261230-224532` was still pending in nic5's queue
(tmp/watch_netzero_s67.log). The sixty-eighth cycle (30 Dec 23:32) FAILED: fast case and BAU INFEASIBLE (the
heat-only plants' 2025 floor against a stock sized on 2019-2023; section 138 item 19), the NetZero UNSUPPORTED after
them; fixed in commit 79bbda7 (the stock on the peak of 2019-2024: fast case 348 / 321 / 314). Nothing is running on
the cluster except the fast experiments. **Launch the sixty-ninth** (`regen_pair.sh 69`) once the IND port's
experiment is read (`JRC_BAU_v5_fast_indport`, tmp/fast_indport3.log): it carries the sixty-eighth's batch again and,
if the experiment holds, the IND port's step 1 (item 20, commit d9ed305); if the experiment fails, put the IND files
back first (`git checkout 69f4df2 -- model/v5/VT_EUReg_IND_V2p0/`).

| | BAU s67 `JRC_BAU_v5-20261230-151434` | NetZero s66 `JRC_NetZero_v5-20261224-092322` | BAU s66 | s67 fast case |
|---|--:|--:|--:|--:|
| objective (MEUR, discounted) | 36,923,834 | 40,994,054 | 36,943,105 | – |
| UC slack (discounted) | 122,675 | 111,462 | 122,706 | – |
| gate: (country, sector, carrier) cells above 1 TWh within 5 % of Eurostat, 2019 | 349 of 532 | 348 of 532 | 348 of 532 | 347 of 531 |
| 2023 | 317 of 527 | 301 of 530 | 306 of 529 | 318 of 529 |
| 2025 (against Eurostat 2024) | 314 of 532 | 296 of 533 | 303 of 532 | 309 of 539 |

The dashboard's data (data/JRC_BAU_v5, data/JRC_NetZero_v5) is the sixty-seventh BAU's and the sixty-sixth NetZero's.

Cells within 5 % by sector on the sixty-sixth BAU (2019 / 2023 / 2025): agriculture 44 / 37 / 38 of 56 / 49 / 52,
services 85 / 85 / 78 of 113 / 104 / 102, industry 48 / 30 / 29 of 139 / 126 / 128, households 117 / 120 / 121 of
140 / 135 / 137, transport 54 / 32 / 37 of 74 / 73 / 74.

What changed since the fifty-ninth (phase1.md 138): E85 in the petrol biofuel band (transport's bioenergy was 1.2-1.5 x
Eurostat); the corridor's transport oil counting the biofuels blended; the calibration years banded around the
model's own path (its 2019 value x Eurostat's change) as user constraints (Corridor_Bands.csv), on what is consumed
where the commodity may be in surplus: industry's natural gas, solids and oil, the buildings' oil and biomass, the
buildings' electricity, road electricity, solar and wind generation and the biofuel shares on Eurostat, inside the
gate's tolerance since the sixty-fourth (0.97-1.03); the services' new appliances at the 2019 stock's intensity (they
took 1.2-6.8 x its electricity per unit); Romania's transit floors at 0.5 x; the corridor's own production floors at 0
in the calibration years (interpolated by TIMES between 2019 and 2030, they bound under the new caps and made the
sixtieth cycle infeasible); since the sixty-sixth, the old transport-electricity target from 2030 (it made the charging
stations discard 106 PJ) and the coke ovens capped, not fixed (coke made and discarded: 159-174 PJ; the BAU's objective
-1.5 %); the sixty-seventh (30 Dec 14:33, running: `regen_pair.sh 67`): transport's biofuel as an energy band on the
model's path (section 138 item 17), the corridor re-based on the sixty-sixth's 2019. Four cycles to get the bands right: the sixtieth infeasible (the bands as hard bounds), the sixty-first with 135 units of slack on two oil caps
(the corridor's floors), the sixty-second clean of them, the sixty-third with industry's oil on consumption (its floor
had been met with 1,010 PJ of heavy fuel oil made and discarded).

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

1. **Read the sixty-seventh cycle** (tmp/watch_{fast,netzero}_s67.log; tmp/JRC_{BAU,NetZero}_v5_s67_*,
   data/JRC_BAU_v5_s67; its fast case: 347 / 318 / 309, the band met): transport's biofuel as an energy band on the model's path (phase1.md section 138 item 17:
   `UC_CAL_TRABIO`/`UP`, the blenders' certificates within 0.97-1.03 x its 2019 value x Eurostat's change in 22 regions,
   the share bands 2019's alone), the corridor re-based on the sixty-sixth BAU's 2019. Look first at the transport
   bioenergy cells (6 and 5 of 22 within 5 % in 2023 / 2025 before; 14 and 16 with the band live on the fast case),
   `UC_CAL_TRABIO`'s slack in `datapipe.diagnose` (where the floor cannot be met: Sweden, Finland, Norway, the
   Netherlands, whose 2019 is far from Eurostat), the biofuel plants built, the gate (s66: 348 / 306 / 303; about
   about 347 / 320 / 311 expected on the fast case). **Then launch the sixty-eighth** (`datapipe/veda/slurm/regen_pair.sh
   68`; built, tested (152), committed e7c2d71): the "non increasing import" constraints dropped (item 18: floors on the
   coal and oil imports, binding in every v5 solve; 560 PJ of lignite imported and not used on the sixty-sixth BAU; to
   read: `COABRO` and `COALIG` must leave the surplus lists, the objective should fall, the oil imports free to fall)
   and the biofuel band's floor on the path itself (France and Germany at 0.94 with 0.97), and the district-heating
   heat-only plants floored in 2025 (item 19: their output fell from 723 PJ in 2023 to 285 in 2025 against Eurostat's
   717; to read: the plants' output in 2025, the services' heat slack, the heat cells of 2025). After it: the
   buildings' oil (13 of 18 cells: the 2019 ratios), the services' biomass (2 of 8; its floor's slack in ES, FR, SI),
   transport's electricity (8 of 15). **For the sixty-ninth: the IND port's step 1 is built** (item 20; commit d9ed305;
   `datapipe.build.ind_port`, run by hand after `ind.py`: the demand processes' heat coefficients and the single-fuel
   units' stocks on Eurostat's 2019 fuels): launch `regen_pair.sh 69` once the sixty-eighth's NetZero is submitted, and
   read its fast case for IMPNRGZ (heat short of its demand: the stocks and the heat must match) and the industry cells
   (30 of 126 in 2023 before); then the IND port's step 2 (the multi-fuel processes' coefficients: paper's black-liquor
   loop, section 98; steel's coal, section 83; the chemicals' feedstock). And for the user (item 18, a correction to carry back to the
   published model): the "non increasing import" constraints are floors; `docs/data/v5_old_constraints.csv` inventories
   the 283 old constraints. `datapipe.diagnose`
   lists the slack by constraint, the energy produced and not used, and what is produced above what is consumed by the
   flows. The method for anything odd: an experiment as overrides on a fast case (12 min on nic6: `./studio.sh new
   <name> --base JRC_BAU_v5_fast25 --overrides <csv>` with the CSV outside scenarios/, then `datapipe/veda/fast_debug.sh
   <name> nic6`; the index orders in the DD: UC_RHSRT is region.uc.year.lim, UC_FLO uc.side.region.year.process.
   commodity.timeslice, COM_BNDPRD region.year.commodity.timeslice.lim). Two rules learnt on 30 Dec (section 138 item
   17): a constraint added by parameters alone is never activated (a UC needs the sets UC_N and UC_R_EACH: re-use one a
   workbook activated, or go through a sheet); and TIMES fills a UC_FLO coefficient series backwards into the periods
   and vintages where it is undefined, so a value written for 2019 (or a re-used constraint's 2019 equation) reaches
   into the later bands.
2. **2019's industry (48 of 139 cells) and therefore its 2023/2025**: the bands keep a calibration year at its 2019
   ratio, so what is wrong in 2019 stays wrong (industry's oil: 1.03 x Eurostat together, 4 of 22 cells); the fix is
   the IND port (decision D11: the template's multi-fuel coefficients by branch on JRC-IDEES 2019, sections 49, 78,
   83). Its scope is measured: `datapipe.industry_gap JRC_BAU_v5` (phase1.md section 138 item 13,
   docs/data/v5_industry_gap_2019.csv). On the sixty-fourth BAU's 2019, all regions together (PJ, model / Eurostat):
   the paper branch's biomass 35 / 591, the other industries' gas 771 / 1,339, oil 348 / 526 and biomass 183 / 334,
   steel's coal 1,724 / 1,184, the chemicals' gas 537 / 843; electricity right everywhere. Start with the paper
   branch's biomass (the black liquor loop, section 98) and the other industries' single-fuel units (their stocks by
   fuel from Eurostat 2019, section 49).
3. **The ambient heat band's coverage** (heatpumps.py against `datapipe.validate.ambient_heat`): the gate counts every
   electric heater's heat beyond its electricity, water heating and cooling shared; the band the space heaters' and the
   new heat pumps' explicit inputs: France's and Finland's services at 1.45-1.52 x Eurostat in the gate with the band
   met; 1 of 11 and 1 of 16 cells. Then solar thermal (0.52-0.61 x Eurostat: RSDSOL00's output falls while Eurostat's
   rose 20 %), the households' district heat (0.61-0.72 x in Austria, Norway, Belgium, the Netherlands), their gas in
   Finland (0.04) and Norway (0): the stock of the 2020-2024 investments to be put on history (D12), the power fleet's
   retirement rule (section 127) being the model.
4. **2019's other dummies** (IMPNRGZ 15.5 k, IMPMATZ 2.9 k, IMPDEMZ 98 k discounted): paper demand in Sweden and
   Croatia (phase1.md section 129), Iceland's and Portugal's clinker, France's coke-oven gas, Latvia's industry heat
   (2023-2025), Switzerland's services heat (needs SFOE data).
5. **Energy produced and not used in the calibration years** (diagnose): SUPCOA 148-187 PJ (coal and coke supplied and
   not used, 10 regions), RSDCOA 126-185 PJ (the households' coal), COABRO 99-142, COACOK 128-160, GASBFG 335 (the
   steel works' gas, flared: plausible), TRAELC_EV 106 (ES, HR, IT, PT: the charging stations run at their capacity's
   full load). Each is a forced production upstream or a fixed rate to find.
6. **The non-EU countries' statistics**: the UK (DESNZ: `datapipe/desnz.py`, DUKES 1.1 fetched to 2025: flows Domestic,
   Commercial, Industry, Transport by fuel), Norway, Switzerland, Iceland have no Eurostat after 2019 (or none): no
   2023/2025 bands for them, and the gate leaves them out. DUKES as changes since 2019 on Eurostat's 2019 levels
   would give the UK its bands (GCV against Eurostat's NCV cancels in a ratio).
7. **The power sector in the calibration years**: generation by fuel against Eurostat (nrg_bal_peh; mind the SIEC 2020
   codes: lignite is under C0220 there, nuclear N900H) and the 2019 thermal fleet above Eurostat's capacities (coal 184
   against 112 GW, oil 68 against 26; section 127).
8. **Romania's 2025 import floor**: at 0.5 x since section 138 (was 10.1 units of slack): gone from the slack list.
9. **The households' weather** (weather.py, section 125: built, not in the build's order) once the 2020-2024
   investments are on history.
10. **Switch 2025 to Eurostat's 2025 balance** when published (~Feb 2027): `CALIBRATION[2025] = 2025` in settings.py,
    refresh data/sources/eurostat (datapipe/eurostat.py), rebuild (demand, calibration --annual and --milestones, trade,
    extratrade, generation, roadelc, heatpumps, services_heat, agr), regenerate. JRC-IDEES has no 2024/2025.
11. Then the plan's remaining phase-1 items (driver-based demands D3, prices G1, the 2030-2050 policy H2-H6), and
    phases 2-3.
12. Tooling: xl2times takes ~40 min and ~76 GB for one change; incremental builds per scenario workbook would cut a
    cycle to minutes for SuppXLS-only batches (the user asked; not done). Gurobi's feasibility relaxation ends in
    numerical trouble on this model (status 12): the soft bands' slack and an override experiment are the diagnostics.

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

- Running: the sixty-eighth cycle (`regen_pair.sh 68`, started 30 Dec 23:32; logs tmp/v5-JRC_{BAU,NetZero}.log,
  tmp/watch_{fast,netzero}_s68.log) and the sixty-seventh's NetZero (tmp/watch_netzero_s67.log). Read: the sixty-seventh's
  fast case (tmp/JRC_BAU_v5_fast25_*), its BAU (tmp/JRC_BAU_v5_s67_*, data/JRC_BAU_v5_s67).
- The experiment of 30 Dec evening (JRC_BAU_v5_fast_noimpgr: the import floors off; gate 347 / 317 / 312):
  data/JRC_BAU_v5_fast_noimpgr, tmp/JRC_BAU_v5_fast_noimpgr_*.
- The three experiments of 30 Dec (transport's biofuel banded; scenarios/JRC_BAU_v5_fast_trabio*: the first void, the
  constraint never activated): data/JRC_BAU_v5_fast_trabio*, tmp/JRC_BAU_v5_fast_trabio*_{diagnose.md,gate_<year>.csv}.
- The sixty-sixth pair (24 Dec): data/JRC_BAU_v5 and data/JRC_NetZero_v5 (the dashboard's), data/JRC_BAU_v5_s66,
  data/JRC_BAU_v5_s65, tmp/*_s66_*, tmp/JRC_BAU_v5_s65_* (the sixty-fifth's NetZero was not read: superseded).
- The sixty-fourth pair (23 Dec): data/JRC_BAU_v5_s64, tmp/*_s64_*; NetZero solved with 3,000 barrier iterations
  allowed.
- The three experiments of 19 Dec (scenarios/x61_*: no electricity bands, no gas caps, no oil caps): data/x61_*,
  tmp/x61_*_{diagnose.md,gate_<year>.csv}.
- The sixtieth cycle failed (infeasible: the bands as hard bounds): its three runs stay in the registry as NOT SOLVED,
  as does the sixty-third's NetZero (iteration limit). Run folders tmp/v5/JRC_{BAU,NetZero}/case_s61...s65 (s60's
  deleted: infeasible).
- Disk (30 Dec): 86 GB free on /sylvain/mount (it was 975 MB on 19 Dec).
