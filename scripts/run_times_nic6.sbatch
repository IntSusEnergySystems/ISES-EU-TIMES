#!/bin/bash
# Run one JRC-EU-TIMES case with TIMES-OS + Gurobi on nic6.
#   sbatch --job-name=JRC_BAU run_times_nic6.sbatch JRC_BAU
#   sbatch --job-name=JRC_NetZero run_times_nic6.sbatch JRC_NetZero
#   sbatch --job-name=JRC_BAU_ucfix run_times_nic6.sbatch JRC_BAU_ucfix      (after make_ucfix_case.py)
# 64 cores x 1.9 GB = ~120 GB: the reference run peaked at 34 GB (preprocessor + Julia) plus the solver's copy.
#SBATCH --output=/scratch/ulg/thermlab/squoilin/TIMES/logs/%x_%j.out
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=64
#SBATCH --mem-per-cpu=1900
#SBATCH --time=0-06:00:00

set -euo pipefail
CASE=${1:-JRC_BAU}
source $GLOBALSCRATCH/TIMES/nic6_env.sh
# bounds and right-hand sides below 1e-12 (floating-point leftovers of the data, e.g. PRC_RESID = 1e-20) are set to 0
# before Gurobi sees them (patch 0002): without it the barrier stalls at a 0.2 % gap on JRC_NetZero_ucfix
export TIMES_GRB_TINY=${TIMES_GRB_TINY:-1e-12}
# bounds at or beyond -/+9,999,999 are the data's stand-ins for infinity (COM_BNDNET LO -9999999 of the CO2
# commodities) and are made infinite (patch 0003): it is what let JRC_NetZero_v2 get past a 0.01 % gap. Keep it
# above every real bound (the largest in JRC-EU-TIMES: the EU CO2 cap, 3.8 million kt); 0 turns it off
export TIMES_GRB_INF=${TIMES_GRB_INF:-9.99e6}
cd $TIMESOS
echo "case $CASE on $(hostname), $SLURM_CPUS_PER_TASK cpus, start $(date)"

# Barrier without crossover, as the case's cplex.opt does with CPLEX (lpmethod 4, barcrossalg -1).
# GRB_EXTRA adds solver options, e.g. for NetZero, whose default barrier stops with numerical trouble:
#   GRB_EXTRA="--solver-option BarHomogeneous=1 --solver-option NumericFocus=1" sbatch ... JRC_NetZero
# the published cases are in the models repository, the corrected ones (make_ucfix_case.py) in cases/
RUNDIR=$MODELS/JRC-EU-TIMES/$CASE
[ -d ${CASES_DIR:-$TIMES_ROOT/cases}/$CASE ] && RUNDIR=${CASES_DIR:-$TIMES_ROOT/cases}/$CASE      # CASES_DIR: variants of the cases
python TIMES.py run $RUNDIR \
    --gurobi --threads $SLURM_CPUS_PER_TASK \
    --solver-option Method=2 --solver-option Crossover=0 --solver-option Threads=$SLURM_CPUS_PER_TASK \
    ${GRB_EXTRA:-} --out ${OUTDIR:-$TIMES_ROOT/runs}

echo "end $(date)"
head -40 ${OUTDIR:-$TIMES_ROOT/runs}/$CASE/report_$CASE.txt
