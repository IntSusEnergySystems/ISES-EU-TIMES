#!/bin/bash
#SBATCH --job-name=diag_v5
#SBATCH --output=/scratch/ulg/thermlab/squoilin/TIMES/diag/diag_v5.log
#SBATCH --partition=batch
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=32
#SBATCH --mem=150G
#SBATCH --time=0-06:00:00
# Why is the first full v5 model (base year 2019) infeasible? Its matrix with TIMES's names, then Gurobi's feasibility relaxation.
set -eo pipefail
source /scratch/ulg/thermlab/squoilin/TIMES/nic5_env.sh
cd $TIMESOS
rm -rf /scratch/ulg/thermlab/squoilin/TIMES/diag/out_v5
.venv/bin/python TIMES.py run /scratch/ulg/thermlab/squoilin/TIMES/studio/cases/case --no-solve --jacobian --out /scratch/ulg/thermlab/squoilin/TIMES/diag/out_v5 || true
M=$(find /scratch/ulg/thermlab/squoilin/TIMES/diag/out_v5 -name "*.gdx" | head -1)
echo "matrix: $M"
.venv/bin/python /scratch/ulg/thermlab/squoilin/TIMES/diag/feasrelax.py $M /scratch/ulg/thermlab/squoilin/TIMES/diag/v5_feasrelax.csv --threads 32
