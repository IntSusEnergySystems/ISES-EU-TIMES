# JRC-EU-TIMES with open-source TIMES (TIMES-OS) on nic6, and a dashboard to explore it

This folder runs the **JRC-EU-TIMES** energy system model (31 European regions, 2005–2060) with the open-source
toolchain only — no GAMS, no Veda — on the ULiège/CÉCI cluster **nic6** with **Gurobi**, and provides an
interactive **dashboard** (Plotly Dash) to explore both the model inputs and the results, including Sankey
diagrams of the energy flows, with plain-language explanations of TIMES's cryptic names.

Licence: MIT (`LICENSE`) for this repository's code and documentation; the JRC-EU-TIMES workbooks converted to CSV
(`model/veda/`, `reference/veda/`) stay under CC BY 4.0 with the JRC's attribution, and the submodules keep their
own licences (`NOTICE.md`).

## 0. Status and results in short

| Case | Verdict | Objective (MEUR) | Reference (GAMS + CPLEX) | Rows × columns | Gurobi | Peak memory |
|---|---|--:|--:|--:|--:|--:|
| `JRC_BAU` (as published) | SAME OBJECTIVE | 47,007,790.08 | 47,007,789.71 (rel. diff. 7.9e-9) | 5.02 M × 6.91 M | 696 s, 256 barrier it. | 35 GB |
| `JRC_NetZero` (as published) | SAME OBJECTIVE | 54,575,413.10 | 54,575,398.05 (rel. diff. 2.8e-7) | 6.73 M × 9.27 M | 896 s, 174 it. (homogeneous barrier) | 39 GB |
| `JRC_BAU_ucfix` (corrected, section 4) | SOLVED | 76,177,387 (of which 5,106,981 penalty) | – | 5.02 M × 6.94 M | 835 s, 303 it. | 36 GB |
| `JRC_NetZero_ucfix` (corrected) | NOT SOLVED to 1e-8: Gurobi "sub-optimal termination", **within 0.01 %** of the optimum (primal 84,669,110, dual bound ≈ 84,660,300) | 84,669,110 (of which 8,358,993 penalty) | – | 6.73 M × 9.31 M | 3,621 s, 534 it. (homogeneous barrier + noise cleanup) | 39 GB |
| `JRC_BAU_v2` (corrected v2, section 4.3) | SOLVED | 73,140,622 (of which 2,617,689 penalty) | – | 5.02 M × 6.94 M | 278 it. | – |
| `JRC_NetZero_v2` (corrected v2) | NOT SOLVED to 1e-8, but **within 7e-7** of the optimum: "sub-optimal termination" with primal 78,126,835 and dual bound 78,126,777 | 78,126,855 (of which 2,634,463 penalty) | – | 6.73 M × 9.31 M | 5,906 s, 1,075 it. (homogeneous barrier + infinite stand-ins `TIMES_GRB_INF`) | – |
| `JRC_BAU_v3` (penalty-free, section 4.4) | SOLVED | 70,244,605 (UC penalty 147: numerical noise) | – | 5.02 M × 6.94 M | default barrier, `TIMES_GRB_INF=0` | – |
| `JRC_NetZero_v3` (penalty-free) | NOT SOLVED to 1e-8, but **within 3e-7**: "sub-optimal termination" with primal 75,288,059 and dual bound 75,288,037 | 75,288,061 (UC penalty 605: numerical noise) | – | 6.73 M × 9.31 M | 5,820 s, 935 it. (homogeneous barrier + `TIMES_GRB_INF`) | – |
| `JRC_BAU_v4` (no dummy imports, section 4.5) | SOLVED | 70,645,077 (UC penalty 223; dummy imports left: 7.6 units, 356,885 at the ×10 price) | – | 5.02 M × 6.94 M | 308 it. (homogeneous barrier + `TIMES_GRB_INF`) | – |
| `JRC_NetZero_v4` (no dummy imports) | NOT SOLVED to 1e-8, but **within 1e-5**: "sub-optimal termination" with primal 75,549,223 and dual 75,549,946 (the first run, without `Seed`, stopped at 3e-4) | 75,549,236 (UC penalty 888: numerical noise) | – | 6.73 M × 9.31 M | 4,174 s, 835 it. (homogeneous barrier + `TIMES_GRB_INF`, `Seed=7`) | – |

Both published cases are reproduced by the open toolchain: same matrix size as TIMES v4.9.8 in GAMS and the
same objective within the barrier's tolerance. **But the published DD files let the model violate every user
constraint for free** (section 4), which makes the published results meaningless after ~2040 (e.g. 8,900 TWh of
electricity in BAU 2050 and 81,000 TWh in NetZero 2050, mostly to make synthetic fuels for export). The corrected
`_ucfix` cases fix that with a penalty on the violations, and the `_v2` cases also fix data errors that the energy
balance of the Sankey revealed (section 4.2–4.3). The `_v3` cases are v2 with the user constraints that cannot be
met relaxed to what the model reaches, so that no penalty is paid and the objective is the system cost
(section 4.4). The `_v4` cases are v3 with the base-year data made consistent (existing stocks, demands that the
region cannot produce) so that Veda's dummy imports, energy from nowhere at 2222 MEUR/PJ, are no longer used: 83–91 %
less, the rest being listed data gaps of a few small regions (section 4.5). `_v4` and `_v3` are the ones to look at
in the dashboard.

