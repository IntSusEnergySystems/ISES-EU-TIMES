#!/bin/bash
#SBATCH --job-name=diag_bau
#SBATCH --output=/scratch/ulg/thermlab/squoilin/TIMES/diag/diag_bau.log
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=26
#SBATCH --mem-per-cpu=1900M
#SBATCH --time=0-06:00:00
# Why is the regenerated JRC_BAU infeasible? Its matrix with TIMES's names, then Gurobi's feasibility relaxation.
set -eo pipefail
source /scratch/ulg/thermlab/squoilin/TIMES/nic6_env.sh
cd $TIMESOS
python TIMES.py run /scratch/ulg/thermlab/squoilin/TIMES/diag/JRC_BAU_regen --no-solve --jacobian --out /scratch/ulg/thermlab/squoilin/TIMES/diag/out_bau || true
M=$(find /scratch/ulg/thermlab/squoilin/TIMES/diag/out_bau -type d -name matrix_here | head -1)
echo "matrix: $M"
python /scratch/ulg/thermlab/squoilin/TIMES/diag/feasrelax.py $M /scratch/ulg/thermlab/squoilin/TIMES/diag/bau_feasrelax.csv --threads 26
