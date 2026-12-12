"""A TIMES run folder from xl2times's output: its DD files (output.dd, the timeslices ts.dd), and the run file of a
reference case (the published one) with its $BATINCLUDE lines of DD files replaced by them, so that TIMES-OS runs
the model generated from the workbooks with the same switches and periods as the reference.

    .venv/bin/python -m datapipe.veda.run_folder <xl2times output folder> <reference run folder> <new run folder>
"""
import re
import shutil
import sys
from pathlib import Path


# the IND template's new units: <subsector><use><fuel> with a vintage other than 00 (01 new, 05 and 10 improved), e.g.
# IOIPRCGAS01, IPPHIGQUA05; the existing ones end in 00, the fuel techs (INDGAS00...) start with IND
NEW_INDUSTRY = re.compile(r"^I(IS|AL|CU|NF|AM|CL|CH|CM|LM|GF|GH|NM|OI|PP)[A-Z0-9-]*?(0[1-9]|[1-9][0-9])$", re.I)


def base_year_bounds(dd: Path, start: int, end: int | None = None) -> list[str]:
    """NCAP_BND(r, start, p, UP) = 0 for every technology (a process with an investment cost) whose NCAP_START is at or
    before the base period's end (`end`, default the start year: TIMES lets a process invest in the period that holds
    its START, and since decision D12 the base period 2019 runs to 2021, halfway to 2023: the first D12 fast case built
    12 million dwelling retrofits of START 2020-2021 in 2019, against the old stock's paths; docs/data/phase1.md
    section 128): new technologies (the SubRES ones, START 2011...) come in the period after the base year, as
    in the published model (base year 2010, START 2011, first periods 2010, 2012). With the base year moved to 2019
    they could be built in 2019 itself, and were: 936 base-year investments in the first v5 solve, among them
    28 %-efficient LPG stoves burning a surplus of refinery LPG. The base year is its stocks (PRC_RESID, NCAP_PASTI to
    2019). Processes without an investment cost are left alone: their capacity is no stock but an accounting device
    (biomass supply MINBIO*, feed-in tariffs, subsidies, storage and sink accounts, LOWAF): bounded, they could not run
    in 2019, and the third v5 solve imported 1,442 PJ of dummy wood. The IND template's new units (NEW_INDUSTRY) are
    bounded too, whatever their cost and START: they have no START, and some no investment cost, and the fifteenth
    solve built 771 units of them in 2019 (France's other industries ran new gas and biomass process heat at 57 and 50
    PJ beside idle existing oil and gas units sized on the 2019 balance; docs/data/phase1.md section 51)."""
    start_of, cost, industry, section = {}, set(), set(), None
    with dd.open(errors="replace") as f:
        for line in f:
            m = re.match(r"^([A-Z_]+) ' '/", line)
            if m:
                section = m.group(1)
                continue
            if line.strip() == "SET TOP":
                section = "TOP"
            elif section == "NCAP_START":
                m = re.match(r"'([^']+)'\.'([^']+)' (\d+)", line)
                if m:
                    start_of[(m.group(1), m.group(2))] = int(m.group(3))
            elif section == "NCAP_COST":
                m = re.match(r"'([^']+)'\.'[^']+'\.'([^']+)'\.'[^']+' ([-\d.eE+]+)", line)
                if m and float(m.group(3)) > 0:
                    cost.add((m.group(1), m.group(2)))
            elif section == "TOP" and line.startswith("/;"):
                section = None
            elif section == "TOP":
                m = re.match(r"'([^']+)'\.'([^']+)'\.", line)
                if m and NEW_INDUSTRY.match(m.group(2)):
                    industry.add((m.group(1), m.group(2)))
    keys = {(r, p) for (r, p), y in start_of.items() if y <= (end or start) and (r, p) in cost} | industry
    return [f"'{r}'.'{start}'.'{p}'.'UP' 0" for r, p in sorted(keys)]


