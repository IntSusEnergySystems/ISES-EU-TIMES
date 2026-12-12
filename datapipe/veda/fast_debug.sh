#!/bin/bash
# The base-year debugging loop (docs/data/phase1.md section 71) in one command: check, solve, fetch and read a fast
# case (JRC_BAU_v5_fast: the v5 case cut to 2019 and 2023; JRC_BAU_v5_fast25 to 2019, 2023 and 2025), or a scenario
# derived from one with overrides (a fix tried without regenerating). Long (the queue): run it in the background.
#
#   datapipe/veda/fast_debug.sh [scenario=JRC_BAU_v5_fast] [backend=nic6]
#
# 1. `studio check` C02, C03 (seconds, under scripts/capped.sh): demands nothing produces, base-year stocks short of their demand;
# 2. `studio run` on the backend (the case is rebuilt first when the v5 case or the overrides are newer), waited for;
# 3. `studio fetch` under scripts/capped.sh (both wait for the heavy-job slot: a regeneration holds it), then datapipe.diagnose (tmp/<scenario>_diagnose.md) and the gate's
#    tables of the calibration years the case has (tmp/<scenario>_gate_<year>.csv: 2019, 2023, 2025 against 2024; D12).
set -euo pipefail
cd "$(dirname "$0")/../.."
S=${1:-JRC_BAU_v5_fast}
ON=${2:-nic6}
capped() {      # scripts/capped.sh --wait, waiting while another heavy job holds the slot (3) or memory is short (4)
    local rc
    while :; do
        scripts/capped.sh --wait --mem "${HEAVY_MEM:-5G}" --hours 1 "$@" && return 0 || rc=$?
        [ "$rc" -eq 3 ] || [ "$rc" -eq 4 ] || return "$rc"
        sleep 120
    done
}
capped "check-$S" ./studio.sh check "$S" --only C02,C03 || true
tail -n 30 "tmp/check-$S.log" || true
R=$(./studio.sh run "$S" --on "$ON" | awk '/ started on /{print $1; exit}')
[ -n "$R" ] || { echo "$(date +%H:%M) $S was not submitted"; exit 1; }
echo "$(date +%H:%M) run $R submitted"
while :; do
    st=$(./studio.sh status "$R" 2>/dev/null | awk '/^state/{print $2}')
    # every 5 min: each status is an ssh to the cluster (multiplexed; docs/data/clusters.md)
    case $st in PENDING|RUNNING|"") sleep 300 ;; *) break ;; esac
done
./studio.sh status "$R"
[ "$st" = DONE ] || { echo "$(date +%H:%M) run $R ended $st"; exit 1; }
capped "fetch-$S" ./studio.sh fetch "$R"
.venv/bin/python -m datapipe.diagnose "$S" --md "tmp/${S}_diagnose.md"
for Y in 2019 2023 2025; do
    echo "== $Y"
    .venv/bin/python -m datapipe.validate "$S" --carriers --year $Y --out "tmp/${S}_gate_$Y.csv" 2>/dev/null | tail -1
done
echo "$(date +%H:%M) $R read: tmp/${S}_diagnose.md, tmp/${S}_gate_<year>.csv"
