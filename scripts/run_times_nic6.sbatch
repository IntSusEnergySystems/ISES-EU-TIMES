#!/bin/bash
# Run one JRC-EU-TIMES case with TIMES-OS + Gurobi on nic6.
#   sbatch --job-name=JRC_BAU run_times_nic6.sbatch JRC_BAU
#   sbatch --job-name=JRC_NetZero run_times_nic6.sbatch JRC_NetZero
# 64 cores x 1.9 GB = ~120 GB: the reference run peaked at 34 GB (preprocessor + Julia) plus the solver's copy.
#SBATCH --output=/scratch/ulg/thermlab/squoilin/TIMES/logs/%x_%j.out
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=64
#SBATCH --mem-per-cpu=1900
#SBATCH --time=0-06:00:00

set -euo pipefail
CASE=${1:-JRC_BAU}
source $GLOBALSCRATCH/TIMES/nic6_env.sh
cd $TIMESOS
echo "case $CASE on $(hostname), $SLURM_CPUS_PER_TASK cpus, start $(date)"

# Barrier without crossover, as the case's cplex.opt does with CPLEX (lpmethod 4, barcrossalg -1).
python TIMES.py run $MODELS/JRC-EU-TIMES/$CASE \
    --gurobi --threads $SLURM_CPUS_PER_TASK \
    --solver-option Method=2 --solver-option Crossover=0 --solver-option Threads=$SLURM_CPUS_PER_TASK \
    --out $TIMES_ROOT/runs

echo "end $(date)"
head -40 $TIMES_ROOT/runs/$CASE/report_$CASE.txt
