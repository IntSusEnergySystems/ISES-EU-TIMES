"""Build data/glossary.json: plain-language meaning of TIMES names (input parameters, sets, index dimensions, Veda
result attributes), so the dashboard can explain the cryptic codes in tooltips.

    python scripts/build_glossary.py <TIMES-OS folder> <out json>

Sources, in order of precedence:
  1. scripts/glossary_curated.json  hand-written explanations (TIMES documentation, Part II) for the common names
  2. the TIMES v4.9.8 declaration files shipped with TIMES-OS (times_pp/timespp/times_src/*), whose GAMS
     declarations carry a short text: PARAMETER NCAP_COST(REG,ALLYEAR,PRC,CUR) 'Investment cost for new capacity'
  3. times_pp/timespp/declarations.json for the index domain of each name
"""
import json
import re
import sys
from pathlib import Path

DECL = re.compile(r"\b([A-Z][A-Z0-9_]*)\s*(?:\(([^)]*)\))?\s+'([^']{3,})'")


def main(timesos: str, out: str):
    src = Path(timesos) / "times_pp" / "timespp"
    found = {}
    for f in sorted((src / "times_src").iterdir()):
        for name, dom, desc in DECL.findall(f.read_text(errors="replace")):
            found.setdefault(name, {"desc": desc.strip(), "domain": [d.strip() for d in dom.split(",")] if dom else []})
    decl = json.loads((src / "declarations.json").read_text())
    curated = json.loads((Path(__file__).parent / "glossary_curated.json").read_text())
    names = {}
    for name in set(found) | set(decl):
        e = {"kind": decl.get(name, {}).get("kind", ""),
             "domain": decl.get(name, {}).get("domain") or found.get(name, {}).get("domain", []),
             "desc": found.get(name, {}).get("desc", "")}
        names[name] = e
    for name, c in curated["parameters"].items():
        names.setdefault(name, {"kind": "par", "domain": [], "desc": ""})
        names[name].update({k: v for k, v in c.items() if v})
    g = {"names": names, "dims": curated["dims"], "vd_attributes": curated["vd_attributes"],
         "vd_dims": curated["vd_dims"], "code_hints": curated["code_hints"]}
    Path(out).write_text(json.dumps(g, indent=1, sort_keys=True))
    print(f"{len(names)} names ({sum(1 for v in names.values() if v['desc'])} described), "
          f"{len(g['vd_attributes'])} result attributes -> {out}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
