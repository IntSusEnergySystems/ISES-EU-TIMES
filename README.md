# JRC-EU-TIMES with open-source TIMES (TIMES-OS) on nic6, and a dashboard to explore it

This folder runs the **JRC-EU-TIMES** energy system model (31 European regions, 2005–2060) with the open-source
toolchain only — no GAMS, no Veda — on the ULiège/CÉCI cluster **nic6** with **Gurobi**, and provides an
interactive **dashboard** (Plotly Dash) to explore both the model inputs and the results, including Sankey
diagrams of the energy flows, with plain-language explanations of TIMES's cryptic names.

<!-- RESULTS -->

## 1. What is where

| Path | What |
|---|---|
| `README.md` | this file: roadmap, decisions, how to run |
| `scripts/` | everything written for this project (run scripts for nic6, converters, glossary) |
| `dashboard/` | the Dash app (`app.py`), its data layer (`data.py`), the Sankey builder (`sankey.py`) |
| `data/glossary.json` | meanings of TIMES names (parameters, sets, index dimensions, result attributes) |
| `data/<case>/` | parquet tables of one scenario, built by the scripts (not in git; rebuild with `scripts/prepare_case.sh`) |
| `runs/<case>/` | Veda result files and run reports fetched from nic6 (not in git) |
| `TIMES-OS/` | clone of [kanors-emr/TIMES-OS](https://github.com/kanors-emr/TIMES-OS) (open TIMES in Python/Julia) |
| `TIMES-OS-models/` | sparse clone of [kanors-emr/TIMES-OS-models](https://github.com/kanors-emr/TIMES-OS-models), only `JRC-EU-TIMES/` |
| `.venv/` | local Python environment of the dashboard (on the large disk) |
| `tmp/` | all temporary files (pip cache, DuckDB spill files) — on the large disk, never on `/` |

On nic6 everything lives in `$GLOBALSCRATCH/TIMES` (`/scratch/ulg/thermlab/squoilin/TIMES`): the same two clones,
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

## 3. Decisions (and why)

| Decision | Why |
|---|---|
| TIMES-OS instead of GAMS TIMES | The task asks for the open-source versions; there is no GAMS on nic6. TIMES-OS reproduces TIMES v4.9.8's matrix exactly for these two cases (`report_*_matrix.txt` in the models repository). |
| Use the DD files of `TIMES-OS-models` as they are | They are what Veda 2.0 wrote from the official workbooks; re-generating them with the open Excel parser (`xl2times`) would add an unverified step. No data was missing: the 85/93 DD files of each case are complete, and the results are checked against the published GAMS objective. |
| Gurobi through `--gurobi` (gurobipy), barrier **without crossover** (`Method=2 Crossover=0`) | Gurobi is the licensed solver on nic6. The case's `cplex.opt` solves by barrier without crossover too (`lpmethod 4, barcrossalg -1`), so the solve is the same kind as the reference; crossover on 5–7 M rows would only add time. |
| Gurobi module 13.0.1 (not the default 14.0.0) | The CÉCI licence was tested with 13.0.1; TIMES-OS installs the `gurobipy` of the Gurobi version it finds. |
| 40 cores / 76 GB (BAU) and 48 cores / 91 GB (NetZero), 4–5 h | The published runs peaked at 34 GB (BAU) and 43 GB (NetZero) for preprocessor + Julia, plus 15–23 GB for the solver. nic6 caps memory at 1.9 GB per core, so memory sets the core count; a smaller request than 64 cores let the jobs start without waiting hours in the queue. |
| **Patch TIMES-OS** (`scripts/patches/0001-*.patch`, committed in the local clones here and on nic6) | TIMES-OS 1.4.x hands the model to Gurobi "directly" and first copies the bounds of every column into arrays sized by the *number* of columns. In both JRC cases the column indices have a gap (6,906,431 columns but an index 6,906,432), so the first runs stopped with `BoundsError` right after the model was built. The patch sizes the arrays by the largest index (5 lines in `times_eq/src/solution.jl`, `Handed`). After patching, TimesEq was recompiled once on the login node (`julia --project=.julia_env -e "using TimesEq"`, 6 min) so the jobs do not spend time compiling. The alternative, `TIMES_LP_DIRECT=0`, would keep JuMP's copy of the model in memory through the solve. |
| Setup on the login node, runs on compute nodes | Setup needs internet (pip, Julia packages). The login node limits threads: the example run at the end of setup failed there with `can't start new thread`; on a compute node it passes. Login and compute nodes have the same CPU (AMD EPYC 9655), so the natively compiled Julia code is valid on both. |
| All files on the large disk | `/` is 95 % full. Locally everything (venv, pip cache, DuckDB temp, data) is under this folder on `/sylvain/mount`; on nic6 under `$GLOBALSCRATCH` (`TMPDIR`, pip and Julia caches set in `nic6_env.sh`). |
| Dashboard in Plotly **Dash**, data in **parquet + DuckDB** | The results are tens of millions of records: DuckDB queries the parquet files on disk without loading them in memory (the local machine has 15 GB). Dash gives Plotly charts, including the Sankey, with interactive filters. |
| Descriptions from the model itself + the TIMES source | Process and commodity texts come from the DD files (`PRC_DESC`, `COM_DESC`, `UC_N`); parameter texts from the TIMES v4.9.8 declarations shipped with TIMES-OS; result attributes and index names from a curated glossary (`scripts/glossary_curated.json`, after the TIMES documentation). |

## 4. How to run the model (nic6)

```bash
ssh nic6
cd $GLOBALSCRATCH/TIMES
# one-time installation (already done): clones + setup
git clone https://github.com/kanors-emr/TIMES-OS.git
git clone --filter=blob:none --sparse https://github.com/kanors-emr/TIMES-OS-models.git
(cd TIMES-OS-models && git sparse-checkout set JRC-EU-TIMES)
(cd TIMES-OS && git am ../0001-Handed-size-the-bound-arrays-by-the-largest-MOI-vari.patch)   # the fix (section 3)
source nic6_env.sh && python $TIMESOS/TIMES.py setup      # ~30 min; the example at its end fails on the login node only
sbatch test_demo_nic6.sbatch                                 # optional smoke test on a compute node
# the two scenarios
sbatch --job-name=JRC_BAU     --cpus-per-task=40 --time=0-04:00:00 run_times_nic6.sbatch JRC_BAU
sbatch --job-name=JRC_NetZero --cpus-per-task=48 --time=0-05:00:00 run_times_nic6.sbatch JRC_NetZero
squeue -u $USER; tail -f logs/JRC_BAU_<jobid>.out
```

`nic6_env.sh`, `run_times_nic6.sbatch` and `test_demo_nic6.sbatch` are copies of the files in `scripts/` here.
Results land in `$GLOBALSCRATCH/TIMES/runs/<case>/`: `report_<case>.txt` (first line: the verdict, then time and
memory, then the comparison with the GAMS objective), `jrc_*_julia.vd/.vde/.vds` (Veda result files),
`solution.db3` (every column and row with level and marginal), `julia.log`, `gamslp.log` (Gurobi's log).

## 5. How to build the dashboard data and start the dashboard (local machine)

```bash
cd /sylvain/mount/git/TIMES
python3 -m venv .venv && .venv/bin/pip install pandas pyarrow "duckdb<2" plotly dash   # once
.venv/bin/python scripts/build_glossary.py TIMES-OS data/glossary.json                # once
scripts/prepare_case.sh JRC_BAU          # inputs + fetch results from nic6 + convert
scripts/prepare_case.sh JRC_NetZero
.venv/bin/python dashboard/app.py        # then open http://127.0.0.1:8050
```

<!-- DASHBOARD -->
