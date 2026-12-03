"""Scenarios: scenarios/<name>.toml, built into run folders (cases/<name>/, or the published folder itself).

A scenario is one of
  - a published case:   source = "TIMES-OS-models/JRC-EU-TIMES/JRC_BAU"        (run as it is, nothing is copied)
  - a derived case:     base = "<another scenario>" and any of
        builder = ["scripts/make_corrected_case.py", "{base_dir}", "{case_dir}", "{base_data}", ...]
                  a command that writes the run folder ({base_dir}: the base's run folder, {case_dir}: this one's,
                  {base_data}: the base's dashboard data, {root}: this project); without it, the base's files are
                  linked and its run file copied under this scenario's name
        overrides = ["scenarios/<name>/overrides.csv"]
                  parameter values, written to zz_overrides.dd and included after every other DD file, so that they
                  replace the values of the same parameter and indices: columns parameter, indices (dot-separated,
                  in TIMES's order: AT.2030.TCAR), value, unit (optional: a value in TWh, MEUR/TWh... is converted
                  to the model's PJ), comment
        extra_dd = ["scenarios/<name>/more.dd"]       DD files added to the run, before the overrides
[solve] says how to run it (solver, options, environment, cores, time) and [reference] what a verified run gave.
"""
import csv
import os
import re
import shutil
import subprocess
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from . import config, units


@dataclass
class Scenario:
    name: str
    description: str = ""
    source: str = ""                 # a published run folder (relative to the project)
    base: str = ""                   # or another scenario
    builder: list = field(default_factory=list)
    overrides: list = field(default_factory=list)
    extra_dd: list = field(default_factory=list)
    solve: dict = field(default_factory=dict)
    reference: dict = field(default_factory=dict)
    file: Path | None = None

    @property
    def derived(self) -> bool:
        return bool(self.base)

    def case_dir(self) -> Path:
        """the run folder TIMES-OS is given"""
        if not self.derived:
            p = Path(self.source)
            return p if p.is_absolute() else config.ROOT / p
        return config.path("cases") / self.name

    def built(self) -> bool:
        d = self.case_dir()
        return d.is_dir() and any(d.glob("*.run"))

    def data_dir(self) -> Path:
        return config.path("data") / self.name

    def solve_settings(self) -> dict:
        """[solve] of studio.toml, then of the published case, of each base, and of this scenario: the nearest wins
        (env is merged)"""
        s = {"solver": "gurobi", "options": [], "env": {}, "cpus": 40, "time": "0-06:00:00"}
        for x in [config.settings().get("solve", {})] + [c.solve for c in reversed(chain(self))]:
            env = {**s["env"], **x.get("env", {})}
            s.update(x)
            s["env"] = env
        return s


def scenario_file(name: str) -> Path:
    return config.path("scenarios") / f"{name}.toml"


def load(name: str) -> Scenario:
    f = scenario_file(name)
    if not f.exists():
        raise SystemExit(f"no scenario {name} ({f} does not exist); `studio scenarios` lists them")
    d = tomllib.loads(f.read_text())
    known = Scenario.__dataclass_fields__
    unknown = set(d) - set(known)
    if unknown:
        raise SystemExit(f"{f}: unknown keys {sorted(unknown)}")
    return Scenario(name=name, file=f, **d)


def catalogue() -> list[Scenario]:
    return [load(p.stem) for p in sorted(config.path("scenarios").glob("*.toml"))]


def chain(s: Scenario) -> list[Scenario]:
    """the scenario and its bases, the published case last"""
    out, seen = [s], {s.name}
    while out[-1].derived:
        b = load(out[-1].base)
        if b.name in seen:
            raise SystemExit(f"scenario {s.name}: its bases loop ({' -> '.join(x.name for x in out)} -> {b.name})")
        out.append(b)
        seen.add(b.name)
    return out


# ---------------------------------------------------------------- building

def _run_file(d: Path) -> Path:
    runs = sorted(d.glob("*.run"))
    if len(runs) != 1:
        raise SystemExit(f"{d}: {len(runs)} run files, expected one")
    return runs[0]


def _include_last(run: Path, dd: str, new_name: str | None = None) -> None:
    """add $BATINCLUDE <dd> after the last DD file the run file includes (keeping its line endings)"""
    text = run.open(newline="").read()
    nl = "\r\n" if "\r\n" in text else "\n"
    if re.search(rf"^\$BATINCLUDE\s+{re.escape(dd)}\b", text, flags=re.M | re.I):
        return
    last = list(re.finditer(r"^\$BATINCLUDE\s+\S+\.dd[^\n]*\n", text, flags=re.M | re.I))[-1]
    text = text[:last.end()] + f"$BATINCLUDE {dd}" + nl + text[last.end():]
    with run.open("w", newline="") as f:
        f.write(text)


def link_from(base_dir: Path, case_dir: Path) -> Path:
    """a run folder whose files are links to the base's (resolved to the published files) and whose run file is a
    copy under the scenario's name (RUN_NAME too): what make_ucfix_case.py does, without a correction"""
    case_dir.mkdir(parents=True, exist_ok=True)
    for f in base_dir.iterdir():
        if f.suffix.lower() == ".run" or f.is_dir() or f.name == "expected.json":     # the base's published result
            continue
        dst = case_dir / f.name
        if dst.exists() or dst.is_symlink():
            dst.unlink()
        if f.name.startswith("zz_") and not f.is_symlink():
            shutil.copy2(f, dst)                      # the corrections of the base belong to it: copied, not linked
        else:
            os.symlink(os.path.relpath(f.resolve(), case_dir), dst)
    run = _run_file(base_dir)
    text = run.open(newline="").read()
    name = case_dir.name.lower()
    text = re.sub(r"(\$SET RUN_NAME ')[^']*(')", lambda m: m.group(1) + name + m.group(2), text)
    with (case_dir / f"{name}.run").open("w", newline="") as f:
        f.write(text)
    return case_dir