def past_investments(dd: Path, start: int) -> list[str]:
    """NCAP_PASTI(r, y, p) for every fixed or minimum new capacity (NCAP_BND FX/LO > 0) of a year before the start
    year, added to the past investment of that year if there is one: the published model enters some existing
    capacity as investments in its first periods (pumped storage P_ESTHYDPS101 in 2010, 49 GW; LNG terminals and
    storage 2006-2016; biofuel plants 2005-2010; two nuclear new builds), which TIMES drops once they are before the
    horizon. Olkiluoto 3 (2013 in the data, in operation 2023) and Flamanville 3 (2018, connected 2024) come into
    the 2019 stock this way until the nuclear plans are updated."""
    bnd, pasti, section = {}, {}, None
    with dd.open(errors="replace") as f:
        for line in f:
            m = re.match(r"^([A-Z_]+) ' '/", line)
            if m:
                section = m.group(1)
                continue
            if section == "NCAP_BND":
                m = re.match(r"'([^']+)'\.'(\d+)'\.'([^']+)'\.'(FX|LO)' ([-\d.eE+]+)", line)
                if m and 1900 < int(m.group(2)) < start and float(m.group(5)) > 0:
                    key = (m.group(1), m.group(2), m.group(3))
                    bnd[key] = max(bnd.get(key, 0.0), float(m.group(5)))
            elif section == "NCAP_PASTI":
                m = re.match(r"'([^']+)'\.'(\d+)'\.'([^']+)' ([-\d.eE+]+)", line)
                if m:
                    pasti[(m.group(1), m.group(2), m.group(3))] = float(m.group(4))
    return [f"'{r}'.'{y}'.'{p}' {v + pasti.get((r, y, p), 0.0)!r}" for (r, y, p), v in sorted(bnd.items())]


UC_REBASE = Path(__file__).resolve().parents[2] / "model" / "v5" / "uc_rebase.csv"


def _rule(name: str, rules) -> str | None:
    """the rule of model/v5/uc_rebase.csv for a UC: its own name, else the first pattern (fnmatch: * and ?) it matches"""
    import fnmatch
    if name in rules:
        return name
    return next((k for k in rules if any(c in k for c in "*?") and fnmatch.fnmatchcase(name, k)), None)


def rebase_ucs(dd: Path, start: int, rules: Path = UC_REBASE) -> list[str]:
    """Apply model/v5/uc_rebase.csv to the user constraints of a model with a moved start year (their right-hand sides
    UC_RHS* and their coefficients UC_FLO, UC_COMPRD, UC_CAP...); the edits made. Actions: drop_before_start (a value of
    a year before the start year, where the same entry also has one at or after it: history the base year now gives;
    UC values interpolate into 2019, unlike bounds; an entry given only before the start year is kept, as it
    extrapolates), drop (the whole RHS: the UC then has no bound). The UCs calibrated on the published base year's
    transition are re-based one by one there, each with its reason (docs/data/phase1.md section 24)."""
    import csv as _csv
    if not rules.exists():
        return []
    table = list(_csv.DictReader(open(rules, newline="", encoding="utf-8")))
    act = {r["uc"].upper(): r["action"] for r in table if r["action"] in ("drop_before_start", "drop")}
    where = {r["uc"].upper(): {g.strip().upper() for g in (r.get("regions") or "").split(",") if g.strip()} for r in table}
    if not act:
        return []
    lines = dd.read_text(errors="replace").split("\n")

    def parse(i, section, line):
        parts = re.findall(r"'([^']*)'", line)
        uc = next((r for r in (_rule(p.upper(), act) for p in parts) if r), None)
        if not uc:
            return None
        if where.get(uc) and not ({p.upper() for p in parts} & where[uc]):
            return None                                # the rule is limited to other regions
        ys = [k for k, p in enumerate(parts) if p.isdigit() and len(p) == 4]
        if not ys:
            return uc, None, None
        k = ys[0]
        return uc, int(parts[k]), (section, tuple(parts[:k] + parts[k + 1:]))

    section, rows = None, {}
    for i, line in enumerate(lines):
        m = re.match(r"^([A-Z_]+) ' '/", line)
        if m:
            section = m.group(1)
        elif line.startswith("/"):
            section = None
        elif section and section.startswith("UC_"):
            r = parse(i, section, line)
            if r:
                rows[i] = (section, *r)
    later = {key for (_, uc, y, key) in rows.values() if y is not None and y >= start}
    drop, log = set(), []
    for i, (section, uc, y, key) in rows.items():
        if (act[uc] == "drop" and section.startswith("UC_RHS")) or \
                (act[uc] == "drop_before_start" and y is not None and y < start and key in later):
            drop.add(i)
            log.append(f"{section}: {lines[i].strip()}")
    if drop:
        dd.write_text("\n".join(line for i, line in enumerate(lines) if i not in drop))
    return log


