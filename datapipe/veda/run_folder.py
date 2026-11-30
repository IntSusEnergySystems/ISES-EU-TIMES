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
    # the timeslices where the reference reads its own (first, before TIMES's declarations), the data where it reads
    # its data files (after initsys.mod and initmty.mod: data read before them, G_DYEAR among it, are reset, and
    # the objective came out discounted to 2010 instead of 2015, 22 % low)
    ts = next((i for i in inc if re.search(r"ts\.dd\s*$", lines[i], flags=re.I)), None)
    data = [i for i in inc if i != ts]
    place = {}
    if ts is not None and "ts.dd" in dds:
        place[ts] = "$BATINCLUDE ts.dd"
    if data and "output.dd" in dds:
        place[data[0]] = "$BATINCLUDE output.dd"
    new = [place.get(i, ln) for i, ln in enumerate(lines) if i in place or i not in inc]
    name = d.name.lower()
    body = nl.join(new)
    # the periods: the run file's own SET MILESTONYR overrides the DD's. A case keeps its own (Veda writes the case's
    # period definition there: NetZero's 11 periods, not SysSettings' default 9 of BAU); a model with another start
    # year takes the generated ones (the base year 2019's smoke test ran on the published 2010, 2012, 2016... and gave
    # nonsense; NetZero, regenerated, once ran on BAU's periods)
    ms = out_p / "milestonyr.dd"
    own = re.search(r"(?im)^\s*SET\s+MILESTONYR\s*/([^/]*)/", body)
    if ms.exists() and own:
        years = re.findall(r"'?(\d{4})'?", re.sub(r"(?s)^.*?/(.*)/.*$", r"\1", ms.read_text()))
        ref_years = re.findall(r"\d{4}", own.group(1))
        if years and ref_years and years[0] != ref_years[0]:
            body = re.sub(r"(?im)^(\s*SET\s+MILESTONYR\s*/)[^/]*(/\s*;?)", lambda m: m.group(1) + ",".join(years) + m.group(2), body)
    body = re.sub(r"(\$SET RUN_NAME ')[^']*(')", lambda m: m.group(1) + name + m.group(2), body)
    with (d / f"{name}.run").open("w", newline="") as f:
        f.write(body)
    for opt in ref_p.glob("*.opt"):
        shutil.copy2(opt, d / opt.name)
    print(f"{d}: {', '.join(dds)} + {name}.run (from {run.name})")
    return d


if __name__ == "__main__":
    main(*sys.argv[1:4])
