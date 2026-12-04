#!/bin/bash
# A backend: how the studio runs a scenario somewhere. Copy this file (backends/<name>.sh), fill in the verbs, and
# declare it in studio.toml:
#
#   [backends.<name>]
#   script = "backends/<name>.sh"
#   description = "..."
#   env = { MY_HOST = "...", MY_DIR = "..." }      # given to the script as environment variables
#
# The studio (./studio run <scenario> --on <name>, or the dashboard) calls the script with one verb:
#
#   start  <run_id> <case_dir>              put the run folder where TIMES-OS runs and start the run; print "JOB <id>"
#                                           (any id the other verbs can use: a Slurm job, a process id, a container)
#   status <run_id>                         print "STATE PENDING|RUNNING|DONE|FAILED|CANCELLED|UNKNOWN" and, when known,
#                                           "STAGE <text>", "PROGRESS <last line of the solver's log>",
#                                           "VERDICT <first line of report_<case>.txt>", "OBJECTIVE <number>"
#   log    <run_id> <n> [solver|console]    the last n lines of the solver's log (Gurobi's gamslp.log, or julia.log for
#                                           HiGHS) or of the run's console output
#   follow <run_id> [solver|console]        the same, live, until interrupted (tail -f)
#   stop   <run_id> --soft|--hard           --soft: interrupt the solver, which stops and keeps its best point (Gurobi:
#                                           SIGINT; the run then writes its results as for a limit); --hard: kill the run
#   fetch  <run_id> <local_dir>             copy report_*, *.vd, *.vde, *.vds, *.log, *.json (and solution.db3 when
#                                           FETCH_DB3=1) of the finished run into local_dir
#
# The environment the studio gives:
#   always    STUDIO_ROOT (this project), STUDIO_RUNS (its runs/ folder), STUDIO_CASE (the run folder's name: TIMES-OS
#             writes its results in <out>/<STUDIO_CASE>/), STUDIO_JOB (what start printed after JOB)
#   at start  STUDIO_SOLVER (gurobi, highs, mosek, cplex), STUDIO_SOLVER_OPTIONS ("Method=2 Crossover=0 ..."),
#             STUDIO_ENV ("TIMES_GRB_INF=9.99e6 TIMES_GRB_TINY=1e-12": variables to export for the run),
#             STUDIO_CPUS, STUDIO_TIME (d-hh:mm:ss, for a scheduler)
# Exit 0 when the verb did its work; anything printed besides the "KEY value" lines is shown to the user.
#
# backends/lib.sh has the TIMES-OS command line (times_args) and the reading of a run's progress (run_status).
# backends/local.sh (this machine) and backends/nic6.sh (Slurm through ssh) are complete examples; the stub below is
# the plain ssh pattern: a server without a scheduler, where TIMES-OS is installed in $HOST:$DIR/TIMES-OS.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
source "$here/lib.sh"
HOST=${MY_HOST:?set MY_HOST in studio.toml}
DIR=${MY_DIR:?set MY_DIR in studio.toml}
verb=$1; run=${2:-}
out=$DIR/runs/$run; r=$out/${STUDIO_CASE:-}

case $verb in
  start)
    case_dir=$3; c=$(basename "$case_dir")
    # the run's own copy (cases/<run>/<case>): two runs of folders with the same name must not share one
    ssh "$HOST" "mkdir -p $DIR/cases/$run"
    rsync -a --copy-unsafe-links "$case_dir/" "$HOST:$DIR/cases/$run/$c/"     # the links to published files are copied
    args=$(times_args "$DIR/cases/$run/$c" "$out" "${STUDIO_CPUS:-4}" | sed "s/'/'\\\\''/g; s/.*/'&'/" | tr '\n' ' ')
    pid=$(ssh "$HOST" "mkdir -p $out && cd $DIR/TIMES-OS && export ${STUDIO_ENV:-STUDIO=1} && \
          nohup setsid .venv/bin/python TIMES.py $args > $out/console.log 2>&1 < /dev/null & echo \$!")
    echo "JOB $pid" ;;
  status)
    ssh "$HOST" "bash -s" <<EOF
$(declare -f run_status)
if kill -0 ${STUDIO_JOB} 2>/dev/null; then echo "STATE RUNNING"
elif grep -q "^VERDICT" $r/report_*.txt 2>/dev/null; then echo "STATE DONE"
else echo "STATE FAILED"; fi
run_status $r $out/console.log
EOF
    ;;
  log)    ssh "$HOST" "bash -s" <<EOF
$(declare -f solver_log)
f=$out/console.log; [ "${4:-solver}" = console ] || f=\$(solver_log $r)
tail -n ${3:-60} "\$f" 2>/dev/null || true
EOF
          ;;
  follow) ssh -t "$HOST" "tail -F $([ "${3:-solver}" = console ] && echo $out/console.log || echo $r/gamslp.log)" ;;
  stop)   if [ "${3:-}" = --hard ]; then ssh "$HOST" "kill -TERM -- -${STUDIO_JOB}"
          else ssh "$HOST" "pkill -INT -f 'solvers/gurobilp.py' -s ${STUDIO_JOB} || kill -INT -- -${STUDIO_JOB}"; fi ;;
  fetch)  inc=(--include='report_*' --include='*.vd' --include='*.vde' --include='*.vds' --include='*.log' --include='*.json')
          [ "${FETCH_DB3:-0}" = 1 ] && inc+=(--include='solution.db3')
          rsync -az "${inc[@]}" --exclude='*' "$HOST:$r/" "$3/" ;;
  *) echo "usage: $0 start|status|log|follow|stop|fetch <run_id> ..." >&2; exit 2 ;;
esac
