#!/bin/bash
# Build the dashboard data of one case: its inputs (DD files) and, when the run is done, its results fetched from nic6.
#   scripts/prepare_case.sh JRC_BAU            inputs + results
#   scripts/prepare_case.sh JRC_BAU --inputs   inputs only
# Everything (temporary files included) stays on the large disk under this folder.
set -euo pipefail
CASE=$1
HERE=$(cd "$(dirname "$0")/.." && pwd)
PY=$HERE/.venv/bin/python
export TMPDIR=$HERE/tmp
RUNDIR=$HERE/TIMES-OS-models/JRC-EU-TIMES/$CASE
[ -d "$HERE/cases/$CASE" ] && RUNDIR=$HERE/cases/$CASE      # corrected cases (make_ucfix_case.py)
OUT=$HERE/data/$CASE
REMOTE=nic6:${REMOTE_RUNS:-/scratch/ulg/thermlab/squoilin/TIMES/runs}/$CASE      # REMOTE_RUNS: another result folder on nic6

$PY $HERE/scripts/dd2parquet.py "$RUNDIR" "$OUT"
$PY $HERE/scripts/build_names.py "$OUT"
[ "${2:-}" = "--inputs" ] && exit 0

mkdir -p "$HERE/runs/$CASE"
# the Veda result files and the run reports (not the solution database, which the dashboard does not use)
rsync -az --include='*.vd' --include='*.vde' --include='*.vds' --include='report_*' --include='*.log' \
      --include='*.json' --exclude='*' "$REMOTE/" "$HERE/runs/$CASE/"
$PY $HERE/scripts/vd2parquet.py "$HERE/runs/$CASE" "$OUT"
echo "data of $CASE ready in $OUT"
