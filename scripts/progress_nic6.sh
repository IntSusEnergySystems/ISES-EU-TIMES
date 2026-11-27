#!/bin/bash
# Progress of the TIMES-OS runs on nic6: queue, stage of each run (preprocess, build, solve), the last line of
# Gurobi's log (barrier: iteration, primal/dual objective, infeasibilities, time; crossover: pushes left) and
# the verdict when finished.   scripts/progress_nic6.sh [case ...]
ssh nic6 'bash -s' -- "$@" <<'REMOTE'
cd /scratch/ulg/thermlab/squoilin/TIMES
squeue -u $USER -o "%.8i %.24j %.2t %.10M %.6C %R"
for d in runs runs_x runs_alt runs_tiny runs_dflt runs_scale runs_inf runs_inf2 runs_infd runs_inf3 runs_v3h runs_v3noinf runs_v3b runs_nz3a runs_nz3b runs_v3c runs_v3d runs_nz3c runs_nz3d runs_v4a runs_v4b runs_v4c runs_v4d runs_v4e; do
  for r in $d/*/; do
    c=$(basename $r); [ $# -gt 0 ] && [[ ! " $* " =~ " $c " ]] && continue
    v=$(grep -h "^VERDICT" $r/report_*.txt 2>/dev/null | cut -c1-90)
    if [ -n "$v" ]; then printf "%-40s %s\n" "$d/$c" "$v"; continue; fi
    g=$(grep -E "^ *[0-9]+ +[-0-9.e+]+ +[-0-9.e+]+ |Pushes remaining|^ *[0-9]+ +[-0-9.e+]+ +[-0-9.e+]+ +[0-9]+s" $r/gamslp.log 2>/dev/null | tail -1)
    s=$(grep -E "built:|solving with" $r/julia.log 2>/dev/null | tail -1 | cut -c1-60)
    printf "%-40s %s | %s\n" "$d/$c" "${s:-preprocessing}" "$g"
  done
done
REMOTE
