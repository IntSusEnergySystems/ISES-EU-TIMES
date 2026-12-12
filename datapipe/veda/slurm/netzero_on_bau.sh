#!/bin/bash
# A BAU and NetZero pair (docs/data/phase1.md section 114): wait for both regenerations (local units), poll the BAU
# full solve (every 600 s), fetch and read it (diagnose, the gate's 2019/2023/2025 tables), keep a copy of its results
# (data/JRC_BAU_v5_s<N>), then solve NetZero on the BAU's base year (FIXBOH 2019 in its run file; TIMES_POINTS = the BAU
# run's result folder on nic5), freeze NetZero's case (case_s<N>) and read it.
# (The fetches run at 4 GB: a fetch needs less, and with a desktop session open only ~7 GB are free, so 6 GB + the
# 3 GB margin of scripts/capped.sh waited forever on 12 Dec 2026.)
#
#   datapipe/veda/slurm/netzero_on_bau.sh "<marker line in tmp/v5-JRC_BAU.log>" <N>
set -u
cd "$(dirname "$0")/../../.."
MARK=${1:?BAU log marker}; N=${2:?case number}; ROOT=/scratch/ulg/thermlab/squoilin/TIMES
while systemctl --user is-active --quiet regen-v5-JRC_BAU || systemctl --user is-active --quiet regen-v5-JRC_NetZero; do sleep 120; done
grep -q "solve skipped (SKIP_SOLVE)" <(tail -n 3 tmp/v5-JRC_NetZero.log) || { echo "$(date +%H:%M) NetZero regeneration failed"; tail -n 5 tmp/v5-JRC_NetZero.log; exit 1; }
L=$(grep -n "$MARK" tmp/v5-JRC_BAU.log | tail -1 | cut -d: -f1)
R=$(tail -n +$L tmp/v5-JRC_BAU.log | grep -o 'JRC_BAU_v5-[0-9-]* started on nic5' | tail -1 | awk '{print $1}')
[ -n "$R" ] || { echo "$(date +%H:%M) no BAU full solve"; tail -n 5 tmp/v5-JRC_BAU.log; exit 1; }
echo "$(date +%H:%M) regenerations done; BAU full solve $R"
st() { ./studio.sh status $1 2>/dev/null | awk '/^state/{print $2}'; }
while :; do s=$(st $R); case $s in PENDING|RUNNING|"") sleep 600 ;; *) break ;; esac; done
echo "$(date +%H:%M) $R $s"; ./studio.sh status $R | grep -i verdict
[ "$s" = DONE ] || exit 1
until scripts/capped.sh --wait --mem 4G --hours 1 fetch-s$N ./studio.sh fetch $R; do rc=$?; [ $rc -eq 3 ] || [ $rc -eq 4 ] || break; sleep 300; done
timeout 900 .venv/bin/python -m datapipe.diagnose JRC_BAU_v5 --md tmp/JRC_BAU_v5_s${N}_diagnose.md 2>&1 | sed -n 3p
for Y in 2019 2023 2025; do echo "gate $Y: $(timeout 900 .venv/bin/python -m datapipe.validate JRC_BAU_v5 --carriers --year $Y --out tmp/JRC_BAU_v5_s${N}_gate_$Y.csv 2>/dev/null | tail -1)"; done
rm -rf data/JRC_BAU_v5_s$N && cp -a data/JRC_BAU_v5 data/JRC_BAU_v5_s$N
grep -q "FIXBOH 2019" tmp/v5/JRC_NetZero/case/case.run || { echo "NetZero's run file has no FIXBOH"; exit 1; }
Z=$(./studio.sh run JRC_NetZero_v5 --on nic5 --env TIMES_POINTS=$ROOT/studio/runs/$R/case 2>&1 | awk '/ started on /{print $1; exit}')
[ -n "$Z" ] || { echo "$(date +%H:%M) NetZero not submitted"; exit 1; }
echo "$(date +%H:%M) NetZero $Z submitted on the BAU's base year"
rm -rf tmp/v5/JRC_NetZero/case_s$N && cp -a tmp/v5/JRC_NetZero/case tmp/v5/JRC_NetZero/case_s$N
python3 - runs/registry/$Z.json $N <<'PY'
import json, sys
p = sys.argv[1]; r = json.load(open(p))
r["case_dir"] = r["case_dir"].rstrip("/").rsplit("/", 1)[0] + "/case_s" + sys.argv[2]; json.dump(r, open(p, "w"), indent=1)
PY
while :; do s=$(st $Z); case $s in PENDING|RUNNING|"") sleep 600 ;; *) break ;; esac; done
echo "$(date +%H:%M) $Z $s"; ./studio.sh status $Z | grep -i verdict
[ "$s" = DONE ] || exit 1
until scripts/capped.sh --wait --mem 4G --hours 1 fetch-nz$N ./studio.sh fetch $Z; do rc=$?; [ $rc -eq 3 ] || [ $rc -eq 4 ] || break; sleep 300; done
timeout 900 .venv/bin/python -m datapipe.diagnose JRC_NetZero_v5 --md tmp/JRC_NetZero_v5_s${N}_diagnose.md 2>&1 | sed -n 3p
for Y in 2019 2023 2025; do echo "gate $Y: $(timeout 900 .venv/bin/python -m datapipe.validate JRC_NetZero_v5 --carriers --year $Y --out tmp/JRC_NetZero_v5_s${N}_gate_$Y.csv 2>/dev/null | tail -1)"; done
