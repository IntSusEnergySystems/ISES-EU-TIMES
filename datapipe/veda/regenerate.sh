#!/bin/bash
# Regenerate a published JRC-EU-TIMES case from the Veda workbooks with the patched xl2times (scripts/patches/xl2times)
# and compare its inputs with the published DD files: phase 0 of docs/data/plan.md (docs/data/phase0.md).
#
#   datapipe/veda/regenerate.sh <case> [regions] [out]
#     case     a folder of TIMES-OS-models/JRC-EU-TIMES (JRC_BAU, JRC_NetZero)
#     regions  AT,BE (a quick check, ~2 min and 3 GB here) or "all" (the 31 model regions: ~30 GB of memory, run it
#              on nic5's hmem partition, see docs/data/phase0.md); default AT,BE
#     out      default tmp/regen/<case>[_<regions>]
#
# Writes <out>/dd (xl2times), <out>/case (the run folder: the published run file with the new DD files),
# <out>/data (parquet tables, as data/<scenario>) and <out>/compare_{params,sets}.csv.
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/../.." && pwd)
CASE=${1:?usage: regenerate.sh <case> [regions] [out]}
REGIONS=${2:-AT,BE}
REF=$ROOT/TIMES-OS-models/JRC-EU-TIMES/$CASE
RUN=$(ls "$REF"/*.run | head -1)
if [ "$REGIONS" = all ]; then
    REGIONS=AT,BE,BG,CH,CY,CZ,DE,DK,EE,EL,ES,FI,FR,HR,HU,IE,IS,IT,LT,LU,LV,MT,NL,NO,PL,PT,RO,SE,SI,SK,UK
    OUT=${3:-$ROOT/tmp/regen/$CASE}
    FILTER=()
else
    OUT=${3:-$ROOT/tmp/regen/${CASE}_${REGIONS//,/_}}
    FILTER=(--regions "$REGIONS")
fi
PY=$ROOT/.venv/bin/python
export TMPDIR=$ROOT/tmp
mkdir -p "$OUT"
cd "$ROOT"

# the workbooks of the case: those of its DD files, and the ones every case reads
$PY -m datapipe.veda.case_files "$RUN" veda-model > "$OUT/books.txt"
echo "$(wc -l < "$OUT/books.txt") workbooks"

rm -rf "$OUT/dd"
$ROOT/.venv/bin/xl2times $(cat "$OUT/books.txt") --regions "$REGIONS" --include_dummy_imports --dd \
    --output_dir "$OUT/dd" > "$OUT/xl2times.log" 2>&1 || { grep -A5 Traceback "$OUT/xl2times.log" | tail -8; exit 1; }
grep -c WARNING "$OUT/xl2times.log" | xargs echo "xl2times warnings:"

rm -rf "$OUT/case" "$OUT/data"
$PY -m datapipe.veda.run_folder "$OUT/dd" "$REF" "$OUT/case" > /dev/null
$PY scripts/dd2parquet.py "$OUT/case" "$OUT/data" > /dev/null
$PY -m datapipe.veda.compare "data/$CASE" "$OUT/data" "$OUT/compare.csv" "${FILTER[@]}"
