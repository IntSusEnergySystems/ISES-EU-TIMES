#!/bin/bash
# The updated model's base-year workbooks only (SysSettings, BY_Trans, VT_*, Sets, trade links) through the xl2times
# fork, all regions: the 2019 base-year data (e.g. COM_PROJ for datapipe/build/demand.py). ~1-2 min, ~3 GB.
#   datapipe/veda/base_v5.sh [out]      (default tmp/v5/base_all; run it through scripts/capped.sh)
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/../.." && pwd)
OUT=${1:-$ROOT/tmp/v5/base_all}
PY=$ROOT/.venv/bin/python
export TMPDIR=$ROOT/tmp XL2TIMES_WORKERS=${XL2TIMES_WORKERS:-2}
mkdir -p "$OUT"
cd "$ROOT"
$PY -c "from pathlib import Path; from datapipe.build.vedatable import assemble; assemble(Path('$OUT/csv'))"
rm -rf "$OUT/xlsx" "$OUT/dd"
$PY -m datapipe.veda.csv2xlsx "$OUT/csv" "$OUT/xlsx" > /dev/null
X=$OUT/xlsx
$ROOT/.venv/bin/xl2times $X/SysSettings.xlsx $X/BY_Trans.xlsx $X/VT_*.xls* $X/Sets_*.xlsx $X/SuppXLS/Trades/ScenTrade__Trade_Links.xls* \
    --regions AT,BE,BG,CH,CY,CZ,DE,DK,EE,EL,ES,FI,FR,HR,HU,IE,IS,IT,LT,LU,LV,MT,NL,NO,PL,PT,RO,SE,SI,SK,UK \
    --dd --output_dir "$OUT/dd" > "$OUT/xl2times.log" 2>&1 || { grep -A5 Traceback "$OUT/xl2times.log" | tail -8; exit 1; }
echo "-> $OUT/dd"