def skip_start_year(dd: Path, milestones: list[int], rules: Path = UC_REBASE) -> list[str]:
    """UC_T_EACH(r, uc, t) for the milestones after the start year (skip_start_year) or after a given year
    (skip_until:<year>), for the UCs of model/v5/uc_rebase.csv with those actions, in the regions where they are on
    (UC_R_EACH, UC_R_SUM): without UC_T_EACH a UC applies to every period;
    with it, to those listed. For the forward-looking requirements of the system (adequacy, a minimum share of
    dispatchable generation): the base year's fleet is history, given as stock, and cannot be adapted to them."""
    import csv as _csv
    if not rules.exists():
        return []
    table = [r for r in _csv.DictReader(open(rules, newline="", encoding="utf-8"))
             if r["action"] == "skip_start_year" or r["action"].startswith("skip_until:")]
    ucs = {r["uc"].upper() for r in table}
    until = {r["uc"].upper(): int(r["action"].split(":")[1]) if ":" in r["action"] else milestones[0] for r in table}
    where = {r["uc"].upper(): {g.strip().upper() for g in (r.get("regions") or "").split(",") if g.strip()} for r in table}
    if not ucs:
        return []
    regions, inside = [], False
    with dd.open(errors="replace") as f:
        for line in f:
            if line.startswith(("SET UC_R_EACH", "SET UC_R_SUM")):        # regional UCs and those summed over regions
                inside = True
                continue
            if inside and line.startswith("/;"):
                inside = False
                continue
            if inside:
                parts = re.findall(r"'([^']*)'", line)
                rule = _rule(parts[1].upper(), ucs) if len(parts) == 2 else None
                if rule and (not where[rule] or parts[0].upper() in where[rule]):
                    regions.append((parts[0], parts[1], rule))
    return [f"'{r}'.'{u}'.'{t}'" for r, u, k in dict.fromkeys(regions) for t in milestones if t > until[k]]


def drop_foreign_period_ends(dd: Path, milestones: list[str]) -> int:
    """Empty the DD's period ends E when they are not the run's periods; the number of values removed.

    Veda writes E for the period definition it generates (the published BAU: 2060 -> 2066) and none for a case with
    periods of its own (NetZero), whose ends TIMES then computes (the last: 2065). xl2times writes SysSettings'
    active definition for every case: NetZero ran on its own milestones with BAU's E, TIMES kept E(2060) = 2066 (it
    recomputes every end but the last), and the salvage value was discounted one year more: +4.85e-3 on the
    objective, all in Cost_Salv. The block stays, empty ($ONEMPTY)."""
    text = dd.read_text(errors="replace")
    m = re.search(r"(?m)^E ' '/\n(.*?)^/;", text, flags=re.S)
    if not m:
        return 0
    keys = re.findall(r"^'?(\d{4})'?\s", m.group(1), flags=re.M)
    if not keys or sorted(keys) == sorted(milestones):
        return 0
    dd.write_text(text[:m.start(1)] + text[m.end(1):])
    return len(keys)


BOUNDS = ("ACT_BND", "CAP_BND", "NCAP_BND", "FLO_BND", "FLO_SHAR", "COM_BNDPRD", "COM_BNDNET", "IRE_BND")


def _bound_at(points: dict, option: int, t: int) -> float | None:
    """a bound's value at milestone t: given there, or by TIMES's interpolation options (1-5: interpolated between
    the given years; 3 and 5 extrapolated forward, 3 and 4 backward); otherwise none"""
    if t in points:
        return points[t]
    ys = sorted(points)
    if not ys or not 1 <= option <= 5:
        return None
    lo, hi = [y for y in ys if y < t], [y for y in ys if y > t]
    if lo and hi:
        a, b = lo[-1], hi[0]
        return points[a] + (points[b] - points[a]) * (t - a) / (b - a)
    if lo and option in (3, 5):
        return points[lo[-1]]
    if hi and option in (3, 4):
        return points[hi[0]]
    return None


def bound_conflicts(dds: list[Path], milestones: list[int]) -> list[str]:
    """The bounds whose LO exceeds their UP at a milestone (the same variable: infeasible whatever the dummies),
    read from the DD files in order (a later value overrides); e.g. the calibration corridor's gas floors above
    Eurostat's 2020 and 2023 caps (docs/data/phase1.md section 33)."""
    series = {}
    for dd in dds:
        section = None
        for line in dd.read_text(errors="replace").splitlines():
            m = re.match(r"^([A-Z_]+) ' '/", line)
            if m:
                section = m.group(1) if m.group(1) in BOUNDS else None
                continue
            if section is None or line.startswith("/"):
                section = None
                continue
            m = re.match(r"^'([^']*)'\.'([^']*)'\.(.*)\.'(LO|UP)'\s+(\S+)", line)
            if m:
                region, year, rest, lim, v = m.groups()
                s = series.setdefault((section, region, rest), {}).setdefault(lim, {})
                s[int(year)] = float(v)
    out = []
    for (section, region, rest), lims in series.items():
        if "LO" not in lims or "UP" not in lims:
            continue
        lo, up = lims["LO"], lims["UP"]
        olo, oup = int(lo.pop(0, 0)), int(up.pop(0, 0))
        for t in milestones:
            a, b = _bound_at(lo, olo, t), _bound_at(up, oup, t)
            if a is not None and b is not None and a > b + 1e-6 * max(1.0, abs(b)):
                out.append(f"{section} {region}.{t}.{rest} LO {a:.6g} > UP {b:.6g}")
    return out


