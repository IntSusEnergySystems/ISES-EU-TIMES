#!/bin/bash
#SBATCH --job-name=diag_fast
#SBATCH --output=/scratch/ulg/thermlab/squoilin/TIMES/diag/diag_fast.log
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=40
#SBATCH --mem-per-cpu=1900M
#SBATCH --time=0-06:00:00
# Why is a fast case (JRC_BAU_v5_fast25: 2019, 2023, 2025) infeasible? Its matrix with TIMES's names, then Gurobi's
# feasibility relaxation (scripts/feasrelax.py, uploaded as diag/feasrelax_<date>.py). The case is the one the studio put
# there for a run: studio/cases/<run id>/<case>. Override with: sbatch --export=ALL,RUN=<run id>,OUT=<name> ...
set -eo pipefail
source /scratch/ulg/thermlab/squoilin/TIMES/nic6_env.sh
ROOT=/scratch/ulg/thermlab/squoilin/TIMES
RUN=${RUN:?the run id of the fast case}
NAME=${OUT:-out_fast}
OUT=$ROOT/diag/$NAME
mkdir -p $ROOT/diag
cd $TIMESOS
rm -rf $OUT
python TIMES.py run $ROOT/studio/cases/$RUN/${RUN%%-20*} --no-solve --jacobian --out $OUT > $ROOT/diag/jacobian_$NAME.log 2>&1 || true      # (--no-solve ends with "NOT SOLVED": not an error here)
M=$(find $OUT -name "*.gdx" | head -1)
echo "matrix: $M"
$TIMESOS/.venv/bin/python $ROOT/diag/feasrelax_19dec.py "$M" $ROOT/diag/$NAME.csv --threads 40
