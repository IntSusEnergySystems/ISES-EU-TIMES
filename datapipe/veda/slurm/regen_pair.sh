#!/bin/bash
# One regeneration cycle of the v5 model (BAU and NetZero) with its two watchers, all as systemd user units (they
# survive a closed terminal or session; logs in tmp/): about 3 h (xl2times ~40 min on nic5, the fast case ~15 min on
# nic6, the BAU full solve ~65 min on nic5 after its queue, NetZero on the BAU's 2019 ~70 min).
#
#   datapipe/veda/slurm/regen_pair.sh <N> [fast scenario=JRC_BAU_v5_fast25]
#
# Before: the batch built and tested (`.venv/bin/python -m datapipe.build.all --only ...`, the pytest suite, a
# three-region check `scripts/capped.sh --mem 8G <name> datapipe/veda/build_v5.sh JRC_BAU AT,BE,NO` for new sheet
# layouts), and no earlier NetZero still waiting to be submitted (its run folder would be overwritten: wait for the
# "NetZero ... submitted" line of the previous cycle's tmp/watch_netzero_s<N-1>.log). Results: tmp/fast_debug_s<N>.log,
# tmp/JRC_BAU_v5_s<N>_{diagnose.md,gate_<year>.csv}, tmp/JRC_NetZero_v5_s<N>_*, data/JRC_BAU_v5_s<N>.
set -euo pipefail
cd "$(dirname "$0")/../../.."
N=${1:?case number}; FAST=${2:-JRC_BAU_v5_fast25}
for u in regen-v5-JRC_BAU regen-v5-JRC_NetZero; do
    if systemctl --user is-active --quiet $u; then echo "$u is running"; exit 1; fi
done
M="== s$N regeneration $(date '+%d %b %H:%M')"
echo "$M" >> tmp/v5-JRC_BAU.log; echo "$M" >> tmp/v5-JRC_NetZero.log
common=(--user --collect -p MemoryMax=1G -p MemorySwapMax=0 -p RuntimeMaxSec=14400 -p WorkingDirectory=$PWD
        -p Environment=TMPDIR=$PWD/tmp -p Environment=HEAVY_MEM=5G)
systemd-run "${common[@]}" --unit=regen-v5-JRC_BAU -p StandardOutput=append:$PWD/tmp/v5-JRC_BAU.log \
    -p StandardError=append:$PWD/tmp/v5-JRC_BAU.log -- datapipe/veda/slurm/v5_full.sh JRC_BAU
sleep 20                                   # (two ssh masters started at once race for the multiplexing socket)
systemd-run "${common[@]}" --unit=regen-v5-JRC_NetZero -p Environment=FIXBOH=2019 -p Environment=SKIP_SOLVE=1 \
    -p StandardOutput=append:$PWD/tmp/v5-JRC_NetZero.log -p StandardError=append:$PWD/tmp/v5-JRC_NetZero.log \
    -- datapipe/veda/slurm/v5_full.sh JRC_NetZero
watch=(--user --collect -p RuntimeMaxSec=43200 -p WorkingDirectory=$PWD -p Environment=TMPDIR=$PWD/tmp)
systemd-run "${watch[@]}" --unit=watch-fast-s$N -p StandardOutput=append:$PWD/tmp/watch_fast_s$N.log \
    -p StandardError=append:$PWD/tmp/watch_fast_s$N.log -- datapipe/veda/slurm/after_regen.sh $N "$M" $FAST
systemd-run "${watch[@]}" --unit=watch-netzero-s$N -p StandardOutput=append:$PWD/tmp/watch_netzero_s$N.log \
    -p StandardError=append:$PWD/tmp/watch_netzero_s$N.log -- datapipe/veda/slurm/netzero_on_bau.sh "$M" $N
echo "cycle s$N started: tmp/v5-JRC_{BAU,NetZero}.log, tmp/watch_{fast,netzero}_s$N.log"
