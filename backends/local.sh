#!/bin/bash
# Backend "local": TIMES-OS on this machine (contract: backends/TEMPLATE.sh). The run goes on in the background,
# detached from the studio (setsid): its output is in runs/<run_id>/console.log, its results in runs/<run_id>/out/.
# TIMES_OS: the TIMES-OS folder (installed with `python TIMES.py setup`). JRC-EU-TIMES needs ~40 GB of memory and a
# commercial solver; this machine is for small models (models/DemoS_012) and for testing the studio.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
source "$here/lib.sh"
TOS=${TIMES_OS:-$STUDIO_ROOT/TIMES-OS}
[[ "$TOS" = /* ]] || TOS=$STUDIO_ROOT/$TOS
verb=$1; run=${2:-}
d=$STUDIO_RUNS/$run; out=$d/out; r=$out/${STUDIO_CASE:-}; pid=${STUDIO_JOB:-}

case $verb in
  start)
    case_dir=$3
    mkdir -p "$out"
    mapfile -t args < <(times_args "$case_dir" "$out" "${STUDIO_CPUS:-4}")
    (
      cd "$TOS"
      export TMPDIR=${TMPDIR_LOCAL:-$STUDIO_ROOT/tmp}
      for kv in ${STUDIO_ENV:-}; do export "$kv"; done
      setsid nohup .venv/bin/python TIMES.py "${args[@]}" > "$d/console.log" 2>&1 < /dev/null &
      echo "JOB $!"
    ) ;;
  status)
    if [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null; then echo "STATE RUNNING"
    elif grep -q "^VERDICT" "$r"/report_*.txt 2>/dev/null; then echo "STATE DONE"
    elif [ -e "$d/cancelled" ]; then echo "STATE CANCELLED"
    else echo "STATE FAILED"; fi
    run_status "$r" "$d/console.log" ;;
  log)
    f=$d/console.log; [ "${4:-solver}" = console ] || { s=$(solver_log "$r"); [ -s "$s" ] && f=$s; }
    tail -n "${3:-60}" "$f" 2>/dev/null || true ;;
  follow)
    f=$d/console.log; [ "${3:-solver}" = console ] || { s=$(solver_log "$r"); [ -s "$s" ] && f=$s; }
    exec tail -n 40 -F "$f" ;;
  stop)
    if [ "${3:-}" = --hard ]; then touch "$d/cancelled"; kill -TERM -- "-$pid" && echo "run $run killed"
    elif pkill -INT -s "$pid" -f solvers/gurobilp.py; then echo "Gurobi interrupted: the run writes its best point and its results"
    else kill -INT -- "-$pid" && echo "run $run interrupted"; fi ;;
  fetch)
    mkdir -p "$3"
    for f in "$r"/report_* "$r"/*.vd "$r"/*.vde "$r"/*.vds "$r"/*.log "$r"/*.json; do [ -e "$f" ] && cp -p "$f" "$3/"; done
    [ "${FETCH_DB3:-0}" = 1 ] && [ -e "$r/solution.db3" ] && cp -p "$r/solution.db3" "$3/"
    cp -p "$d/console.log" "$3/" 2>/dev/null || true ;;
  *) echo "usage: $0 start|status|log|follow|stop|fetch <run_id> ..." >&2; exit 2 ;;
esac
