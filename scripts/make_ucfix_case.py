"""Make a corrected copy of a JRC-EU-TIMES case: the same DD files plus one that gives the user-constraint slack
process IMPDUCZ a cost.

    python scripts/make_ucfix_case.py <case folder> <new case folder> [cost, default 2222] [--var-uc-no]

Why: Veda writes, for every user constraint (UC), a dummy import process IMPDUCZ whose flows (commodities
<UC name>- and <UC name>_) enter the constraint with -1/+1, so that an infeasible UC does not make the model
infeasible. Its cost must come from the model's settings, as the other dummies' do (SysSettings.xlsx sets
ACT_COST 2222 for IMPNRGZ and IMPMATZ, 5555 for IMPDEMZ). The JRC-EU-TIMES port sets none for IMPDUCZ, so in the
published DD files every UC (CO2 targets, renewable targets, limits on refineries, exports, potentials...) can be
relaxed for free, and the solution does relax them: e.g. oil product exports grow without limit after 2040.
This adds zz_ucdummy_cost.dd (ACT_COST of IMPDUCZ = 2222 MEUR per unit, the cost of IMPNRGZ) after the other DD
files. The DD files themselves are linked, not copied.
--var-uc-no: also set $SET VAR_UC NO in the run file (Veda writes YES "so that non-binding constraints appear in
results"): the UCs are then plain rows instead of a free variable plus an equality row each (205,000 of them), the
TIMES default; same optimum, a better conditioned LP.
"""
import os
import re
import sys
from pathlib import Path


def main(src: str, dst: str, cost: float = 2222.0, var_uc_no: bool = False):
    s, d = Path(src).resolve(), Path(dst)
    d.mkdir(parents=True, exist_ok=True)
    run = next(s.glob("*.run"))
    text = run.open(newline="").read()          # keep the CRLF line endings of Veda
    dds = re.findall(r"^\$BATINCLUDE\s+(\S+\.dd)", text, flags=re.M | re.I)
    for f in s.glob("*.dd"):
        link = d / f.name
        if not link.exists():
            os.symlink(os.path.relpath(f, d), link)
    base = (s / "base.dd").read_text(errors="replace")
    m = re.search(r"^SET REG\s*\n/\n(.*?)\n/", base, flags=re.M | re.S)
    regions = [r.split("'")[1] for r in m.group(1).splitlines() if r.strip().startswith("'")]
    lines = ["$ONEMPTY", "$ONEPS", "$ONWARNING", "", "* Cost of the slack of the user constraints (see scripts/make_ucfix_case.py)",
             "PARAMETER", "", "ACT_COST ' '/"]
    lines += [f"'{r}'.2010.'IMPDUCZ'.'EUR10' {cost:g}" for r in regions]
    lines += ["/;", ""]
    (d / "zz_ucdummy_cost.dd").write_text("\n".join(lines))
    assert len(regions) > 0, "no region found in base.dd"
    # the new DD file right after the last one the run file includes
    last = dds[-1]
    nl = "\r\n" if "\r\n" in text else "\n"
    at = re.search(rf"^\$BATINCLUDE\s+{re.escape(last)}[^\n]*\n", text, flags=re.M | re.I).end()
    new = text[:at] + "$BATINCLUDE zz_ucdummy_cost.dd" + nl + text[at:]
    name = d.name.lower()
    new = re.sub(r"(\$SET RUN_NAME ')[^']*(')", lambda mm: mm.group(1) + name + mm.group(2), new)
    if var_uc_no:
        new, k = re.subn(r"^\$SET VAR_UC YES", "$SET VAR_UC NO", new, flags=re.M)
        assert k == 1, "no $SET VAR_UC YES line in the run file"
    with (d / f"{name}.run").open("w", newline="") as f:
        f.write(new)
    for opt in s.glob("*.opt"):
        if not (d / opt.name).exists():
            os.symlink(os.path.relpath(opt, d), d / opt.name)
    ts = next(s.glob("*_ts.dd"), None)
    print(f"{d}: {len(dds)} DD files linked + zz_ucdummy_cost.dd ({len(regions)} regions, ACT_COST {cost:g}); run file {name}.run"
          + (f"; timeslices {ts.name}" if ts else ""))


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    main(args[0], args[1], *(float(x) for x in args[2:3]), var_uc_no="--var-uc-no" in sys.argv)