Key numbers (all 31 regions; electricity = gross output of power and CHP plants; final energy = flows into the
end-use sectors as in the Sankey; energy in TWh, the model's PJ / 3.6; `scripts/summary.py`):

| Case | Objective (MEUR) | of which UC penalty | CO2 2020 / 2030 / 2050 (Mt) | Electricity 2020 / 2050 (TWh) | Final energy 2020 / 2050 (TWh) | Thrown away 2030 / 2050 (TWh) |
|---|--:|--:|--:|--:|--:|--:|
| JRC_BAU | 47,007,790 | 0 | 4,034 / 3,533 / 3,942 | 3,395 / 8,859 | 14,255 / 16,099 | 561 / 388 |
| JRC_BAU_ucfix | 76,177,387 | 5,106,981 | 3,472 / 2,741 / 2,421 | 3,798 / 4,927 | 12,592 / 12,615 | 205 / 292 |
| JRC_BAU_v2 | 73,140,622 | 2,617,689 | 3,472 / 2,741 / 2,421 | 3,823 / 4,896 | 12,535 / 12,413 | 104 / 2 |
| JRC_BAU_v3 | 70,244,605 | 147 | 3,472 / 2,741 / 2,421 | 3,824 / 4,895 | 12,537 / 12,412 | 105 / 2 |
| JRC_BAU_v4 | 70,645,077 | 223 | 3,472 / 2,741 / 2,421 | 3,823 / 4,890 | 12,533 / 12,412 | 104 / 2 |
| JRC_NetZero | 54,575,413 | 0 | 4,033 / 4,955 / -314 | 3,484 / 80,853 | 14,049 / 14,304 | 483 / 327 |
| JRC_NetZero_ucfix | 84,669,110 | 8,358,993 | 3,472 / 2,284 / -0 | 3,946 / 13,730 | 12,572 / 11,162 | 251 / 24 |
| JRC_NetZero_v2 | 78,126,855 | 2,634,463 | 3,472 / 2,284 / -0 | 4,007 / 13,805 | 12,503 / 10,952 | 48 / 11 |
| JRC_NetZero_v3 | 75,288,061 | 605 | 3,472 / 2,284 / -0 | 4,004 / 13,805 | 12,505 / 10,956 | 46 / 11 |
| JRC_NetZero_v4 | 75,549,236 | 888 | 3,472 / 2,284 / -0 | 4,011 / 13,844 | 12,507 / 10,932 | 102 / 12 |

"Thrown away": energy produced and not consumed (surplus of the commodity balances, renewable resources aside).
(Until section 8 the text keeps the PJ in which the analyses were made: 1 TWh = 3.6 PJ, 1 EJ = 278 TWh.)
v2 changes the energy system little (CO2 is capped the same way) but halves the UC penalty and removes most of
the waste. In the corrected cases, BAU reduces CO2 by 40 % by 2050 (the `co2_040` scenario file) with roughly stable final
energy and electricity growing by 30 %; NetZero reaches zero net CO2 in 2050 with final energy down 11 % and
electricity production of 13,700 TWh gross (12,100 TWh net of the power sector's own use, as in the Sankey), 57 % of which goes to hydrogen and synthetic fuels.

**About the NetZero solves.** Gurobi's barrier on `JRC_NetZero_ucfix` and on the first `JRC_NetZero_v2` run
closed the gap to 0.01 % and stopped. What got past it was a formulation change, not a solver setting (section 3,
"Formulation before solver tuning", finding 6): the data give net CO2 emissions a lower bound of -9,999,999 kt
as a stand-in for minus infinity, and making it infinite (`TIMES_GRB_INF`, now the default of the nic6 run script)
let the same homogeneous barrier reach a relative gap of 7e-7, 100 times closer. It still stops short of
Gurobi's 1e-8 ("sub-optimal termination"): the last few hundred iterations crawl. The solution has no crossover
and no marginals: fine for the energy balances and costs shown in the dashboard; prices (duals) are not reported.




**The updated model (phase 1, `v5`)**: base year 2019, calibration years 2023 and 2025 (held to Eurostat's 2024),
milestones to 2060; BAU and NetZero solve with TIMES-OS and Gurobi through the studio (`scenarios/JRC_*_v5.toml`).
Its check against the statistics — the (country, sector, carrier) cells of final energy above 1 TWh that are within
5 % of Eurostat — stood at 348 of 532 in 2019, 277 of 538 in 2023 and 262 of 537 in 2025 on the sixty-fourth BAU
(23 Dec 2026; on 12 Dec: 346 / 158 / 136). The calibration years are held by bands written as user constraints around
each quantity's own path (its 2019 value times Eurostat's change), so that a solution resting on a band is within
the statistics' tolerance and a band that cannot be met shows as priced slack, never as an infeasible model. What
remains is mostly 2019's industry (the IND template's port, decision D11) and the buildings' ambient heat and solar;
the state, the method and the open items: `docs/data/handover.md`, the notes `docs/data/phase1.md` (section 138),
the log `docs/data/progress.md`.

## 1. What is where

| Path | What |
|---|---|
| `README.md` | this file: roadmap, decisions, how to run |
| `scripts/` | everything written for this project (run scripts for nic6, converters, glossary) |
| `dashboard/` | the Dash app (`app.py`), its data layer (`data.py`), the Sankey builder (`sankey.py`) |
| `data/glossary.json` | meanings of TIMES names (parameters, sets, index dimensions, result attributes) |
| `data/<case>/` | parquet tables of one scenario, built by the scripts (not in git; rebuild with `scripts/prepare_case.sh`) |
| `runs/<case>/` | Veda result files and run reports fetched from nic6 (not in git) |
| `TIMES-OS/` | submodule: our fork of [kanors-emr/TIMES-OS](https://github.com/kanors-emr/TIMES-OS) (open TIMES in Python/Julia) |
| `cases/<case>_ucfix/` | the corrected cases: links to the published DD files + `zz_ucdummy_cost.dd` (section 4; rebuilt by `scripts/make_ucfix_case.py`) |
| `cases/<case>_v2/` | the corrected cases v2: as `_ucfix` plus data fixes (section 4.3; rebuilt by `scripts/make_corrected_case.py`) |
| `cases/<case>_v3/`, `cases/<case>_v4/` | v2 without UC penalty (4.4), and v3 without dummy imports (4.5); same script, with the lists of `scripts/corrections/` |
| `studio/`, `studio.sh`, `studio.toml` | the studio: scenarios, pre-run checks, runs on a backend, results for the dashboard (section 8) |
| `scenarios/` | one TOML file per scenario (the ten JRC cases, the TIMES-OS demo, yours), and their override CSV files |
| `backends/` | how a run is started, followed, stopped and fetched: `nic6.sh` (Slurm through ssh), `local.sh`, `TEMPLATE.sh` |
| `tests/`, `pytest.ini` | the tests (section 8.6) |
| `reference/veda/` | the Veda workbooks used for reference (`SysSettings`...), one CSV per sheet (`scripts/xlsx2csv.py`) |
| `model/veda/` | all 154 Veda workbooks of the model as CSV, one file per sheet (the model's inputs in git: `docs/data/phase0.md`) |
| `datapipe/`, `Snakefile` | the data pipeline: fetchers (Eurostat, pypsa-wal's downloads), the workbooks → DD chain (`datapipe/veda/`), the validation against statistics (`docs/data/plan.md`, `docs/data/phase0.md`) |
| `docs/data/` | the data plan, phase 0's and phase 1's notes, the running log (`progress.md`: the current state and next step), the handover (`handover.md`), the input inventory, the validation pages |
| `veda-model/`, `xl2times/` | submodules: our forks of the Veda workbooks repository and of xl2times (with the Veda-fidelity commits) |
| `TIMES-OS-models/` | submodule: our fork of [kanors-emr/TIMES-OS-models](https://github.com/kanors-emr/TIMES-OS-models) (the published DD files; only `JRC-EU-TIMES/` is used) |
| `.venv/` | local Python environment of the dashboard (on the large disk) |
| `tmp/` | all temporary files (pip cache, DuckDB spill files) — on the large disk, never on `/` |

### Getting the code

```bash
git clone --recurse-submodules git@github.com:IntSusEnergySystems/ISES-EU-TIMES.git
```

| Submodule | Our fork (branch `ises-eu-times`) | Upstream | Our commits |
|---|---|---|---|
| `xl2times/` | [squoilin/xl2times](https://github.com/squoilin/xl2times) | [etsap-TIMES/xl2times](https://github.com/etsap-TIMES/xl2times) | 25 "Veda fidelity" commits on 5537def (`docs/data/phase0.md`) |
| `TIMES-OS/` | [squoilin/TIMES-OS](https://github.com/squoilin/TIMES-OS) | [kanors-emr/TIMES-OS](https://github.com/kanors-emr/TIMES-OS) | 4 Gurobi-interface commits on 1.4.2 (section 3) |
| `veda-model/` | [squoilin/EU_TIMES_Veda2.0](https://github.com/squoilin/EU_TIMES_Veda2.0) | [KanORS-E4SMA/EU_TIMES_Veda2.0](https://github.com/KanORS-E4SMA/EU_TIMES_Veda2.0) | none |
| `TIMES-OS-models/` | [squoilin/TIMES-OS-models](https://github.com/squoilin/TIMES-OS-models) | [kanors-emr/TIMES-OS-models](https://github.com/kanors-emr/TIMES-OS-models) | none |

Each fork keeps `main` (`master` for the workbooks) as upstream's and our work on `ises-eu-times`; this repository
pins the commit of each that works with it. In a submodule, `origin` is the fork and `upstream` the original.
Changing one: commit in the submodule, `git push`, then commit the new pin here (`git add xl2times`). Taking an
upstream release: `git fetch upstream && git rebase upstream/main` on `ises-eu-times`, run its tests and the
regeneration comparison (`datapipe/veda/regenerate.sh`), push (`--force-with-lease`, the branch was rebased), pin.
Nothing updates by itself.

On nic6 everything lives in `$GLOBALSCRATCH/TIMES` (`/scratch/ulg/thermlab/squoilin/TIMES`): the same clones,
`nic6_env.sh`, the sbatch scripts, `logs/` and `runs/<case>/` (the results).

## 2. Roadmap (what was done, in order)

1. **Find the open toolchain.** The `TIMES-OS-models` repository holds JRC-EU-TIMES as the DD files and run files
   that Veda 2.0 wrote from the model workbooks ([KanORS-E4SMA/EU_TIMES_Veda2.0](https://github.com/KanORS-E4SMA/EU_TIMES_Veda2.0)
   @ `f6cddee`, CC BY 4.0), for two cases, `JRC_BAU` and `JRC_NetZero`, with the objective that TIMES v4.9.8 in
   GAMS + CPLEX gives (`expected.json`). They are run by **TIMES-OS** (GPL-3.0), which re-implements TIMES:
   DD files → preprocessor (Python/DuckDB) → equations (Julia/JuMP) → solver → Veda result files (`.vd/.vde/.vds`).
   TIMES-OS has been verified to build the *same matrix* as TIMES in GAMS for both JRC cases.
2. **Install TIMES-OS on nic6** (`python TIMES.py setup`, ~30 min, mostly Julia precompilation): Python venv,
   Julia packages in `.julia_depot`, `gurobipy 13.0.1` matching the cluster's Gurobi module.
3. **Smoke test** on a compute node (`scripts/test_demo_nic6.sbatch`): the shipped DemoS_012 example with HiGHS and
   with Gurobi; both reproduce the GAMS objective.
4. **Run both JRC-EU-TIMES cases** with Gurobi (`scripts/run_times_nic6.sbatch`).
5. **Convert** inputs (DD files) and results (`.vd`) to parquet, build the glossary and the code/group tables.
6. **Dashboard** with overview, Sankey, results explorer, inputs explorer and code look-up.
7. **Corrected cases** v2-v4 (section 4) and the **studio** (section 8): scenarios, pre-run checks, runs on any
   backend, units in TWh at the edges.
8. **Data plan** (`docs/data/plan.md`): every input reviewed, sources and versions, decisions D1-D12 taken (handover of the autonomous run: `docs/data/handover.md`).
9. **Phase 0 of the plan** (`docs/data/phase0.md`): the workbooks as CSV in `model/veda/`, regenerated into DD files
   by a patched xl2times (`datapipe/veda/regenerate.sh`), compared value by value with the published ones (AT, BE,
   NO: 143,410 of 143,467 values the same, none different; full model 99.9 %); the pipeline skeleton
   (`Snakefile`, `datapipe/`). **Gate met (30 Nov 2026)**: the regenerated cases solve to the published objectives,
   BAU 47,007,789.8 (−6.4e-9) and NetZero 54,575,413.1 (+5.4e-10).
10. **Phase 1, the updated model** (`docs/data/phase1.md`; running log: `docs/data/progress.md`; handover:
    `docs/data/handover.md`): the base-year templates on 2019 statistics (SUP, ELC, AGR, RSD, COM, IND, TRA), the
    power fleet, prices and demands moved to 2019, the calibration years 2023 and 2025 on Eurostat (decision D12) by
    bands around the model's own path, the pre-run checks and the gate (`datapipe.validate --carriers`). Sixty-seven
    regeneration cycles so far (the sixty-sixth solved 24 Dec 2026, the sixty-seventh running) (one is about 3.5 h: xl2times on nic5,
    the fast case on nic6, the BAU and NetZero solves); the gate at 348 / 306 / 303 cells (2019 / 2023 / 2025) after sixty-six
    (NetZero 348 / 301 / 296). Next in order: 2019's industry (the IND port,
    D11), the ambient-heat band's coverage, the 2020-2024 investments on history, the non-EU countries' statistics,
    then the plan's remaining phase-1 items (driver-based demands, prices, the 2030-2050 policy).

## 3. Decisions (and why)

| Decision | Why |
|---|---|
| TIMES-OS instead of GAMS TIMES | The task asks for the open-source versions; there is no GAMS on nic6. TIMES-OS reproduces TIMES v4.9.8's matrix exactly for these two cases (`report_*_matrix.txt` in the models repository). |
| Use the DD files of `TIMES-OS-models` as they are | They are what Veda 2.0 wrote from the official workbooks; re-generating them with the open Excel parser (`xl2times`) would add an unverified step. No data was missing: the 85/93 DD files of each case are complete, and the results are checked against the published GAMS objective. *Superseded by decision D2 of the data plan: the data are now rebuilt from the workbooks with a patched xl2times, checked against these DD files (`docs/data/phase0.md`).* |
| Gurobi through `--gurobi` (gurobipy), barrier **without crossover** (`Method=2 Crossover=0`) | Gurobi is the licensed solver on nic6. The case's `cplex.opt` solves by barrier without crossover too (`lpmethod 4, barcrossalg -1`), so the solve is the same kind as the reference; crossover on 5–7 M rows would only add time. |
| NetZero: homogeneous barrier (`BarHomogeneous=1 NumericFocus=1`) | With Gurobi's default barrier, `JRC_NetZero` came within 20 % of the optimum after 200 iterations, then stopped with "Numerical trouble encountered" (its log recommends the homogeneous algorithm). With `BarHomogeneous=1` it solved in 174 iterations (896 s). Passed with `GRB_EXTRA` to the sbatch script. |
| `JRC_NetZero_ucfix`: crossover | The corrected NetZero has the 2222 penalty costs beside ordinary costs of ~1–100, which the barrier handles badly: the homogeneous barrier stalled at a 0.2 % gap after 509 iterations ("sub-optimal termination", folder `runs/JRC_NetZero_ucfix_suboptimal_homogeneous` on nic6). It was re-run with crossover after the homogeneous barrier (`BarHomogeneous=1 Crossover=-1`, folder `runs_x/`): Gurobi turns the near-optimal interior point into a basis and finishes with simplex. A parallel attempt with `NumericFocus=2 ScaleFlag=2` (`runs_alt/`) needed ~60 s per barrier iteration and was cancelled. |
| Formulation before solver tuning | On the advice that `NumericFocus` is a last resort, the LP itself was examined (`scripts/lp_coef_report.py` on the arrays TIMES-OS hands to Gurobi; `scripts/uc_slack_report.sh` on a result file). Findings: (1) the barrier does reach a 0.1–0.2 % gap and then breaks down and restarts (BAU at penalty 222, NetZero as published): an end-game problem, not a slow start; (2) the matrix spans 1e-7…1e4, and 80 bounds/right-hand sides are floating-point noise (1e-19…1e-15, from data such as `PRC_RESID` = 1e-20) — `TIMES_GRB_TINY=1e-12` (patch `0002`, opt-in) sets them to 0; (3) the UC violations left in the corrected cases are structurally infeasible constraints (district-heat share floors in services `RCUC-Lo_C_ES-SH-*_HET` in 20 regions and all periods, base-year calibration bounds) — a few hundred units that still cost 10 % of the objective at 2222 MEUR/unit. A penalty of 222 was tried as well (`_ucfix222`): BAU then ended "sub-optimal" (7.039e7) where 2222 had solved, so the penalty size is not the cause and 222 was dropped. (4) Veda writes `$SET VAR_UC YES` (a free variable plus an equality row for each of the ~205,000 UC instances, levels up to 1e7, only so that non-binding UCs show in the results); the TIMES default `VAR_UC NO` would be the cleaner LP, but TIMES-OS does not support it yet (verdict UNSUPPORTED, `make_ucfix_case.py --var-uc-no`). (5) Crossover after the homogeneous barrier needed 3.9 million primal pushes and then went back to dual pushes: cancelled after 1 h 47 min. (6) The v2 data corrections (section 4.3) cut the UC penalty of NetZero from 8.4 to 2.7 million but the barrier still ends "sub-optimal", at 0.009 %. The violations of that point (`solution.db3`, level outside the row bounds) are in the CO2 accounting: 63,000 balance rows of `INDCO2N`, `ELCCO2N` (`EQE_COMBAL`), off by up to 4.4 kt, exactly the gap between production and net emissions (`VAR_COMNET`); and in base-year balances held by the dummy imports. Gurobi's default barrier stops with "numerical trouble... may be infeasible or unbounded", as on the published NetZero; `ScaleFlag=2` follows the same path as without it. The net emissions of `ELCCO2N`, `ETSCO2`, `SUPCO2N`, `TOTCO2` have the lower bound `COM_BNDNET LO -9999999` in every region and period (1,054 columns): Veda's stand-in for minus infinity so that net emissions may be negative, and the reason the bounds span 4e-8…1e7. `TIMES_GRB_INF=9.99e6` (patch `0003`) makes such stand-ins infinite (presolve then removes those columns), and it is the change that made the difference: the homogeneous barrier went past the 0.009 % wall, broke down once at iteration 541 (0.013 %), restarted, and reached a relative gap of 8e-7 with a primal infeasibility of 3e-4 when it hit Gurobi's default limit of 1,000 barrier iterations (`ITERATION_LIMIT`; TIMES-OS writes no result files then). Not the cause: `ScaleFlag=2` (same path as without), Gurobi's default barrier without the fix ("numerical trouble... may be infeasible or unbounded"). The free variables Gurobi keeps (about 1,700) are the phase angles of the DC power-flow grid (`VAR_COMAUX`, `x-yesgrid_bound.dd`) and an auxiliary term of the timeslice-storage equations (`VAR_SOUT(...,'ACT',...)` of the hydrogen storages): TIMES design, as in GAMS. The 2050 regional CO2 caps (`co2_100.dd`, hard bounds without slack) bind in every region. See section 0 for which runs gave the results. |
| Gurobi module 13.0.1 (not the default 14.0.0) | The CÉCI licence was tested with 13.0.1; TIMES-OS installs the `gurobipy` of the Gurobi version it finds. |
| 40 cores / 76 GB (BAU) and 48 cores / 91 GB (NetZero), 4–5 h | The published runs peaked at 34 GB (BAU) and 43 GB (NetZero) for preprocessor + Julia, plus 15–23 GB for the solver. nic6 caps memory at 1.9 GB per core, so memory sets the core count; a smaller request than 64 cores let the jobs start without waiting hours in the queue. |
| **Patch TIMES-OS** (commits of our fork's `ises-eu-times` branch, here and on nic6) | TIMES-OS 1.4.x hands the model to Gurobi "directly" and first copies the bounds of every column into arrays sized by the *number* of columns. In both JRC cases the column indices have a gap (6,906,431 columns but an index 6,906,432), so the first runs stopped with `BoundsError` right after the model was built. The patch sizes the arrays by the largest index (5 lines in `times_eq/src/solution.jl`, `Handed`). After patching, TimesEq was recompiled once on the login node (`julia --project=.julia_env -e "using TimesEq"`, 6 min) so the jobs do not spend time compiling. The alternative, `TIMES_LP_DIRECT=0`, would keep JuMP's copy of the model in memory through the solve. |
| Setup on the login node, runs on compute nodes | Setup needs internet (pip, Julia packages). The login node limits threads: the example run at the end of setup failed there with `can't start new thread`; on a compute node it passes. Login and compute nodes have the same CPU (AMD EPYC 9655), so the natively compiled Julia code is valid on both. |
| All files on the large disk | `/` is 95 % full. Locally everything (venv, pip cache, DuckDB temp, data) is under this folder on `/sylvain/mount`; on nic6 under `$GLOBALSCRATCH` (`TMPDIR`, pip and Julia caches set in `nic6_env.sh`). |
| v4: dummy imports removed by scaling existing stocks and lowering demands, with the slacks kept at 10× their price | A dummy import is a data inconsistency, so the data are corrected where the run's shadow prices point to (the existing stock at its limit, or a demand nothing in the region can make), rather than the dummies being deleted: deleting them would make the LP infeasible wherever a gap is left, with no indication of where. Kept at 10× (22,220–55,550 MEUR/unit), they are not used where a real technology can serve, however expensive (cold-country air conditioners at 2–5 full-load hours a year cost about as much per PJ as the old dummy price), and the few left are visible and listed. Demands are lowered only when no capacity scaling explains the gap, and through a chain of processes only for a cut of at most 30 %: a larger cut means a missing supply route, which is left visible (section 4.5) |
| Energy **shown in TWh, computed in PJ** | The model's data, its coefficients (`PRC_CAPACT` 31.536 PJ/GW, emission factors in kt/PJ, costs in MEUR/PJ) and the GAMS reference are in PJ. Rescaling the LP to TWh would touch hundreds of parameters, each by its own unit logic, for results identical by construction, and would cut the comparison with the reference. The units are converted at the edges instead (`studio/units.py`): the dashboard (a TWh/PJ switch, TWh by default), the reports, and the scenario overrides (a value may be given in TWh, MEUR/TWh...). Tested: every TWh figure is the PJ figure / 3.6 (section 8.6). |
| **CSV instead of Excel** | There is no Excel in the model's inputs: TIMES-OS reads the DD and RUN files Veda wrote, which are text and diff well. The four Veda workbooks used for reference (`tmp/src_xlsx`, e.g. the dummy costs of `SysSettings`) are kept as CSV, one file per sheet (`reference/veda/`, `scripts/xlsx2csv.py`, which converts any workbook). Everything the studio reads or writes is TOML or CSV. |
| **The studio: Python + a bash script per backend; Dash kept** | TIMES-OS has a command line (`setup`, `run`, `verify`) but no tool to manage scenarios, runs or results, and KanORS's other repositories are Veda (proprietary, Windows) and documentation: nothing to reuse. A backend is a short bash script with six verbs (start, status, log, follow, stop, fetch), which a user can read and change for another cluster or server without touching Python; the rest (scenarios, checks, registry, conversions) is one Python package used by the command line and the dashboard alike. Dash already serves the dashboard and does what the new tab needs (editable tables, polling for live logs); Streamlit reruns the whole page on every event, which suits long-running jobs badly, and a separate web front end would be more code for the same result. |
| Dashboard in Plotly **Dash**, data in **parquet + DuckDB** | The results are tens of millions of records: DuckDB queries the parquet files on disk without loading them in memory (the local machine has 15 GB). Dash gives Plotly charts, including the Sankey, with interactive filters. |
| Descriptions from the model itself + the TIMES source | Process and commodity texts come from the DD files (`PRC_DESC`, `COM_DESC`, `UC_N`); parameter texts from the TIMES v4.9.8 declarations shipped with TIMES-OS; result attributes and index names from a curated glossary (`scripts/glossary_curated.json`, after the TIMES documentation). |

## 4. Data problems found, and the corrected cases

### 4.1 Missing data: user constraints can be violated for free

The first BAU results looked wrong from 2040 on: extra-EU exports of gasoline grow from 2,500 PJ (2020) to
45,000 PJ (2050) and 793,000 PJ (2060), paid for by hydro, nuclear and electrolysers far beyond any potential;
CO2 in 2060 is 30 Gt. Tracing it:

1. Gasoline exports (`EXPOILGSL`) have a world price (`IRE_PRICE`) and no bound of their own. The source workbook
   `SuppXLS/Scen_REFINERIES_Lim.xlsx` limits them with a user constraint, `UC_Refineries_Lim` (exports ≤ 20–25 %
   of refinery activity), which is in the DD files (`refineries_lim.dd`).
2. Veda gives every user constraint (UC) a slack: the dummy import process `IMPDUCZ`, whose flows (commodities
   `<UC>-` and `<UC>_`) enter the UC with −1/+1. Its cost has to come from the model's settings, like the other
   dummies': the source `SysSettings.xlsx` sets `ACT_COST` 2222 for `IMPNRGZ` and `IMPMATZ` and 5555 for `IMPDEMZ`,
   **but nothing for `IMPDUCZ`**, and no DD file gives it a cost.
3. So every UC of the model (CO2 targets, renewable targets, limits on refineries, exports, coal, potentials, car
   CO2 standards...) can be violated at no cost, and the solution does: `IMPDUCZ` is used 145 million units in
   BAU, e.g. `UC_Refineries_Lim` by 796,000 PJ in 2060 and `CO2TargetAllSectors2030` by 28 Gt.

This is in the published DD files, not in TIMES-OS: the objective is that of TIMES in GAMS to 8e-9. The runs of
the cases **as published** (`JRC_BAU`, `JRC_NetZero`) are kept, as the check that the open toolchain reproduces
the reference. For results that mean something, two **corrected cases** are run as well, `JRC_BAU_ucfix` and
`JRC_NetZero_ucfix` (`scripts/make_ucfix_case.py`): the same DD files (linked, not copied) plus
`zz_ucdummy_cost.dd`, which sets `ACT_COST` of `IMPDUCZ` to 2222 MEUR per unit in every region — the cost Veda's
settings give the energy dummy `IMPNRGZ`. A UC is then violated only when it cannot be met at all, and the
dashboard shows how much each one is (overview, last chart).

Other observations (model data, left as they are):
- In BAU the model imports up to 171 Mt/yr of bioethanol (`IMPBIOETH`, 670 EUR/t ≈ 25 EUR/GJ, no import bound)
  for E85 in large cars. Whether this survives the corrected UCs (`uc-biofuel.dd`) is visible in the corrected run.
- Nuclear fuel is counted in tonnes of uranium (`tU`); the Sankey draws nuclear plants with a heat input of
  electricity / 0.33 (Eurostat's physical energy content method).

### 4.2 The energy balance of the Sankey as a validation tool

Every carrier node and every conversion node of the system Sankey balances (`dashboard/sankey.py`,
`system_links`); what does not flow from one node to the next is drawn explicitly:
- *Conversion losses & own use* — energy in minus energy out of the conversion processes (power plants,
  refineries, electrolysers, biofuel plants), and the energy used by processes with no energy output (CO2 capture);
- *Transport, distribution & storage losses* — the grid losses TIMES applies through `COM_IE` (`ELCHIG` 0.85–0.99,
  `HETHTH` 0.79–0.99), trade between regions, storage, and the distribution steps that are not drawn;
- *Produced, not used* — the surplus of a commodity balance: TIMES balances commodities as production ≥ consumption
  and throws the surplus away (`EQ_Combal` in the results);
- *Energy in material inputs* — energy out above energy in at processes that also take inputs not counted in PJ
  (wood → black liquor in pulp mills, pig iron → converter gas, CO2 → coal-bed methane);
- *Energy created (check data)* — energy out above energy in at a process with no such input: an efficiency above
  100 % in the data; *Used, not produced (check data)* — a deficit, which a TIMES solution should never have.
- *Dummy imports (infeasibility)* — energy from Veda's dummy import processes (`IMPNRGZ`...), which exist so that a
  balance the model cannot meet does not make it infeasible: energy from nowhere at 2222 MEUR/PJ.

The table "Energy balance checks" under the Sankey lists each of these by process or commodity. What it found in
the published data (BAU_ucfix, 2030 unless said):

| Finding | Size | Cause | Fixed in v2 |
|---|---|---|---|
| Final fuels produced and thrown away: residential coal, gas, biomass, district heat; commercial coal, gas | 0.5–0.8 EJ/yr 2016–2030; residential biomass up to 1.1 EJ/yr in BAU 2060 | `zatemp_calibration.dd` sets minimum production bounds (`COM_BNDPRD LO`) on 13 final fuels for 2015 and 2030 (and, with interpolation option 5, the 2030 one up to 2060 for RSDBIO, COMBIO, RSDHET, COMHET). A minimum on *production* that the end uses do not consume is thrown away at no cost | C2 |
| Existing CHP plants giving out more energy than they take in (`ECHP_HFO_thermal` 130 %, `ECHP_naturalgas_thermal` 110 %...) | ~10 PJ/yr | `power_from_jrc-idees-2015.dd` updates the heat-to-power ratio `NCAP_CHPR` (all vintages) and the electrical efficiency of vintage 2010 only; the older vintages keep the base.dd efficiencies (29–39 % electrical), up to 178 % in total with the new ratio (417 vintage values, 8 plant types) | C4 |
| Refinery heat (`SUPREFHTH00`) with no input | 6.5 PJ/yr | its input `HETHTH` has no efficiency (`ACT_EFF`) | not yet |
| Coal mined and thrown away (`COABRO`, `COALIG`, `ELCCOL` in 2020–2025), `SUPCOA` and coke over-produced, refinery co-products (`SUPRPP`, `OILNAP`) | 0.2–1 EJ/yr until 2030 | minimum activity bounds of mines and coke ovens, fixed output shares of refineries | not yet |
| Dummy imports of energy, demand services and materials (`IMPNRGZ`, `IMPDEMZ`, `IMPMATZ`), Veda's last-resort slacks at 2222–5555 MEUR per unit | 112 (region, period, commodity) in BAU_v2, mostly 2010–2016: geothermal resource, space cooling and heating services of buildings, paper and aluminium demand; NetZero also raw iron in 2050 (18 Mt) | the base-year data cannot be balanced by the model's processes (e.g. existing devices too small for the base-year demand) | not yet |
| Blast-furnace and coke-oven gas thrown away | 20–40 PJ/yr | by-products, flared: plausible | – |
| Bioenergy feedstocks in kt (`BIOLGCFS`, `BIOSUGFS`...) and isobutylene for ETBE had no PJ factor in the Sankey | – | a gap of the Sankey itself: factors added in `build_names.py` from the model's own preparation processes (`PTBIOLGC`: 1,790 PJ of wood → 99,461 kt = 0.018 PJ/kt) | dashboard |

Also visible: wave and tidal "potential" thrown away in NetZero 2025–2035 (~21 PJ in every region, landlocked
ones too). The resource processes have no cost and no bound, so any amount is optimal; the barrier without
crossover returns a point inside that set. It is not a data error, and the table says so.

### 4.3 The corrected cases v2

`JRC_BAU_v2` and `JRC_NetZero_v2` (`scripts/make_corrected_case.py <published case> cases/<case>_v2
data/<case>`): the published DD files (linked), two of them as filtered copies of the same name, plus two files
included after the others:

| | Correction | Where | Why |
|---|---|---|---|
| C1 | `IMPDUCZ` costs 2222 MEUR per unit | `zz_ucdummy_cost.dd` | section 4.1 (as `_ucfix`) |
| C2 | the 1,020 `COM_BNDPRD LO` lines are dropped; the upper bounds are kept | `zatemp_calibration.dd` (copy) | they force fuel to be produced and thrown away rather than consumed (4.2): where the end uses take less, the rest is waste. Dropping them removes the waste, and the floor where the end uses did take that much (industry, transport fuels). Turning them into real consumption floors (equality balance) is the alternative; it may make the model infeasible where the end-use devices cannot take that much |
| C3 | the floors on the share of district heat in commercial space heating (`RCUC-Lo_C_ES-SH-*_HET`) are dropped in the 76 (region, UC) pairs where the `_ucfix` BAU optimum violates them (`scripts/corrections/dh_floors_dropped.csv`) | `uc_rsd-com.dd` (copy, `UC_R_EACH`) | they need more commercial district heat than the calibrated maximum (`COM_BNDPRD UP` of `COMHET`) allows, already in 2016: e.g. DE, offices alone need 18 % of 222 PJ while all commercial district heat is capped at 61–72 PJ. They were the largest UC violation of `_ucfix` (55–75 % of the penalty). Where they can be met they bind (dual > 1 MEUR/PJ in most regions) and are kept |
| C4 | the 417 base.dd efficiencies of existing CHP vintages that exceed 100 % with the JRC-IDEES ratio get the JRC-IDEES-2015 efficiency of the same plant | `zz_corrections.dd` | 4.2 |

Not corrected yet (the next candidates): the refinery heat without input; forced mining and coke production;
the remaining UC violations of `_ucfix` (base-year calibration UCs for 2010–2016: `UCE_Base-*`,
`TUC_EU-ElcTransCons-R`, `UC_VARI_MINDISP`; capacities of the existing fleet above their bounds:
`AU_ELC_HYPCAP`, `UC_VARU_CAP_EEPP_*`, `UC_AUCoalWithoutCCS`; pumped-storage discharge floors); the bioethanol
imports without bound.

### 4.4 The penalty-free cases v3

`JRC_BAU_v3` and `JRC_NetZero_v3`: v2 plus C5, so that no user-constraint penalty is paid and the objective is the
system cost. The UCs v2 cannot meet are not dropped but **relaxed to what the model reaches**: for each (region, UC,
period[, timeslice]) whose slack `IMPDUCZ` the v2 optimum uses, the right-hand side moves by that slack, plus 1 %
and 0.001 (a lower bound down for `<UC>_`, an upper bound up for `<UC>-`; an equality becomes a range from its old
value to the relaxed one); the other periods and regions of the same UC keep their values.

- `scripts/uc_bounds_db3.py` (on nic6) reads, from the run's `solution.db3`, the right-hand sides TIMES-OS applied
  (the bounds of `VAR_UCRT`/`VAR_UCRTS`, after interpolation); `scripts/uc_relaxation.py` computes the relaxed
  series, period by period, into `scripts/corrections/uc_relax_<case>.csv` (all 45–66 UCs concerned are regional:
  `UC_RHSRT`, `UC_RHSRTS`). The slack is an annual flow; in a UC by timeslice it counts with the timeslice's share of
  the year (`G_YRFR`), and that is the relaxation used there.
- `make_corrected_case.py ... --relax <csv>` removes the original lines of those (region, UC) pairs from whichever
  DD files hold them (about twenty) and writes the relaxed series in `zz_uc_relax.dd`, with the interpolation option
  -1 (each period's value as written).
- Once the penalty is gone, the optimum moves a little and a few relaxations are no longer enough, or another UC
  becomes binding: the relaxation is repeated from the v3 solution (`uc_relaxation.py ... <previous csv>` merges the
  lists) until the slack is gone. The lists in `scripts/corrections/` are the final ones.

What is relaxed, in short (the full list is the CSV): base-year calibration UCs for 2010–2016 (`UCE_Base-*`
interconnector imports/exports, `TUC_EU-ElcTransCons-R`, `UC_VARI_MINDISP`, `UC_VARU_*` capacities and activities of
existing plants), capacities of the existing fleet above their caps (`AU_ELC_HYPCAP` hydro, `UC_AUCoalWithoutCCS`),
pumped-storage discharge floors (`UC_PHS-STG_DischLimit`), commercial district-heat and electricity share floors in
the regions not covered by C3, industrial structure UCs (`TUC_Istruc_*`), electrolyser capacity floors in NetZero
(`UC_VARI_CAP_Electrol_*`), one interconnection target (`UC_Interconn_INV_MS_15pct`), geothermal limits
(`AU_ELC_GEOMIN`).

The relaxation was run in passes (v2 → v3, then twice from v3), because once the penalty is gone the optimum
moves a little. One UC needed more than its own slack: the geothermal cap `AU_ELC_GEOMIN` in the base periods
(2010–2012, AT, FR, IS). There the calibrated geothermal use (district heat `EEHP_DistHeating`, agriculture) is above
the cap, and the model covers the gap with dummy imports of `RENGEO`, `ELCGEO`, `AGRGEO` or with the UC slack
indifferently (both cost 2222 MEUR/PJ), so each pass moved more of it to the slack. The cap is raised by the whole
gap (`scripts/corrections/geo_baseyear_<case>.csv`, the extra input of `uc_relaxation.py`), which removes the
geothermal dummy imports as well: e.g. IS 2010, 23.7 PJ used for a cap of 12.4 PJ.

| Case | Objective (MEUR) | UC penalty | Dummy imports `IMPNRGZ` / `IMPDEMZ` / `IMPMATZ` (MEUR, NPV) |
|---|--:|--:|--:|
| JRC_BAU_v2 | 73,140,622 | 2,617,689 | 398,919 / 99,332 / 9,776 |
| JRC_BAU_v3 | 70,244,605 | 147 | 134,779 / 94,633 / 9,709 |
| JRC_NetZero_v2 | 78,126,855 | 2,634,463 | 311,291 / 144,684 / 27,164 |
| JRC_NetZero_v3 | 75,288,061 | 605 | 124,292 / 134,330 / 25,918 |

The UC penalty left in v3 is numerical: the barrier without crossover leaves every variable slightly positive, and
the slack's tiny values (at most 0.008 units, 0.07 in all for NetZero) times 2222 MEUR give a few hundred MEUR, a
few millionths of the objective. The energy system is that of v2: CO2, electricity and final energy do not move.

Veda's other dummies are still there: the imports `IMPNRGZ`, `IMPDEMZ`, `IMPMATZ` (2222–5555 MEUR per unit) that keep
an unbalanceable commodity from making the model infeasible. They are used mostly in the base years (building
heating and cooling services, geothermal resource, paper and aluminium demand; section 4.2) and also by the published
GAMS reference. Removing them is base-year calibration work, process by process (done in v4, section 4.5).

### 4.5 The cases without dummy imports v4

`JRC_BAU_v4` and `JRC_NetZero_v4`: v3 plus C6–C8, so that (nearly) nothing comes from Veda's dummy imports: no
energy, material or demand service from nowhere. In v3 they supplied 44 (BAU) and 49 (NetZero) units, in 300 and
358 (region, period, commodity), at 2222–5555 MEUR per unit. Each dummy import was traced, with the shadow prices of
the v3 run (`scripts/binding_db3.py` on nic6: the rows of the producers that bind), to what keeps the model's own
processes from supplying the commodity. Three causes cover most of it:

| | Cause | Correction | Where |
|---|---|---|---|
| C6 | the **existing stock is too small for the base-year demand**: in 2010–2016 the existing devices or plants (`PRC_RESID`) are at their capacity limit and new ones cannot be built yet, e.g. the Italian flat air conditioners make 14.1 of the 15.6 PJ of cooling the dwelling stock needs in 2010, Swiss "other electric" appliances 12.2 of 13.4 PJ, the Icelandic commercial heating stock a quarter of what the buildings need | the `PRC_RESID` series of the 273 processes concerned is scaled up by what the shortfall needs (× 1.01; median factor 1.06, a tenth of them above 2.4; Icelandic commercial heating 3.9, its electric heaters 12–20). A shortfall whose producers are not at their own limit is traced up their inputs (two steps), when an input is short (all its producers at their limit, or a shadow price at least half that of the dummy) | `scripts/dummy_relaxation.py` → `scripts/corrections/resid_v4_<case>.csv` → `zz_dummy_fix.dd` |
| C7 | **a real technology exists but costs more than the dummy**: the residential coolers of cold countries have annual availabilities of 0.0003–0.0006 (2–5 full-load hours a year: PL, RO, HU...), so a PJ of cooling costs about 2,300 MEUR in new devices, as much as the dummy (2222) | the last-resort slacks cost 10 times more: `IMPNRGZ`, `IMPMATZ` 22,220, `IMPDEMZ` 55,550, and the UC slack `IMPDUCZ` 22,220 MEUR per unit, so that a demand is met by real devices however expensive. This also removed the NetZero dummy raw iron of 2050 (7.8 Mt in 10 regions) | `zz_dummy_fix.dd` |
| C8 | **the region cannot produce the demand at all in that period** (no plant, or the plants' inputs are missing): e.g. Norwegian and Latvian steel in 2016 (the existing finishing plant has no crude steel to work), Maltese aviation and navigation in 2016, Slovak industry in 2025 (coke-oven gas) | the demand (`COM_PROJ` of that year) is lowered to what the region's plants produce (× 1.01): 16 demands in BAU, 18 in NetZero; also when the dummy feeds the demand through a chain of processes (followed down to the final demand, output per input), but only for a cut of at most 30 % of the demand and not through general carriers such as electricity | `scripts/dummy_relaxation.py --downstream` → `scripts/corrections/demand_v4_<case>.csv` → `zz_dummy_fix.dd` |

The UC relaxation (C5) was redone once from the v4 runs (`scripts/corrections/uc_relax_v4_<case>.csv`). The passes:
v3 → v4a (C6 from v3, C7) → v4b (C6 a second time, from v4a, and C8) → v4c/v4d (C8 through chains, UC pass).

| Case | Objective (MEUR) | UC penalty | Dummy imports, units (v3 → v4) | Dummy imports (MEUR, NPV, at the v4 price) | System cost without dummies and UC slack |
|---|--:|--:|--:|--:|--:|
| JRC_BAU_v3 | 70,244,605 | 147 | 44.0 | 239,121 | 70,005,337 |
| JRC_BAU_v4 | 70,645,077 | 223 | 7.6 | 356,885 | 70,287,969 |
| JRC_NetZero_v3 | 75,288,061 | 605 | 49.1 | 284,540 | 75,002,916 |
| JRC_NetZero_v4 | 75,549,236 | 888 | 4.3 | 234,171 | 75,314,177 |

The energy system hardly moves (section 0): the dummies were a few PJ in a 45 EJ system. The system cost rises by
0.2–0.4 % because real devices now replace energy from nowhere. In the Sankey's balance checks, the energy from dummy
imports in BAU falls from 19.4 to 2.1 PJ in 2010, 2.3 to 1.4 PJ in 2016 and 2.6 to 1.0 PJ in 2050. "Produced, not used"
grows by 370 PJ in BAU 2016, but not because of v4: it is Norwegian pipeline gas in the summer timeslice (328 PJ) and
coke, whose production costs nothing at the margin there (shadow price 0), so that the barrier's interior point
throws some away or not (v3's did not) at the same cost — a tie to break with a small cost on the surplus, not a
data error of the kind of section 4.2.

NetZero v4 ends within 1e-5 of the optimum ("sub-optimal termination", as v3); a first run without `Seed=7`
stopped at 3e-4 with a point that was not clean (negative demand-dummy flows), so the case was run again with another
`Seed`, which changes the barrier's path and nothing else (`runs_v4e`). The UC penalty left (888 MEUR) is the slack's
noise at the new price. Its "thrown away" of 2030 grows by 200 PJ, but those are building-retrofit elements
(`Bldg_*`, not energy) and Polish coal at a shadow price of 0, the tie described above.

**What is left** (a few units, listed by `scripts/dummy_relaxation.py`; data gaps of small regions that a scaling or a
demand cut would not fix without distorting the region, left visible rather than hidden):

| What | Where (BAU v4) | Units | Why it is left |
|---|---|--:|---|
| space heat of buildings, 2010 (`NR_ES-*-SpHeat`, `R_ES-*-SpHeat*`) | IS | 2.2 PJ | Iceland's building stock is used at a fixed rate (`NCAP_AF` FX 1), and the heat its 2010 services need is more than the heating stock and the calibrated district heat/geothermal supply give; scaling the devices (C6, up to 20×) only moves the gap to the heat supply, and the demands cannot be lowered (the stock is used whatever the demand) |
| residential space heat, 2030–2060 (`R_ES-SD-SpHeat`, `R_ES-DH-70-SpHeat`) | LU, CY | 2.4 PJ | not a base-year matter: the combined space/water heaters available have a minimum utilisation (`NCAP_AFA LO` of `hdd.dd`) and a cap on space heat per capacity, so that even at 22,220 MEUR/PJ no mix of new devices delivers the last few PJ; a device-data question for those two regions |
| raw iron, 2016 (`MISRIR`) | LU | 0.9 Mt | Luxembourg's arc furnace has spare capacity but not enough scrap; the oxygen-steel route left needs raw iron, which nothing in Luxembourg makes. Lowering the steel demand would cut it by 87 % |
| industrial fuels, 2016–2025 (`IOIOTH`, `INMOTH`, `BIOSLU`, `INDSLU`) | LU | 0.9 PJ | the "other industries" process uses only coke-oven gas (`INDCOB`), which Luxembourg does not have, and the non-metallic minerals one a coal/sewage-sludge mix whose sludge supply is bounded at 0 (`MINBIOSLU1`): missing supply routes, not too much demand |
| peak capacity of the low-availability plants, 2016 (`LowAF_Peak_LowAF`) | LU, EE (DK in NetZero) | 0.8 | the peak-contribution term of the "LowAF" power plants in a calibration year |
| hydrogen coaches, 2016–2020 (`TRAGH2`) | MT | 0.2 PJ | a share of Malta's coaches runs on hydrogen, which Malta has no supply of |
| alumina, copper scrap (`MALCAL`, `MCUSCU`), all periods | IS, CY | 0.25 Mt | material flows with no supplier in the region (alumina for Icelandic aluminium: lowering the aluminium demand would remove all of it) |

NetZero v4 keeps the same kinds, smaller: Icelandic building heat in 2010 (2.2 PJ), the Danish low-availability peak
term in 2016 (0.9), Luxembourg's industrial fuels (0.6), Maltese hydrogen coaches (0.2), Icelandic alumina (0.3);
no Luxembourg/Cypriot heating after 2030 and no raw iron.

## 5. How to run the model (nic6)

The studio (section 8) does all of this for any scenario: `./studio.sh run <scenario> --on nic6`. What follows
is how it was done by hand, and what the studio's nic6 backend automates.

**Clusters and ssh.** Every ssh, rsync or scp to the CÉCI clusters goes through the `gwceci` gateway, whose
administrators asked us (3-4 December 2026) to stop making a new connection about every minute. So: (1) the `Host`
sections of `gwceci`, `nic5` and `nic6` in `~/.ssh/config` multiplex their connections (`ControlMaster auto`,
`ControlPath ~/.ssh/cm-%r@%h:%p`, `ControlPersist 10m`), and the scripts refuse to reach a cluster without it
(`require_mux` in `backends/lib.sh`); (2) jobs are polled at most every 5 minutes (10 for xl2times and full solves),
one loop per job, several commands in one ssh. The rules, the checks and what changed: `docs/data/clusters.md`.

```bash
ssh nic6
cd $GLOBALSCRATCH/TIMES
# one-time installation (already done): clones + setup
git clone -b ises-eu-times https://github.com/squoilin/TIMES-OS.git     # our fork: the fix of section 3, the optional
                                                              # noise cleanup and infinite stand-ins of the Gurobi interface
git clone --filter=blob:none --sparse https://github.com/squoilin/TIMES-OS-models.git
(cd TIMES-OS-models && git sparse-checkout set JRC-EU-TIMES)
source nic6_env.sh && python $TIMESOS/TIMES.py setup      # ~30 min; the example at its end fails on the login node only
sbatch test_demo_nic6.sbatch                                 # optional smoke test on a compute node
# the two scenarios
sbatch --job-name=JRC_BAU     --cpus-per-task=40 --time=0-04:00:00 run_times_nic6.sbatch JRC_BAU
sbatch --job-name=JRC_NetZero --cpus-per-task=48 --time=0-05:00:00 run_times_nic6.sbatch JRC_NetZero
# the corrected cases (section 4): build them, then run them the same way
for c in JRC_BAU JRC_NetZero; do python make_ucfix_case.py $MODELS/JRC-EU-TIMES/$c cases/${c}_ucfix; done
sbatch --job-name=JRC_BAU_ucfix     --cpus-per-task=40 --time=0-04:00:00 run_times_nic6.sbatch JRC_BAU_ucfix
sbatch --job-name=JRC_NetZero_ucfix --cpus-per-task=48 --time=0-05:00:00 run_times_nic6.sbatch JRC_NetZero_ucfix
squeue -u $USER; tail -f logs/JRC_BAU_<jobid>.out
```

The corrected cases v2 (section 4.3) are built on this machine, which has the parsed DD data (`data/<case>/`), and
copied to nic6 (the links to the published DD files are relative and resolve in the same layout there):

```bash
for c in JRC_BAU JRC_NetZero; do .venv/bin/python scripts/make_corrected_case.py TIMES-OS-models/JRC-EU-TIMES/$c cases/${c}_v2 data/$c; done
rsync -a cases/JRC_BAU_v2 cases/JRC_NetZero_v2 nic6:/scratch/ulg/thermlab/squoilin/TIMES/cases/
```

```bash
ssh nic6 'cd $GLOBALSCRATCH/TIMES && sbatch --job-name=JRC_BAU_v2 --cpus-per-task=40 --time=0-04:00:00 run_times_nic6.sbatch JRC_BAU_v2 && GRB_EXTRA="--solver-option BarHomogeneous=1 --solver-option BarIterLimit=5000" sbatch --job-name=JRC_NetZero_v2 --cpus-per-task=48 --time=0-09:00:00 run_times_nic6.sbatch JRC_NetZero_v2'
```

The penalty-free cases v3 (section 4.4): the relaxation lists are in `scripts/corrections/`; to build and run them:

```bash
for c in JRC_BAU JRC_NetZero; do .venv/bin/python scripts/make_corrected_case.py TIMES-OS-models/JRC-EU-TIMES/$c cases/${c}_v3 data/$c --relax scripts/corrections/uc_relax_$c.csv; done
rsync -a cases/JRC_BAU_v3 cases/JRC_NetZero_v3 nic6:/scratch/ulg/thermlab/squoilin/TIMES/cases/
```

```bash
ssh nic6 'cd $GLOBALSCRATCH/TIMES && TIMES_GRB_INF=0 sbatch --job-name=JRC_BAU_v3 --cpus-per-task=40 --time=0-04:00:00 run_times_nic6.sbatch JRC_BAU_v3 && GRB_EXTRA="--solver-option BarHomogeneous=1 --solver-option BarIterLimit=5000" sbatch --job-name=JRC_NetZero_v3 --cpus-per-task=48 --time=0-09:00:00 run_times_nic6.sbatch JRC_NetZero_v3'
```

A new relaxation pass, after a run: list the UCs whose slack the run uses, read their bounds from its
`solution.db3` on nic6 (`python uc_bounds_db3.py <run>/solution.db3 ucs.txt bounds.csv`, with TIMES-OS's Python), then
`.venv/bin/python scripts/uc_relaxation.py <case> bounds.csv new.csv scripts/corrections/uc_relax_<case>.csv` and
rebuild. With the infinite stand-ins (`TIMES_GRB_INF`, the default) Gurobi's default barrier breaks down on BAU v3,
the homogeneous one does not; without them the default one solves it. The dashboard's v3 results are those of
`runs_v3d` (BAU) and `runs_nz3c` (NetZero) on nic6.

The cases without dummy imports v4 (section 4.5), from the lists in `scripts/corrections/` (`*_v4_<case>.csv`):

```bash
for c in JRC_BAU JRC_NetZero; do .venv/bin/python scripts/make_corrected_case.py TIMES-OS-models/JRC-EU-TIMES/$c cases/${c}_v4 data/$c --relax scripts/corrections/uc_relax_v4_$c.csv --resid scripts/corrections/resid_v4_$c.csv --demand scripts/corrections/demand_v4_$c.csv --dummy-cost 10; done
rsync -a cases/JRC_BAU_v4 cases/JRC_NetZero_v4 nic6:/scratch/ulg/thermlab/squoilin/TIMES/cases/
```

```bash
ssh nic6 'cd $GLOBALSCRATCH/TIMES && export OUTDIR=$PWD/runs_v4d GRB_EXTRA="--solver-option BarHomogeneous=1 --solver-option BarIterLimit=5000" && sbatch --job-name=JRC_BAU_v4 --cpus-per-task=40 --time=0-05:00:00 run_times_nic6.sbatch JRC_BAU_v4 && OUTDIR=$PWD/runs_v4e GRB_EXTRA="$GRB_EXTRA --solver-option Seed=7" sbatch --job-name=JRC_NetZero_v4 --cpus-per-task=48 --time=0-09:00:00 run_times_nic6.sbatch JRC_NetZero_v4'
```

A pass of the dummy-import corrections, after a run with duals (BAU): `dummy_relaxation.py --pairs <case> pairs.txt`
lists the dummy-supplied commodities, their producers, their inputs' producers and their consumers' sibling routes;
`python binding_db3.py <run>/solution.db3 pairs.txt bind.csv` (on nic6) extracts their binding rows;
`dummy_relaxation.py <case> bind.csv resid.csv <previous resid.csv> demand.csv` scales the existing stocks (C6) and
lowers the demands no plant can make (C8); `dummy_relaxation.py --downstream <case> demand.csv` lowers the final
demands fed by what is left (30 % at most). NetZero ends without duals ("sub-optimal termination"): it takes the
stock list of BAU (the base years are the same data) and its own `--downstream` cuts. The UC slack left is relaxed
as for v3. The v4 results of the dashboard are those of `runs_v4d` (BAU) and `runs_v4e` (NetZero, `Seed=7`) on nic6.

**Following a run.** `scripts/progress_nic6.sh [case ...]` (from this machine) prints the queue and, for each run,
its stage and the last line of Gurobi's log: barrier iteration, primal and dual objective, primal and dual
infeasibility, complementarity, time — or the pushes left in crossover — and the verdict when done. A barrier that
converges shows the two objectives meeting and the infeasibilities falling by orders of magnitude; one that
stalls keeps them flat for tens of iterations. `scripts/uc_slack_report.sh <file.vd>` lists the user constraints a
run violates; `scripts/lp_coef_report.py <run>/gamslp` (during a solve) and `scripts/db3_bounds_report.py
<run>/solution.db3` show the magnitudes in the LP, by TIMES name for the latter; `scripts/db3_violations_report.py
<run>/solution.db3` lists, by TIMES name, the rows and bounds a non-optimal solution violates most (where the barrier
is stuck). The `JRC_NetZero_v2` result in the dashboard is the run of `$GLOBALSCRATCH/TIMES/runs_inf2` (fetched with
`REMOTE_RUNS=/scratch/ulg/thermlab/squoilin/TIMES/runs_inf2 scripts/prepare_case.sh JRC_NetZero_v2`).

`nic6_env.sh`, `run_times_nic6.sbatch` and `test_demo_nic6.sbatch` are copies of the files in `scripts/` here.
nic5 (batch partition, Gurobi 12) is a second solve site, set up on 30 Nov 2026 the same way (`scripts/nic5_env.sh`,
`python TIMES.py setup` on the login node; the DemoS_012 example passes there): `./studio.sh run <scenario> --on nic5`
(studio.toml `backends.nic5`: the nic6 backend script with nic5's host, environment script and partition).
Options of `run_times_nic6.sbatch` through the environment: `GRB_EXTRA` (more Gurobi options), `OUTDIR` (result
folder), `CASES_DIR` (where the corrected cases are), `TIMES_GRB_TINY` (default 1e-12; 0 turns the cleanup off), `TIMES_GRB_INF` (default 9.99e6, 0 turns it off; it makes the data's ±9,999,999 stand-ins infinite, patch `0003`; it applies to row bounds too, so it must stay above every real bound: the largest in JRC-EU-TIMES is the EU CO2 cap of 3.8 million kt).
The corrected NetZero as used: `OUTDIR=$GLOBALSCRATCH/TIMES/runs_tiny GRB_EXTRA="--solver-option BarHomogeneous=1"
sbatch --job-name=JRC_NetZero_ucfix --cpus-per-task=48 --time=0-04:00:00 run_times_nic6.sbatch JRC_NetZero_ucfix`
(fetch with `REMOTE_RUNS=/scratch/ulg/thermlab/squoilin/TIMES/runs_tiny scripts/prepare_case.sh JRC_NetZero_ucfix`).
Results land in `$GLOBALSCRATCH/TIMES/runs/<case>/`: `report_<case>.txt` (first line: the verdict, then time and
memory, then the comparison with the GAMS objective), `jrc_*_julia.vd/.vde/.vds` (Veda result files),
`solution.db3` (every column and row with level and marginal), `julia.log`, `gamslp.log` (Gurobi's log).

## 6. How to build the dashboard data and start the dashboard (local machine)

```bash
cd /sylvain/mount/git/TIMES
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt && .venv/bin/pip install -e xl2times   # once
# the phase-1 builders of the formula-heavy templates also need LibreOffice (soffice), e.g. apt install libreoffice-calc
.venv/bin/python scripts/build_glossary.py TIMES-OS data/glossary.json                # once
scripts/prepare_case.sh JRC_BAU          # inputs + fetch results from nic6 + convert
scripts/prepare_case.sh JRC_NetZero
for c in JRC_BAU JRC_NetZero; do .venv/bin/python scripts/make_ucfix_case.py TIMES-OS-models/JRC-EU-TIMES/$c cases/${c}_ucfix; done
scripts/prepare_case.sh JRC_BAU_ucfix
scripts/prepare_case.sh JRC_NetZero_ucfix
.venv/bin/python dashboard/app.py        # then open http://127.0.0.1:8050
```

## 7. The dashboard

`.venv/bin/python dashboard/app.py` serves it at http://127.0.0.1:8050 (`--host 0.0.0.0 --port <n>` to share it
on the network). Scenario selectors list the latest corrected cases first; hovering a scenario name shows what
it is. **Energy units**: the switch in the header shows energy in TWh (default) or in the model's PJ: Sankey,
overview charts, balance checks, and in the results explorer the flows and balances of energy commodities, the
activities of processes measured in PJ and the prices per unit of energy (MEUR/TWh); capacities, costs, materials
and emissions keep their units.

| Tab | What it shows |
|---|---|
| **Overview** | Objective of each scenario; CO2 emissions by sector (with the model's total `TOTCO2`); electricity generation by fuel; final energy by sector; primary supply; and the use of the user-constraint slack `IMPDUCZ` (section 4). For the EU total or one country. |
| **Energy flows (Sankey)** | Plotly Sankey of one scenario, period and region. *System* views (sectors & carriers, or sub-sectors & fuels) and a *one commodity* view (what produces and consumes e.g. `ELCHIG`). Hovering a node lists the largest processes or commodities behind it, with their descriptions; hovering a link lists the processes making it. |
| **Results explorer** | Any of the 42 result attributes of the Veda file (`VAR_FOut`, `VAR_Cap`, `EQ_CombalM`...), filtered by region, commodity, process, sector or carrier, summed by the dimension of your choice, as stacked bars or lines, for one or several scenarios; the records below in a sortable, filterable table (CSV export). |
| **Inputs explorer** | Every parameter and set of the DD files (`NCAP_COST`, `ACT_EFF`, `COM_PROJ`, `TOP`...), effective values (last file wins, as in TIMES) or every record with the file it comes from; a chart by year; several scenarios side by side to see what a scenario file changes. |
| **Scenarios & runs** | The studio (section 8): the scenarios and their state; build one, run its **pre-run checks**, start it on a backend; the runs with their state and progress, the selected run's live solver log and barrier progress, stop or kill it, fetch its results for the other tabs, verify it against its reference; a form for a new scenario with its parameter overrides. |
| **Look up a code** | Free-text search over parameters, result attributes, processes, commodities, user constraints and index names, by code or by words; for a single process or commodity, its topology (what goes in and out, with descriptions). |

**Making sense of TIMES names.** Every code carries its meaning wherever it appears:
- *dropdowns* show `CODE — description` and can be searched by either (type "heat pump" to find `RSD...` processes);
- *chart legends and hover texts* show the code with its description;
- *tables* have tooltips on code cells (the description) and on column headers (what the index means:
  `ALLYEAR` = year or vintage, `CUR` = currency, `BD` = bound type...), and input tables rename the `d1..d8`
  columns to the parameter's index names (`REG, ALLYEAR, PRC, CUR` for `NCAP_COST`);
- an *info box* explains the selected parameter or result attribute in plain words (e.g. `EQ_CombalM`: the
  commodity's shadow price, MEUR/PJ = EUR/GJ; for CO2 the carbon price).

The meanings come from: the model's own descriptions (`PRC_DESC`, `COM_DESC`, `UC_N` in the DD files, ~2,800
processes, ~1,400 commodities, ~350 user constraints); the TIMES v4.9.8 declarations (short text of all ~1,200
TIMES parameters and sets); and `scripts/glossary_curated.json`, hand-written explanations of the 58 Veda result
attributes, the index dimensions and the most used input parameters (after the TIMES documentation).

**How the Sankey groups things** (`scripts/build_names.py`, `dashboard/sankey.py`; check the hover texts when
in doubt):
- commodities → *carriers* by the JRC-EU-TIMES naming convention: a sector prefix (`RSD`, `COM`, `TRA`, `IND`,
  `AGR`, `ELC`, `SUP`...) and a fuel code (`ELC`, `GAS`, `DST`, `GSL`, `BIO`, `H2`...): `RSDGAS` is natural gas used
  in the residential sector. Emissions, materials, demand services and the dummy commodities of user
  constraints are left out;
- processes → *sectors* from their TIMES type (`PRC_MAP`: ELE, CHP, HPL, STG, IRE...), their code (`MIN*`
  production, `IMP*`/`EXP*` trade with the rest of the world, `TB_*`/`TU_*` trade between regions, `BLD*`
  blending...) and, for end uses, the sector of the fuels they take in;
- a process whose energy inputs and outputs are one carrier (grids, distribution, `RSDELC00`) is skipped, and
  two opposite links between the same nodes are netted, so the diagram shows conversions, not bookkeeping;
- fuels counted in kilotonnes (blending stocks, biofuels) are converted with their heating values
  (`PJ_PER_KT` in `build_names.py`); nuclear heat = electricity / 0.33;
- every carrier and conversion node balances: losses, energy produced and thrown away, and energy that appears
  from nowhere are drawn as links to or from their own nodes (section 4.2), and listed in the table under the
  diagram;
- nodes are pinned to five columns — sources (production, imports), primary carriers, conversion (power, refineries,
  hydrogen, blending, storage), final carriers, end uses — so that only real loops (power-to-X-to-power) go
  backwards.



## 8. The studio: define, check, run and explore scenarios

The studio (`studio/`) is one tool for the whole cycle, from the command line (`./studio.sh`) or from the
dashboard's **Scenarios & runs** tab: a scenario is defined in a text file, built into a run folder, checked before
it is run, run on a backend (nic6, this machine, any server you describe in a short script), followed live,
stopped if needed, and its results are fetched into the dashboard.

### 8.1 In five commands

```bash
./studio.sh scenarios                                  # what there is: built? data? last run?
./studio.sh check JRC_BAU_v4                           # the pre-run checks (8.3)
./studio.sh run JRC_BAU_v4 --on nic6                   # build if needed, upload, submit; prints the run id
./studio.sh status JRC_BAU_v4                          # state, stage, Gurobi's last barrier line, verdict
./studio.sh log -f JRC_BAU_v4                          # Gurobi's log, live (--console: TIMES-OS's output)
```

```bash
./studio.sh fetch JRC_BAU_v4 && ./studio.sh verify JRC_BAU_v4     # results into data/JRC_BAU_v4/, objective vs reference
```

A run is named by its id (`JRC_BAU_v4-20261128-134748`), by its scenario (its last run) or `last`. `./studio.sh
stop <run>` interrupts Gurobi, which stops and keeps its best point (the run then writes its results as for an
iteration limit, TIMES-OS patch 0004); `--hard` kills the run. `./studio.sh batch <scenario> ... --on nic6` starts
several. `./studio.sh <command> --help` for the options (`--option Seed=7` for one more solver option, `--solver
highs`, `--cpus`, `--time`, `--dry-run` to see what would be sent).

### 8.2 Scenarios

`scenarios/<name>.toml`, one of two kinds:

```toml
# a published case, run as it is
description = "Business as usual, as published in TIMES-OS-models ..."
source = "TIMES-OS-models/JRC-EU-TIMES/JRC_BAU"
[solve]                                   # how it is run (defaults: studio.toml [solve])
options = ["Method=2", "Crossover=0"]
env = { TIMES_GRB_TINY = "0", TIMES_GRB_INF = "0" }
cpus = 40
time = "0-05:00:00"
[reference]                               # what a verified run gave: `studio verify` compares with it
objective = 47007790.0773536
tolerance = 1e-6
run = "nic6 runs/JRC_BAU (GAMS + CPLEX: 47,007,789.71)"
```

```toml
# derived from another scenario
description = "..."
base = "JRC_BAU_v4"
builder = ["scripts/make_corrected_case.py", "{base_dir}", "{case_dir}", "{base_data}", "--relax", "..."]  # optional
overrides = ["scenarios/my_case/overrides.csv"]   # optional: parameter values that replace the base's
extra_dd = ["scenarios/my_case/more.dd"]          # optional: DD files added to the run
```

A derived scenario's run folder (`cases/<name>/`) links the base's DD files (resolved to the published ones), copies
its run file under the new name, and writes the overrides into `zz_overrides.dd`, included after every other file
so that its values win. The **overrides CSV** has the columns `parameter, indices, value, unit, comment`; the indices
are those of the TIMES parameter, in its order, dot-separated (`COM_PROJ`: `region.year.commodity`, e.g.
`AT.2030.TCAR`; the Inputs explorer shows any parameter's dimensions and current values); a value given in `TWh`,
`MEUR/TWh`, `kt/TWh`, `GWh`, `EJ`, `Mtoe`... is converted to the model's PJ, without unit it is taken as it is; lines
whose parameter starts with `#` are comments. `[solve]` is inherited from the base unless set. `./studio.sh new
<name> --base <scenario> [--overrides <csv>]` (or the dashboard's form) writes a new scenario and a template CSV.

The catalogue: the ten JRC cases (published, `_ucfix`, `_v2`, `_v3`, `_v4` of BAU and NetZero, with the exact solver
settings and the objective of the run the dashboard shows), and `DemoS_012` (TIMES-OS's demo model, one region,
seconds with HiGHS on this machine) with `DemoS_012_test` (a demand changed in TWh, the example of a derived
scenario).

### 8.3 Pre-run checks

`./studio.sh check <scenario>` (or the tab's button) reads the run folder's DD files (converted to
`data/<scenario>/inputs_*.parquet` if needed) and reports what will make the model fall back on Veda's dummy imports
or on the user-constraint slack, throw energy away or trouble the solver: each check is a lesson of section 4, with
the evidence and the fix the corrected cases used (`studio/checks.py`).

| Check | Severity | Finds | In JRC_BAU (published) | In JRC_BAU_v4 |
|---|---|---|--:|--:|
| C01 | error | dummy imports or UC slack without a cost: a constraint violated for free (4.1) | `IMPDUCZ` free in 31 regions | none |
| C02 | error | a demand nothing in its region produces | none | none |
| C03 | warning | base-year demand above what the existing stock can deliver (stock × availability vs demand + the services the fixed-use building stock needs), no investment possible yet (4.5, C6) | 33 (region, commodity), 7.3 units | 1 (0.0003) |
| C04 | warning | a technology whose output costs more than the dummy (near-zero availability: 2-5 full-load hours) (4.5, C7) | 474 | 189 (at ×10 price) |
| C05 | warning | an input no process and no trade supplies in its region | none | none |
| C06 | warning | production floors `COM_BNDPRD LO`: thrown away when not consumed (4.2, C2) | 317 (region, commodity) | none |
| C07 | warning | CHP vintages above 100 % in total (efficiency and heat-to-power ratio from different files) (4.2, C4) | 426, up to 178 % | 9, up to 116 % |
| C08 | info | bounds at ±9,999,999 (run with `TIMES_GRB_INF`) | 124 `COM_BNDNET` | same |
| C09 | info | bounds and stocks below 1e-12 (run with `TIMES_GRB_TINY`) | 20 | same |
| C10 | info | the dummies' prices, `VAR_UC` | 2222 / 5555, VAR_UC YES | 22,220 / 55,550 |
| C11 | warning | a capacity bound (FX/UP) below an earlier fixed or lower one of the same process within its technical life: new capacity cannot retire early, so the model is infeasible (the first regeneration from the workbooks, `docs/data/phase0.md`) | none | none |

How well C03 foresees: of the 34 base-year shortfalls it lists on the published BAU, 33 were met by a dummy import
in the v3 run (the 34th is 0.0003 units); it finds the stock-limited cases, 7.3 of the 25.3 units of 2010 dummy
imports, but not those limited further up an input chain (Icelandic geothermal heat, Swedish pulp), which only a
solve shows: the Sankey's balance checks and `scripts/dummy_relaxation.py` (4.5) take over there. A check is a sign,
not a proof: the model may find another way.

### 8.4 Backends

A backend is a script, declared in `studio.toml`, that answers six verbs; the contract and a plain-ssh example are in
`backends/TEMPLATE.sh`:

| Verb | Does | Prints |
|---|---|---|
| `start <run_id> <case_dir>` | puts the run folder where TIMES-OS runs, starts the run | `JOB <id>` |
| `status <run_id>` | asks the scheduler or the process, reads the run folder | `STATE`, `STAGE`, `PROGRESS` (last barrier line), `VERDICT`, `OBJECTIVE` |
| `log <run_id> <n> [solver\|console]` | the last lines of Gurobi's log (or HiGHS's in `julia.log`), or of TIMES-OS's output | the lines |
| `follow <run_id> [solver\|console]` | the same, live | |
| `stop <run_id> --soft\|--hard` | interrupt the solver (it keeps its best point) / kill the run | |
| `fetch <run_id> <dir>` | copy the report, Veda files, logs (and `solution.db3` with `--db3`) | |

The studio passes the scenario's settings as environment variables (`STUDIO_SOLVER`, `STUDIO_SOLVER_OPTIONS`,
`STUDIO_ENV`, `STUDIO_CPUS`, `STUDIO_TIME`...) and the backend's own `env` from `studio.toml`; `backends/lib.sh` has
the TIMES-OS command line (`times_args`) and the reading of a run's stage and progress (`run_status`).

- `nic6` (`backends/nic6.sh`): rsync of the run folder to `$NIC6_ROOT/studio/cases/<run_id>/<case>/` (the run's own
  copy: two run folders with the same name, the regenerated BAU and NetZero `case`, must not share one; links to the
  published DD files copied as files), a job script written next to the run, `sbatch`; `squeue`/`sacct` for the state; `srun --overlap
  pkill -INT` to interrupt Gurobi inside the job; `scancel`. For another Slurm cluster: copy it, change the host, the
  root, the environment script and the `sbatch` line. It stops unless ssh to the host is multiplexed (`require_mux`),
  and each verb is one ssh: a script that polls `studio status` does it every 5 minutes at most
  (`docs/data/clusters.md`).
- `local` (`backends/local.sh`): TIMES-OS on this machine (`TIMES-OS/`, installed with `python TIMES.py setup`, which
  puts Julia, its packages and a Python environment in that folder), detached with `setsid`; signals to the process
  group to stop it. This machine has 15 GB: JRC-EU-TIMES (40 GB, Gurobi) runs on nic6; the local backend is for
  small models (DemoS_012 solves in seconds with HiGHS) and for testing.

### 8.5 Runs and results

Each run has a record in `runs/registry/<run_id>.json` (scenario, backend, job, options, state, progress, verdict,
objective). `fetch` copies the results to `runs/<run_id>/` and converts them with the run folder's inputs into
`data/<scenario>/` (`--as <name>` for another name, e.g. to keep two runs of one scenario side by side): the other
tabs of the dashboard list it at the next change of tab. `verify` compares the objective with the scenario's
`[reference]`.

### 8.6 Tests

```bash
.venv/bin/python -m pytest                 # 21 tests, ~20 s
.venv/bin/python -m pytest -m slow         # + 2 real TIMES-OS runs of the demo model on this machine (~30 s)
```

- `test_units.py`: PJ, TWh and compound units (MEUR/TWh, kt/TWh), both ways;
- `test_xlsx2csv.py`: one CSV per sheet, values as stored, trailing empty cells, formulas, the reference workbooks;
- `test_scenarios.py`: the catalogue, the chain of bases and their solve settings, a derived run folder (links,
  run file, overrides in TWh converted to PJ, no `expected.json` carried over), refused inputs;
- `test_runs.py`: the life of a run through a fake backend (`tests/fake_backend.sh`) that writes what a Gurobi run
  leaves, read by `backends/lib.sh`; the command line; `lib.sh`'s TIMES-OS command line and run stages;
- `test_checks.py`: what each check finds in the published BAU and that v4 fixed it; C03 against v3's dummy imports;
- `test_dashboard.py`: the Sankey, its balance checks, the final energy and the overview charts in TWh are the PJ
  ones / 3.6; the results explorer's units (flows, prices per TWh, activities, capacities untouched); the new tab;
- `test_local_run.py` (slow): DemoS_012 run, verified against its published objective, fetched; a run killed.

The tests use the folders of this project's data where they exist (`data/<case>/`) and are skipped where they do
not; their temporary files go to `tmp/pytest` (`pytest.ini`), not to `/tmp`.

### 8.7 The scenarios run again through the studio

To validate the studio end to end (build, upload, Slurm, follow, fetch, verify), the JRC cases were submitted to
nic6 with `./studio.sh run JRC_BAU --on nic6` and `./studio.sh batch ...`, with the settings recorded in their TOML
files, and compared with the runs the dashboard shows. One run per scenario; at the user's request the runs of the
intermediate versions still queued or running were cancelled (`./studio.sh stop <run> --hard`), keeping the
published BAU, `_ucfix` and the last version, v4:

| Scenario | Rerun | Objective (MEUR) | Reference | Relative difference |
|---|---|--:|---|--:|
| JRC_BAU | `JRC_BAU-20261128-133716` | 47,007,790.077354 | nic6 `runs/JRC_BAU` | 0 (SAME) |
| JRC_BAU_ucfix | `JRC_BAU_ucfix-20261128-134735` | 76,177,387.317237 | nic6 `runs/JRC_BAU_ucfix` | 0 (SAME) |
| JRC_BAU_v4 | `JRC_BAU_v4-20261128-134748` | 70,645,076.601465 | nic6 `runs_v4d/JRC_BAU_v4` | 0 (SAME) |
| JRC_NetZero_v4 | `JRC_NetZero_v4-20261128-134810` | 75,549,236.051645 | nic6 `runs_v4e/JRC_NetZero_v4` | 0 (SAME; "sub-optimal termination" at iteration 835, as the reference) |

The same settings give the same objective to the last digit, even for the NetZero barrier that stops short of
optimality (same iteration, same point): the solver's path is deterministic for a given number of threads, so a scenario's TOML file is enough to reproduce its result. The published BAU's rerun was also
fetched through the studio (`./studio.sh fetch JRC_BAU`, 34 s): its dashboard data are those of this run.