def fixboh_lines(body: str, year: int, point: str, nl: str = "\n") -> str:
    """the run file with its periods up to `year` fixed to an earlier run's solution: `$SET FIXBOH <year>` and `$SET
    LPOINT <point>` after RUN_NAME (TIMES; TIMES-OS reads the point `<point>_p.parquet` where TIMES looks, or in
    TIMES_POINTS). A policy case (NetZero) keeps the reference case's calibrated base year: free, its foresight moved
    2019 within the calibration corridor and took UC slack there (docs/data/phase1.md section 114)"""
    body = re.sub(r"(?im)^\$SET\s+(FIXBOH|LPOINT)\b.*\r?\n", "", body)
    m = re.search(r"(?im)^\$SET RUN_NAME [^\r\n]*", body)
    lines = f"$SET FIXBOH {year}{nl}$SET LPOINT {point}{nl}"
    return body[:m.end()] + nl + lines.rstrip("\r\n") + body[m.end():] if m else lines + body


def main(out: str, ref: str, dst: str, fixboh: int | None = None, point: str = "case") -> Path:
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
            end = (int(years[0]) + int(years[1])) // 2 if len(years) > 1 else int(years[0])   # TIMES's period end
            bnd = base_year_bounds(d / "output.dd", int(years[0]), end)
            past = past_investments(d / "output.dd", int(years[0]))
            each = skip_start_year(d / "output.dd", [int(y) for y in years])
            if bnd or past or each:
                (d / "base_year.dd").write_text("\n".join(
                    ["$ONEMPTY", "$ONEPS", "$ONWARNING", "", "* the base year: no new technology in it, the investments "
                     "fixed before it as past ones, the UCs that start after it (datapipe/veda/run_folder.py)",
                     "PARAMETER", "", "NCAP_BND ' '/", *bnd, "/;", "PARAMETER", "", "NCAP_PASTI ' '/", *past, "/;",
                     "SET UC_T_EACH", "/", *each, "/;", ""]))
                body = re.sub(r"(?im)^(\$BATINCLUDE output\.dd[^\n]*\n)", lambda m: m.group(1) + "$BATINCLUDE base_year.dd" + nl,
                              body, count=1)
                dds.append(f"base_year.dd ({len(bnd)} bounds, {len(past)} past investments, {len(each)} UC periods)")
            edits = rebase_ucs(d / "output.dd", int(years[0]))
            if edits:
                (d / "uc_rebase.log").write_text("\n".join(edits) + "\n")
                dds.append(f"UC re-base: {len(edits)} values removed (uc_rebase.log)")
    run_ms = re.search(r"(?im)^\s*SET\s+MILESTONYR\s*/([^/]*)/", body)
    if run_ms and "output.dd" in dds and drop_foreign_period_ends(d / "output.dd", re.findall(r"\d{4}", run_ms.group(1))):
        dds.append("(E of other periods emptied)")
    if run_ms and "output.dd" in dds:
        bad = bound_conflicts([d / "output.dd"] + ([d / "base_year.dd"] if (d / "base_year.dd").exists() else []),
                              [int(y) for y in re.findall(r"\d{4}", run_ms.group(1))])
        if bad:
            (d / "bound_conflicts.log").write_text("\n".join(bad) + "\n")
            raise SystemExit(f"{d}: {len(bad)} bounds with LO above UP, the model would be infeasible "
                             f"(bound_conflicts.log): {bad[0]}")
    body = re.sub(r"(\$SET RUN_NAME ')[^']*(')", lambda m: m.group(1) + name + m.group(2), body)
    if fixboh:
        body = fixboh_lines(body, int(fixboh), point, nl)
    with (d / f"{name}.run").open("w", newline="") as f:
        f.write(body)
    for opt in ref_p.glob("*.opt"):
        shutil.copy2(opt, d / opt.name)
    print(f"{d}: {', '.join(dds)} + {name}.run (from {run.name})")
    return d


if __name__ == "__main__":
    a = sys.argv[1:]
    fix = a[a.index("--fixboh") + 1] if "--fixboh" in a else None        # run_folder <out> <ref> <dst> [--fixboh <year>]
    main(*[x for i, x in enumerate(a) if x != "--fixboh" and (i == 0 or a[i - 1] != "--fixboh")][:3], fixboh=fix)
