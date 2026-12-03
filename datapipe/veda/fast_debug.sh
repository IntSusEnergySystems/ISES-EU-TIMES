#!/bin/bash
# The base-year debugging loop (docs/data/phase1.md section 71) in one command: check, solve, fetch and read a fast
# case (JRC_BAU_v5_fast: the v5 case cut to 2019-2020), or a scenario derived from it with overrides (a fix tried
# without regenerating). Long (the queue): run it in the background.
#
#   datapipe/veda/fast_debug.sh [scenario=JRC_BAU_v5_fast] [backend=nic6]
#
# 1. `studio check` C02, C03 (seconds, under scripts/capped.sh): demands nothing produces, base-year stocks short of their demand;
# 2. `studio run` on the backend (the case is rebuilt first when the v5 case or the overrides are newer), waited for;
# 3. `studio fetch` under scripts/capped.sh, then datapipe.diagnose (tmp/<scenario>_diagnose.md) and the gate's
#    2019 table (tmp/<scenario>_gate_2019.csv).
set -euo pipefail
cd "$(dirname "$0")/../.."
S=${1:-JRC_BAU_v5_fast}
ON=${2:-nic6}
scripts/capped.sh --wait --mem 6G --hours 1 "check-$S" ./studio.sh check "$S" --only C02,C03 || true
tail -n 30 "tmp/check-$S.log" || true
R=$(./studio.sh run "$S" --on "$ON" | awk '/ started on /{print $1; exit}')
[ -n "$R" ] || { echo "$(date +%H:%M) $S was not submitted"; exit 1; }
echo "$(date +%H:%M) run $R submitted"
while :; do
    st=$(./studio.sh status "$R" 2>/dev/null | awk '/^state/{print $2}')
    case $st in PENDING|RUNNING|"") sleep 60 ;; *) break ;; esac
done
./studio.sh status "$R"
[ "$st" = DONE ] || { echo "$(date +%H:%M) run $R ended $st"; exit 1; }
scripts/capped.sh --wait --mem 6G --hours 1 "fetch-$S" ./studio.sh fetch "$R"
.venv/bin/python -m datapipe.diagnose "$S" --md "tmp/${S}_diagnose.md"
.venv/bin/python -m datapipe.validate "$S" --carriers --year 2019 --out "tmp/${S}_gate_2019.csv" | tail -25
echo "$(date +%H:%M) $R read: tmp/${S}_diagnose.md, tmp/${S}_gate_2019.csv"
