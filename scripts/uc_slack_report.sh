#!/bin/bash
# Which user constraints a run violates: use of the UC slack IMPDUCZ (VAR_FOut), by UC, from a Veda .vd file.
#   scripts/uc_slack_report.sh <file.vd>
VD=$1
grep '^"VAR_FOut","[^"]*","IMPDUCZ"' "$VD" | tr -d '"' | awk -F, '
  { uc=$2; sub(/[-_]$/, "", uc); side=($2 ~ /-$/) ? "over UP " : "under LO"; k=uc " " side
    s[k]+=$9; if (!((k, $4) in seen)) { seen[k, $4]=1; per[k]=per[k] " " $4 }; if (!((k, $5) in sr)) { sr[k, $5]=1; nr[k]++ } }
  END { for (k in s) printf "%12.1f  %-58s %2d regions  periods:%s\n", s[k], k, nr[k], per[k] }' | sort -rn | head -${2:-25}
grep '^"Cost_NPV","[^"]*","IMPDUCZ"' "$VD" | awk -F, '{ s+=$NF } END { printf "penalty (discounted) %.0f MEUR\n", s }'
grep '^"ObjZ"' "$VD" | awk -F, '{ printf "objective %.0f MEUR\n", $NF }'
