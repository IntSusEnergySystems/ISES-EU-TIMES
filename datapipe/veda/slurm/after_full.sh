#!/bin/bash
# After a full regeneration on nic5 or nic6: fetch the DD, build the run folder, solve on nic6 (optional), compare.
#   datapipe/veda/slurm/after_full.sh <case> <job> <output folder> [solve] [host: nic5 (default) or nic6]
set -e
cd "$(dirname "$0")/../../.."
export TMPDIR=$PWD/tmp
CASE=$1 JOB=$2 OUT=$3 SOLVE=${4:-} H=${5:-nic5}
source backends/lib.sh
require_mux "$H"             # multiplexed ssh only (docs/data/clusters.md)
until ! ssh -o ConnectTimeout=15 $H "squeue -h -j $JOB 2>/dev/null | grep -q ." 2>/dev/null; do sleep 600; done          # every 10 min (docs/data/clusters.md)
STATE=$(ssh $H "sacct -j $JOB -X -n -o State" | tr -d ' ')
[ "$STATE" = COMPLETED ] && ssh $H "grep -q SUCCESS /scratch/ulg/thermlab/squoilin/TIMES/xl2times-runs/$OUT.log" || { echo "$CASE: job $JOB $STATE"; exit 1; }
D=tmp/regen/$CASE; mkdir -p $D/dd
rsync -a $H:/scratch/ulg/thermlab/squoilin/TIMES/xl2times-runs/$OUT/{output.dd,ts.dd,milestonyr.dd} $D/dd/
rm -rf $D/${CASE}_regen $D/data
.venv/bin/python -m datapipe.veda.run_folder $D/dd TIMES-OS-models/JRC-EU-TIMES/$CASE $D/${CASE}_regen > /dev/null
[ -n "$SOLVE" ] && ./studio.sh run ${CASE}_regen --on ${SOLVE_ON:-nic6} 2>&1 | tail -1 | cut -c1-120
.venv/bin/python scripts/dd2parquet.py $D/${CASE}_regen $D/data > /dev/null
.venv/bin/python -m datapipe.veda.compare data/$CASE $D/data $D/compare.csv > $D/compare.txt 2>&1
head -1 $D/compare.txt | cut -c1-200
