# Shared by the backend scripts (sourced): the TIMES-OS command line of a run, and how to read its progress.
# Written for bash on the machine that runs TIMES-OS as well as here: the functions use only coreutils, grep, sed.

# times_args <case_dir> <out_dir> <cpus>: the arguments of `python TIMES.py run` from the studio's settings
times_args() {
  local case_dir=$1 out=$2 cpus=$3 a=() o
  a+=(run "$case_dir" --solve --out "$out")
  case "${STUDIO_SOLVER:-highs}" in
    gurobi) a+=(--gurobi --threads "$cpus"); for o in ${STUDIO_SOLVER_OPTIONS:-}; do a+=(--solver-option "$o"); done ;;
    highs)  a+=(--threads "$cpus");          for o in ${STUDIO_SOLVER_OPTIONS:-}; do a+=(--highs-option "$o"); done ;;
    mosek)  a+=(--mosek) ;;
    cplex)  a+=(--cplex) ;;
    *) echo "unknown solver ${STUDIO_SOLVER}" >&2; return 2 ;;
  esac
  printf '%s\n' "${a[@]}"
}

# run_status <out_dir>/<case> <console log>: STAGE, PROGRESS, VERDICT, OBJECTIVE lines of a run folder (where the run writes)
run_status() {                     # (every pipeline ends in || true: the scripts run with set -e, and a grep may find nothing)
  local r=$1 console=${2:-} v g s o
  v=$(grep -h "^VERDICT" "$r"/report_*.txt 2>/dev/null | head -1 | sed 's/^VERDICT *//' || true)
  o=$(grep -ho "objective [-+0-9.eE]*;" "$r"/report_*.txt 2>/dev/null | tail -1 | sed -E 's/objective ([-+0-9.eE]+);/\1/' || true)
  # Gurobi's barrier lines (iteration, objectives, infeasibilities, time) or crossover's pushes; HiGHS's ipx lines
  g=$(grep -hE "^ *[0-9]+ +[-+0-9.e]+ +[-+0-9.e]+ +[0-9.e+-]+ +[0-9.e+-]+ +[0-9.e+-]+ +[0-9]+s|Pushes remaining" "$r"/gamslp.log 2>/dev/null | tail -1 || true)
  [ -z "$g" ] && g=$(grep -hE "^ *[0-9]+ +[-+0-9.e]+ +[-+0-9.e]+ " "$r"/julia.log 2>/dev/null | tail -1 || true)
  if [ -n "$v" ]; then s="finished"
  elif [ -s "$r/gamslp.log" ] || grep -q "solving with" "$r/julia.log" 2>/dev/null; then s="solving"
  elif [ -s "$r/julia.log" ]; then s="building the equations"
  elif [ -n "$console" ] && [ -s "$console" ]; then s="preprocessing"
  else s="starting"; fi
  echo "STAGE $s"
  [ -n "$g" ] && echo "PROGRESS $g"
  [ -n "$v" ] && echo "VERDICT $v"
  [ -n "$o" ] && echo "OBJECTIVE $o"
  return 0
}

# solver_log <out_dir>/<case>: the log a user wants to watch: Gurobi's, else Julia's (HiGHS writes there)
solver_log() {
  local r=$1
  if [ -s "$r/gamslp.log" ]; then echo "$r/gamslp.log"; else echo "$r/julia.log"; fi
}

# require_mux <host>: refuse to reach a CECI cluster unless ssh multiplexes its connections (ControlMaster): every ssh,
# rsync or scp otherwise opens a new connection through the gwceci gateway, and our polling loops made far too many
# (the CECI administrators' requests of 3-4 Dec 2026). See README section "Clusters and ssh" and docs/data/clusters.md.
require_mux() {
  local h=$1
  if ! ssh -G "$h" 2>/dev/null | grep -qi '^controlmaster auto'; then
    echo "ssh to $h is not multiplexed: add 'ControlMaster auto', 'ControlPath ~/.ssh/cm-%r@%h:%p' and" \
         "'ControlPersist 10m' to its Host section (and gwceci's) in ~/.ssh/config (docs/data/clusters.md)" >&2
    return 1
  fi
}
