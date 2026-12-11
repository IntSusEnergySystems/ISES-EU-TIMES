#!/bin/bash
# The updated model (model/v5 over model/veda) for all 31 regions: assembled and rebuilt as workbooks here, read by the
# xl2times fork on nic5 (~76 GB: too much for this machine), the DD fetched back, the run folder built (the generated
# milestones in the run file) and the solve submitted on nic6 with the studio (scenarios/<case>_v5.toml).
#   datapipe/veda/slurm/v5_full.sh <case>          e.g. JRC_BAU; run it detached (systemd-run --user ...): ~1 h
# Its heavy local steps (the workbooks, the run folder) run under scripts/capped.sh (waiting for the heavy-job
# slot); the script itself only waits on nic5, so it is not run under capped.sh: the slot stays free meanwhile
# for the fast loop's checks and fetches (docs/data/phase1.md section 71).
set -euo pipefail
cd "$(dirname "$0")/../../.."
ROOT=$PWD
CASE=${1:?usage: v5_full.sh <case>}
LOW=$(echo "$CASE" | tr '[:upper:]' '[:lower:]')
OUT=$ROOT/tmp/v5/$CASE
REMOTE=/scratch/ulg/thermlab/squoilin/TIMES
H=nic5
export TMPDIR=$ROOT/tmp
PY=$ROOT/.venv/bin/python
REF=$ROOT/TIMES-OS-models/JRC-EU-TIMES/$CASE
source "$ROOT/backends/lib.sh"
require_mux "$H"             # multiplexed ssh only (docs/data/clusters.md)
heavy() {      # <name> <shell command>: under scripts/capped.sh, waiting while the slot is taken (3) or memory short (4)
    local n=$1 rc; shift
    until "$ROOT/scripts/capped.sh" --wait --mem "${HEAVY_MEM:-6G}" --hours 1 "$n" bash -c "$*"; do
        rc=$?; [ $rc -eq 3 ] || [ $rc -eq 4 ] || { echo "$CASE v5: $n failed ($rc)"; exit $rc; }; sleep 120
    done
}
mkdir -p "$OUT"
heavy "v5-books-$CASE" "$PY -c \"from pathlib import Path; from datapipe.build.vedatable import assemble; assemble(Path('$OUT/csv'))\" \
    && rm -rf '$OUT/xlsx' && $PY -m datapipe.veda.csv2xlsx '$OUT/csv' '$OUT/xlsx' > /dev/null \
    && $PY -m datapipe.veda.case_files '$(ls "$REF"/*.run | head -1)' '$OUT/xlsx' | sed 's#$OUT/xlsx#$REMOTE/v5/$CASE/xlsx#' > '$OUT/books_remote.txt'"
ssh $H "mkdir -p $REMOTE/v5/$CASE $REMOTE/tmp"
rsync -a --delete "$OUT/xlsx/" $H:$REMOTE/v5/$CASE/xlsx/
rsync -a "$OUT/books_remote.txt" $H:$REMOTE/v5/$CASE/books.txt
rsync -a --delete --exclude .git --exclude __pycache__ xl2times/ $H:$REMOTE/xl2times/
cat > "$OUT/job.sbatch" <<EOF
#!/bin/bash
#SBATCH --job-name=v5_$LOW
#SBATCH --output=$REMOTE/v5/$CASE/xl2times.log
#SBATCH --partition=batch
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=150G
#SBATCH --time=0-03:00:00
cd $REMOTE
module load releases/2023b Python/3.11.5-GCCcore-13.2.0
# the workbook cache on scratch, not in the home (its 200k-file quota filled on 11 Dec 2026: docs/data/phase1.md section 115)
export TMPDIR=$REMOTE/tmp XL2TIMES_WORKERS=8 XL2TIMES_CACHE=$REMOTE/cache/xl2times
rm -rf v5/$CASE/dd
/usr/bin/time -v xl2times-venv/bin/xl2times \$(cat v5/$CASE/books.txt) --regions AT,BE,BG,CH,CY,CZ,DE,DK,EE,EL,ES,FI,FR,HR,HU,IE,IS,IT,LT,LU,LV,MT,NL,NO,PL,PT,RO,SE,SI,SK,UK --include_dummy_imports --dd --output_dir v5/$CASE/dd
EOF
rsync -a "$OUT/job.sbatch" $H:$REMOTE/v5/$CASE/job.sbatch
JOB=$(ssh $H "sbatch --parsable $REMOTE/v5/$CASE/job.sbatch")
echo "$CASE v5: xl2times job $JOB on $H"
# the job takes 40-60 min: polled every 10 min (one multiplexed ssh each; docs/data/clusters.md)
until ! ssh -o ConnectTimeout=15 $H "squeue -h -j $JOB 2>/dev/null | grep -q ." 2>/dev/null; do sleep 600; done
ssh $H "grep -q SUCCESS $REMOTE/v5/$CASE/xl2times.log" || { echo "$CASE v5: job $JOB failed"; ssh $H "tail -5 $REMOTE/v5/$CASE/xl2times.log"; exit 1; }
mkdir -p "$OUT/dd"
rsync -a $H:$REMOTE/v5/$CASE/dd/{output.dd,ts.dd,milestonyr.dd} "$OUT/dd/"
rm -rf "$OUT/case"
# FIXBOH=<year>: the run file fixes the periods up to <year> to an earlier run's solution (NetZero on its BAU's base
# year), solved later with `studio run <case>_v5 --on <backend> --env TIMES_POINTS=<the BAU run's result folder>`;
# SKIP_SOLVE=1: the run folder only (docs/data/phase1.md section 114)
heavy "v5-case-$CASE" "$PY -m datapipe.veda.run_folder '$OUT/dd' '$REF' '$OUT/case' ${FIXBOH:+--fixboh $FIXBOH} > /dev/null"
if [ -n "${SKIP_SOLVE:-}" ]; then echo "$CASE v5: run folder ready ($OUT/case), solve skipped (SKIP_SOLVE)"; exit 0; fi
./studio.sh run ${CASE}_v5 --on ${SOLVE_ON:-nic5} 2>&1 | tail -1 | cut -c1-160