def _dd_key(indices: str) -> str:
    parts = [p.strip() for p in str(indices).split(".") if p.strip() != ""]
    return ".".join(p if re.fullmatch(r"\d+", p) else f"'{p.strip(chr(39))}'" for p in parts)


def read_overrides(files: list) -> list[dict]:
    rows = []
    for fn in files:
        p = Path(fn)
        p = p if p.is_absolute() else config.ROOT / p
        with p.open(newline="", encoding="utf-8") as f:
            for i, r in enumerate(csv.DictReader(f), start=2):
                if not (r.get("parameter") or "").strip() or (r.get("parameter") or "").lstrip().startswith("#"):
                    continue
                try:
                    v = float(r["value"])
                except (KeyError, ValueError):
                    raise SystemExit(f"{p}:{i}: value {r.get('value')!r} is not a number")
                unit = (r.get("unit") or "").strip()
                rows.append({"parameter": r["parameter"].strip().upper(), "indices": r.get("indices", "").strip(),
                             "value": units.to_model(v, unit), "given": v, "unit": unit,
                             "comment": (r.get("comment") or "").strip(), "file": str(p), "line": i})
    return rows


def write_overrides(case_dir: Path, rows: list[dict]) -> Path:
    lines = ["$ONEMPTY", "$ONEPS", "$ONWARNING", "",
             "* Parameter overrides of this scenario (studio): values in the model's units (PJ for energy)"]
    by = {}
    for r in rows:
        by.setdefault(r["parameter"], []).append(r)
    for par, rs in by.items():
        lines += ["PARAMETER", f"{par} ' '/"]
        for r in rs:
            if r["unit"] and units.factor(r["unit"]) != 1:
                lines.append(f"* {r['given']:g} {r['unit']} in the model's units:")
            lines.append(f"{_dd_key(r['indices'])} {r['value']!r}")
        lines += ["/;", ""]
    out = case_dir / "zz_overrides.dd"
    out.write_text("\n".join(lines))
    return out


def stale(s: Scenario, base_dir: Path) -> bool:
    """a derived run folder older than a file of its base's run folder, or than its overrides and extra DD files: the
    base was rebuilt (a regenerated v5 case under JRC_BAU_v5_fast) or the scenario's inputs edited since"""
    built = _run_file(s.case_dir()).stat().st_mtime
    inputs = [f for f in base_dir.iterdir() if f.is_file()] + [config.ROOT / x for x in s.overrides + s.extra_dd]
    return any(f.exists() and f.stat().st_mtime > built for f in inputs)


def build(s: Scenario, force: bool = False, quiet: bool = False) -> Path:
    """build the run folder of a scenario (and of its bases, if needed)"""
    say = (lambda *a: None) if quiet else print
    if not s.derived:
        d = s.case_dir()
        if not d.is_dir():
            raise SystemExit(f"scenario {s.name}: its source {d} does not exist")
        return d
    base = load(s.base)
    base_dir = build(base, quiet=quiet)
    d = s.case_dir()
    if d.exists() and not force and s.built() and not stale(s, base_dir):
        return d
    if d.exists():
        shutil.rmtree(d)
    if s.builder:
        sub = {"{base_dir}": str(base_dir), "{case_dir}": str(d), "{base_data}": str(base.data_dir()),
               "{root}": str(config.ROOT)}
        cmd = [sub.get(a, a) for a in s.builder]
        if cmd[0].endswith(".py"):
            cmd = [config.python()] + cmd
        say("build:", " ".join(cmd))
        subprocess.run(cmd, cwd=config.ROOT, check=True)
    else:
        link_from(base_dir, d)
    for extra in s.extra_dd:
        p = config.ROOT / extra
        shutil.copy2(p, d / p.name)
        _include_last(_run_file(d), p.name)
    if s.overrides:
        rows = read_overrides(s.overrides)
        write_overrides(d, rows)
        _include_last(_run_file(d), "zz_overrides.dd")
        say(f"{s.name}: {len(rows)} parameter values overridden (zz_overrides.dd)")
    say(f"{s.name}: built in {d}")
    return d


def new(name: str, base: str, description: str = "", overrides: str | None = None) -> Path:
    """a new scenario derived from <base>, with an overrides file to fill in (a template if none is given)"""
    if not re.fullmatch(r"[A-Za-z0-9_\-]+", name):
        raise SystemExit("a scenario name is letters, digits, _ and - only")
    f = scenario_file(name)
    if f.exists():
        raise SystemExit(f"{f} exists already")
    load(base)
    folder = config.path("scenarios") / name
    folder.mkdir(parents=True, exist_ok=True)
    ov = folder / "overrides.csv"
    if overrides:
        shutil.copy2(overrides, ov)
    else:
        ov.write_text("parameter,indices,value,unit,comment\n"
                      "# COM_PROJ,AT.2030.TCAR,123.4,TWh,example: a demand in 2030 (TWh, converted to PJ)\n")
    rel = ov.relative_to(config.ROOT) if ov.is_relative_to(config.ROOT) else ov       # (the folder may be elsewhere)
    desc = description.replace('"', "'")
    f.write_text(f'description = "{desc}"\nbase = "{base}"\noverrides = ["{rel}"]\n\n'
                 "# [solve]: as the base unless set here, e.g.\n# [solve]\n# options = [\"BarHomogeneous=1\"]\n")
    return f
