#!/bin/bash
# Backend "nic6": TIMES-OS + Gurobi on the CÉCI cluster nic6, through ssh and Slurm (contract: backends/TEMPLATE.sh).
# On nic6: $NIC6_ROOT/TIMES-OS (installed with setup), $NIC6_ROOT/nic6_env.sh (modules, TIMESOS, TMPDIR); the studio's
# run folders go to $NIC6_ROOT/studio/cases/<run_id>/<case>, its runs to $NIC6_ROOT/studio/runs/<run_id>/<case>.
# (A run folder's copy is the run's own: with cases/<case> the BAU and NetZero folders, both named "case", shared one
# copy, and a BAU job pending on nic5 solved the NetZero data uploaded after it; docs/data/phase1.md section 113.)
# Another Slurm cluster uses this script with its own settings in studio.toml (backends.nic5: NIC6_HOST, NIC6_ROOT,
# NIC6_ENV the environment script, NIC6_MEM_PER_CPU, NIC6_SBATCH extra options such as the partition).
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
source "$here/lib.sh"
HOST=${NIC6_HOST:-nic6}
require_mux "$HOST"
ROOT=${NIC6_ROOT:?set NIC6_ROOT in studio.toml}
W=$ROOT/studio
verb=$1; run=${2:-}
out=$W/runs/$run; r=$out/${STUDIO_CASE:-}; job=${STUDIO_JOB:-}

case $verb in
  start)
    case_dir=$3; c=$(basename "$case_dir"); cpus=${STUDIO_CPUS:-40}
    ssh "$HOST" "mkdir -p $W/cases/$run $out"
    # the links of a derived run folder point to the published DD files: they are copied as files
    rsync -a --copy-unsafe-links --delete "$case_dir/" "$HOST:$W/cases/$run/$c/"
    mapfile -t args < <(times_args "$W/cases/$run/$c" "$out" "$cpus")
    {
      echo '#!/bin/bash'
      echo 'set -eo pipefail'
      echo "source $ROOT/${NIC6_ENV:-nic6_env.sh}"
      for kv in ${STUDIO_ENV:-}; do echo "export $kv"; done
      echo 'cd $TIMESOS'
      echo 'echo "run '"$run"' on $(hostname), $SLURM_CPUS_PER_TASK cpus, start $(date)"'
      printf 'python TIMES.py'; printf ' %q' "${args[@]}"; echo
      echo 'echo "end $(date)"'
    } | ssh "$HOST" "cat > $out/job.sh"
    id=$(ssh "$HOST" "sbatch --parsable --job-name=$run --ntasks=1 --cpus-per-task=$cpus \
          --mem-per-cpu=${NIC6_MEM_PER_CPU:-1900} ${NIC6_SBATCH:-} --time=${STUDIO_TIME:-0-06:00:00} --output=$out/console.log $out/job.sh")
    echo "JOB $id" ;;
  status)
    ssh "$HOST" "bash -s" <<EOF
$(declare -f run_status)
st=\$(squeue -h -j "$job" -o %T 2>/dev/null || true)
if [ "\$st" = PENDING ] || [ "\$st" = CONFIGURING ]; then
  echo "STATE PENDING"; echo "STAGE queued (\$(squeue -h -j $job -o '%r, expected start %S'))"; exit 0
elif [ -n "\$st" ]; then echo "STATE RUNNING"
elif grep -q "^VERDICT" $r/report_*.txt 2>/dev/null; then echo "STATE DONE"
else
  a=\$(sacct -n -X -j "$job" -o State 2>/dev/null | head -1 | tr -d ' ')
  case "\$a" in CANCELLED*) echo "STATE CANCELLED";; "") echo "STATE UNKNOWN";; *) echo "STATE FAILED"; echo "STAGE slurm: \$a";; esac
fi
run_status $r $out/console.log
EOF
    ;;
  log)
    n=${3:-60}
    if [ "${4:-solver}" = console ]; then ssh "$HOST" "tail -n $n $out/console.log 2>/dev/null || true"
    else ssh "$HOST" "bash -s" <<EOF
$(declare -f solver_log)
f=\$(solver_log $r); [ -s "\$f" ] && tail -n $n "\$f" || tail -n $n $out/console.log 2>/dev/null || true
EOF
    fi ;;
  follow)
    f=$r/gamslp.log; [ "${3:-solver}" = console ] && f=$out/console.log
    exec ssh -t "$HOST" "tail -n 40 -F $f" ;;
  stop)
    if [ "${3:-}" = --hard ]; then ssh "$HOST" "scancel $job" && echo "job $job cancelled"
    elif ssh "$HOST" "srun --jobid=$job --overlap pkill -INT -f solvers/gurobilp.py" 2>/dev/null; then
      echo "Gurobi interrupted: the run writes its best point and its results"
    else
      echo "the solver is not running (yet): nothing interrupted; stop --hard cancels the job"; exit 1
    fi ;;
  fetch)
    inc=(--include='report_*' --include='*.vd' --include='*.vde' --include='*.vds' --include='*.log' --include='*.json')
    [ "${FETCH_DB3:-0}" = 1 ] && inc+=(--include='solution.db3')
    rsync -az "${inc[@]}" --exclude='*' "$HOST:$r/" "$3/"
    rsync -az "$HOST:$out/console.log" "$3/" 2>/dev/null || true ;;
  *) echo "usage: $0 start|status|log|follow|stop|fetch <run_id> ..." >&2; exit 2 ;;
esac
