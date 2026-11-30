#!/bin/bash
# Run a heavy local job under hard limits, so that it is killed at its limit instead of swapping the machine
# (on 28-30 Nov 2026 local jobs of 8-14 GB and a 55 GB log wedged the desktop app for hours; docs/data/progress.md).
#
#   scripts/capped.sh [--wait] [--mem 8G] [--hours 2] <name> <command...>
#
# - memory: MemoryMax (default 8G), no swap for the job (MemorySwapMax=0): over the limit it is OOM-killed;
# - output: tmp/<name>.log, at most 2 GB written per file (LimitFSIZE), runtime at most --hours (RuntimeMaxSec);
# - one heavy job at a time: refuses to start while another job-* unit runs, or when the machine has less than the
#   requested memory plus 3 GB available;
# - the job runs as a systemd user unit (job-<name>), detached from the Claude session: `systemctl --user status
#   job-<name>`, `journalctl --user -u job-<name>`; with --wait the call blocks and returns the job's result.
# Anything that needs more than ~6-8 GB belongs on the clusters (nic6, nic5), not here.
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
WAIT=() MEM=8G HOURS=2
while [ $# -gt 0 ]; do
    case $1 in
        --wait) WAIT=(--wait); shift ;;
        --mem) MEM=$2; shift 2 ;;
        --hours) HOURS=$2; shift 2 ;;
        *) break ;;
    esac
done
NAME=${1:?usage: capped.sh [--wait] [--mem 8G] [--hours 2] <name> <command...>}; shift
[ $# -gt 0 ] || { echo "capped.sh: no command" >&2; exit 2; }
running=$(systemctl --user list-units 'job-*' --state=running --no-legend --plain | awk '{print $1}')
if [ -n "$running" ]; then
    echo "capped.sh: another heavy job is running ($running); start this one when it ends" >&2
    exit 3
fi
need_gb=$(( ${MEM%G} + 3 ))
avail_gb=$(awk '/MemAvailable/ {print int($2 / 1048576)}' /proc/meminfo)
if [ "$avail_gb" -lt "$need_gb" ]; then
    echo "capped.sh: ${avail_gb} GB available, ${need_gb} GB needed (job ${MEM} + 3 GB margin)" >&2
    exit 4
fi
mkdir -p "$ROOT/tmp"
exec systemd-run --user --collect "${WAIT[@]}" --unit="job-$NAME" \
    -p MemoryMax="$MEM" -p MemorySwapMax=0 -p LimitFSIZE=2G -p RuntimeMaxSec=$(( HOURS * 3600 )) \
    -p WorkingDirectory="$ROOT" -p Environment=TMPDIR="$ROOT/tmp" \
    -p StandardOutput=append:"$ROOT/tmp/$NAME.log" -p StandardError=inherit \
    -- "$@"
