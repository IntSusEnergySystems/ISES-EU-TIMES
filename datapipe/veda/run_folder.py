"""A TIMES run folder from xl2times's output: its DD files (output.dd, the timeslices ts.dd), and the run file of a
reference case (the published one) with its $BATINCLUDE lines of DD files replaced by them, so that TIMES-OS runs
the model generated from the workbooks with the same switches and periods as the reference.

    .venv/bin/python -m datapipe.veda.run_folder <xl2times output folder> <reference run folder> <new run folder>
"""
import re
import shutil
import sys
from pathlib import Path


def main(out: str, ref: str, dst: str) -> Path:
    out_p, ref_p, d = Path(out), Path(ref), Path(dst)
    d.mkdir(parents=True, exist_ok=True)
    dds = [f for f in ("ts.dd", "output.dd") if (out_p / f).exists()]
    for f in dds:
        shutil.copy2(out_p / f, d / f)
    run = next(ref_p.glob("*.run"))
    text = run.open(newline="").read()
    nl = "\r\n" if "\r\n" in text else "\n"
    lines = text.split(nl)
    inc = [i for i, ln in enumerate(lines) if re.match(r"^\$BATINCLUDE\s+\S+\.dd", ln, flags=re.I)]
    new = lines[:inc[0]] + [f"$BATINCLUDE {f}" for f in dds] + [ln for i, ln in enumerate(lines[inc[0]:], inc[0]) if i not in inc]
    name = d.name.lower()
    body = nl.join(new)
    body = re.sub(r"(\$SET RUN_NAME ')[^']*(')", lambda m: m.group(1) + name + m.group(2), body)
    with (d / f"{name}.run").open("w", newline="") as f:
        f.write(body)
    for opt in ref_p.glob("*.opt"):
        shutil.copy2(opt, d / opt.name)
    print(f"{d}: {', '.join(dds)} + {name}.run (from {run.name})")
    return d


if __name__ == "__main__":
    main(*sys.argv[1:4])
