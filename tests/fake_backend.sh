#!/bin/bash
# A backend for the tests (contract: backends/TEMPLATE.sh): "runs" a scenario by writing the files a finished
# TIMES-OS + Gurobi run leaves (a report, a barrier log), so that lib.sh's reading of a run is tested too.
set -euo pipefail
source "$(dirname "$0")/../backends/lib.sh"
d=$STUDIO_RUNS/$2; r=$d/out/${STUDIO_CASE:-}
case $1 in
  start)
    c=$(basename "$3"); mkdir -p "$d/out/$c"
    printf '%s\n' "solver=$STUDIO_SOLVER" "options=$STUDIO_SOLVER_OPTIONS" "env=$STUDIO_ENV" "cpus=$STUDIO_CPUS" "fake=$FAKE" > "$d/args"
    printf '%s\n' "Iter       Primal          Dual         Primal    Dual     Compl     Time" \
      "  10   3.00000000e+07  2.00000000e+07  1.00e+02 1.00e-01  1.00e+01     5s" \
      "  20   2.52718094e+07  2.52718094e+07  1.00e-06 1.00e-07  1.00e-08     9s" > "$d/out/$c/gamslp.log"
    printf '%s\n' "VERDICT  SOLVED: objective 25271809.428088; not compared with GAMS" \
      "  Julia   GUROBI 13.0.1 through Python (options: Method 2); OPTIMAL; objective 25271809.42808876; rows 10" > "$d/out/$c/report_$c.txt"
    echo "console of $2" > "$d/console.log"
    echo "JOB 4242" ;;
  status)
    if [ -e "$d/stopped" ]; then echo "STATE CANCELLED"; else echo "STATE DONE"; fi
    run_status "$r" "$d/console.log" ;;
  log)    if [ "${4:-solver}" = console ]; then tail -n "$3" "$d/console.log"; else tail -n "$3" "$r/gamslp.log"; fi ;;
  follow) cat "$r/gamslp.log" ;;
  stop)   touch "$d/stopped"; echo "stopped ($3)" ;;
  fetch)  cp "$r"/* "$3/" ;;
  *) exit 2 ;;
esac
