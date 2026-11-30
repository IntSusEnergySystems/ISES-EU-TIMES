#!/bin/bash
# The updated model (model/v5 over model/veda, docs/data/phase1.md) through xl2times into a TIMES run folder: the
# overlay assembled into a full CSV tree, rebuilt as workbooks, the case's workbooks (its run file's DD files) read
# by the xl2times fork, and the run folder built with the published run file.
#
#   datapipe/veda/build_v5.sh <case> [regions] [out]
#     case     a folder of TIMES-OS-models/JRC-EU-TIMES (JRC_BAU, JRC_NetZero): its run file and scenario list
#     regions  e.g. AT,BE,NO (a local check; run it through scripts/capped.sh) or "all" (on a cluster)
#     out      default tmp/v5/<case>[_<regions>]
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/../.." && pwd)
CASE=${1:?usage: build_v5.sh <case> [regions] [out]}
REGIONS=${2:-AT,BE,NO}
REF=$ROOT/TIMES-OS-models/JRC-EU-TIMES/$CASE
RUN=$(ls "$REF"/*.run | head -1)
if [ "$REGIONS" = all ]; then
    REGIONS=AT,BE,BG,CH,CY,CZ,DE,DK,EE,EL,ES,FI,FR,HR,HU,IE,IS,IT,LT,LU,LV,MT,NL,NO,PL,PT,RO,SE,SI,SK,UK
    OUT=${3:-$ROOT/tmp/v5/$CASE}
else
    OUT=${3:-$ROOT/tmp/v5/${CASE}_${REGIONS//,/_}}
fi
PY=$ROOT/.venv/bin/python
export TMPDIR=$ROOT/tmp XL2TIMES_WORKERS=${XL2TIMES_WORKERS:-2}
mkdir -p "$OUT"
cd "$ROOT"
$PY -c "from pathlib import Path; from datapipe.build.vedatable import assemble; assemble(Path('$OUT/csv'))"
rm -rf "$OUT/xlsx"
$PY -m datapipe.veda.csv2xlsx "$OUT/csv" "$OUT/xlsx" > /dev/null
$PY -m datapipe.veda.case_files "$RUN" "$OUT/xlsx" > "$OUT/books.txt"
echo "$(wc -l < "$OUT/books.txt") workbooks"
rm -rf "$OUT/dd"
$ROOT/.venv/bin/xl2times $(cat "$OUT/books.txt") --regions "$REGIONS" --include_dummy_imports --dd \
    --output_dir "$OUT/dd" > "$OUT/xl2times.log" 2>&1 || { grep -A5 Traceback "$OUT/xl2times.log" | tail -8; exit 1; }
grep -c WARNING "$OUT/xl2times.log" | xargs echo "xl2times warnings:"
cat "$OUT/dd/milestonyr.dd"
rm -rf "$OUT/case"
$PY -m datapipe.veda.run_folder "$OUT/dd" "$REF" "$OUT/case" > /dev/null
echo "run folder: $OUT/case"
