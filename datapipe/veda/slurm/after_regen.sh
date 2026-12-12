#!/bin/bash
# After a BAU regeneration (datapipe/veda/slurm/v5_full.sh JRC_BAU, which submits the BAU full solve itself): freeze
# the case of that full solve (tmp/v5/JRC_BAU/case -> case_s<N>, the run's registry repointed, so that a later
# regeneration does not overwrite what its fetch reads), then run the fast case (datapipe/veda/fast_debug.sh: solve on
# nic6, polled every 300 s, fetch, diagnose, the gate's tables of 2019, 2023, 2025). Local waits only until then.
#
#   datapipe/veda/slurm/after_regen.sh <N> "<marker line in tmp/v5-JRC_BAU.log>" [fast scenario=JRC_BAU_v5_fast25]
set -u
cd "$(dirname "$0")/../../.."
N=${1:?case number}; MARK=${2:?marker line in the regeneration log}; FAST=${3:-JRC_BAU_v5_fast25}
while systemctl --user is-active --quiet regen-v5-JRC_BAU; do sleep 120; done
R=$(grep -o 'JRC_BAU_v5-[0-9-]* started on [a-z0-9]*' tmp/v5-JRC_BAU.log | tail -1 | awk '{print $1}')
L=$(grep -n "$MARK" tmp/v5-JRC_BAU.log | tail -1 | cut -d: -f1)
LN=$(grep -n "$R started on" tmp/v5-JRC_BAU.log | tail -1 | cut -d: -f1)
if [ -z "$R" ] || [ -z "$LN" ] || [ "$LN" -lt "$L" ]; then echo "$(date +%H:%M) regeneration ended without a new full solve"; tail -n 5 tmp/v5-JRC_BAU.log; exit 1; fi
echo "$(date +%H:%M) regeneration done; full solve $R"
rm -rf tmp/v5/JRC_BAU/case_s$N && cp -a tmp/v5/JRC_BAU/case tmp/v5/JRC_BAU/case_s$N
python3 - runs/registry/$R.json $N <<'PY'
import json, sys
p = sys.argv[1]; r = json.load(open(p))
r["case_dir"] = r["case_dir"].rstrip("/").rsplit("/", 1)[0] + "/case_s" + sys.argv[2]; json.dump(r, open(p, "w"), indent=1); print(p, r["case_dir"])
PY
datapipe/veda/fast_debug.sh $FAST nic6 > tmp/fast_debug_s$N.log 2>&1
echo "$(date +%H:%M) fast case done"; tail -n 8 tmp/fast_debug_s$N.log
