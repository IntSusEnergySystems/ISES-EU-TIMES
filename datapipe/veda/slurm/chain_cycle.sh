#!/bin/bash
# Start the next regeneration cycle once the running one has submitted its NetZero (its run folder must not be
# overwritten before): waits for the "submitted on the BAU's base year" line of cycle <N-1>'s watcher, then runs
# regen_pair.sh <N>. Run detached (systemd-run --user): the BAU full solve may take 3 h.
#
#   systemd-run --user --collect --unit=chain-s<N> -p RuntimeMaxSec=43200 -p WorkingDirectory=$PWD \
#       -p StandardOutput=append:$PWD/tmp/chain_s<N>.log -- datapipe/veda/slurm/chain_cycle.sh <N>
set -u
cd "$(dirname "$0")/../../.."
N=${1:?cycle number}
P=$((N - 1))
LOG=tmp/watch_netzero_s$P.log
until grep -q "submitted on the BAU's base year" "$LOG" 2>/dev/null; do sleep 120; done
echo "$(date +%H:%M) cycle s$P's NetZero submitted: starting cycle s$N"
datapipe/veda/slurm/regen_pair.sh $N
