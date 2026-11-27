"""Make a corrected version (v2, v3, v4) of a JRC-EU-TIMES case: the corrections of make_ucfix_case.py plus fixes of data
errors found with the energy balance of the Sankey (README, section 4). The published DD files are linked; the two
that change are written as filtered copies of the same name, and zz_corrections.dd is included after the others.

    .venv/bin/python scripts/make_corrected_case.py <published case folder> <new case folder> <data/<case>> [--relax <csv>]
                     [--resid <csv>] [--demand <csv>] [--dummy-cost <k>]

  C1  UC slack IMPDUCZ costs 2222 MEUR per unit (as make_ucfix_case.py).
  C2  zatemp_calibration.dd: the minimum production bounds COM_BNDPRD LO of 13 final fuels (RSDCOA, COMGAS,
      RSDBIO...) are dropped, the upper bounds kept. TIMES balances a commodity as production >= consumption, so a
      minimum on production that the end uses do not consume is thrown away: up to 1.1 EJ/yr in BAU 2060 (the
      residential biomass minimum of 2030 is extrapolated to 2060 with option 5).
  C3  uc_rsd-com.dd: the floors on the share of district heat in commercial space heating
      (RCUC-Lo_C_ES-SH-*_HET) are dropped in the regions where they cannot be met (scripts/corrections/
      dh_floors_dropped.csv: violated in the JRC_BAU_ucfix optimum, from 2016 on in most): the commercial district
      heat they need is above the calibrated maximum (COM_BNDPRD UP of COMHET), e.g. DE 2016.
  C4  ACT_EFF of the existing CHP plants (ECHP_*): power_from_jrc-idees-2015.dd updates the heat-to-power ratio
      NCAP_CHPR (all vintages) and the electrical efficiency of vintage 2010 only; the older vintages keep the
      efficiencies of base.dd, which with the new ratio give up to 178 % (the Sankey's "energy created"). Those
      vintages get the JRC-IDEES-2015 efficiency of the same plant (34 to 88 % in total).
  C5  (--relax <csv>, the v3 cases) the user constraints that the v2 optimum violates get, region by region, the
      right-hand sides of scripts/uc_relaxation.py: relaxed to what the model can reach, so that no penalty is paid.
      Their original lines are removed from the DD files that have them (UC_RHSRT, UC_RHSRTS), and the new series
      are in zz_uc_relax.dd, with interpolation option -1 (the value of each period as written).
  C6  (--resid <csv>, the v4 cases) the existing capacities (PRC_RESID) that the base-year demands need, from
      scripts/dummy_relaxation.py: the whole series of each listed process scaled by its factor, in zz_dummy_fix.dd.
  C8  (--demand <csv>, the v4 cases) the demands that the region's plants cannot meet in a period, whatever their
      capacity (an input is short, or there is no plant), lowered to what they produce (COM_PROJ of that year, from
      scripts/dummy_relaxation.py): mostly base years, in zz_dummy_fix.dd.
  C7  (--dummy-cost <k>, the v4 cases) the last-resort slacks cost k times more: Veda's dummy imports IMPNRGZ,
      IMPMATZ (2222 MEUR per unit) and IMPDEMZ (5555), and the UC slack IMPDUCZ (2222, C1), so that a demand is met by
      a real technology however expensive, rather than from nowhere (zz_dummy_fix.dd).
"""
import os
import re
import sys
from pathlib import Path

import duckdb

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_ucfix_case import main as ucfix   # noqa: E402

HERE = Path(__file__).resolve().parent
DH_FLOORS = HERE / "corrections" / "dh_floors_dropped.csv"


def block_filter(text: str, header: str, drop) -> tuple[str, int]:
    """drop(line) -> True: remove the line from the block that starts with header (up to its closing '/;')"""
    nl = "\r\n" if "\r\n" in text else "\n"
    lines = text.split(nl)
    out, inside, n = [], False, 0
    for ln in lines:
        if ln.startswith(header):
            inside = True
        elif inside and ln.startswith("/;"):
            inside = False
        if inside and drop(ln):
            n += 1
            continue
        out.append(ln)
    return nl.join(out), n


def write_filtered(src: Path, dst: Path, header: str, drop) -> int:
    text = src.open(newline="").read()
    new, n = block_filter(text, header, drop)
    if dst.is_symlink() or dst.exists():
        dst.unlink()
    with dst.open("w", newline="") as f:
        f.write(new)
    return n


def chp_efficiencies(data: Path) -> list[tuple]:
    """(region, vintage, process, efficiency): base.dd vintages of the CHP plants whose heat-to-power ratio comes from
    power_from_jrc-idees-2015.dd and whose total efficiency with it is above 100 %"""
    p = f"read_parquet('{data / 'inputs_params.parquet'}')"
    last = lambda where, keys: f"""SELECT * FROM (SELECT *, row_number() OVER (PARTITION BY {keys} ORDER BY seq DESC) k
                                   FROM {p} WHERE {where}) WHERE k = 1"""
    sql = f"""
    WITH eff AS ({last("param = 'ACT_EFF' AND d4 = 'ACT'", "d1, d2, d3, d4, d5")}),
         chpr AS (SELECT d1, d3, max(value) chpr FROM ({last("param = 'NCAP_CHPR'", "d1, d2, d3, d4")})
                  WHERE file = 'power_from_jrc-idees-2015.dd' GROUP BY ALL),
         jrc AS (SELECT d1, d3, value jrc FROM eff WHERE file = 'power_from_jrc-idees-2015.dd')
    SELECT eff.d1, eff.d2, eff.d3, jrc.jrc FROM eff JOIN chpr USING (d1, d3) JOIN jrc USING (d1, d3)
    WHERE eff.file = 'base.dd' AND eff.value * (1 + chpr.chpr) > 1 ORDER BY 1, 3, 2"""
    return duckdb.sql(sql).fetchall()


def relax_ucs(d: Path, csv: Path) -> str:
    """C5: replace the right-hand sides of the (region, UC) pairs listed in csv (scripts/uc_relaxation.py)"""
    import pandas as pd
    r = pd.read_csv(csv, dtype={"period": str, "timeslice": str}, keep_default_na=False)
    key = {t: {(a.upper(), b.upper()) for a, b in zip(g.region, g.uc)} for t, g in r.groupby("table")}
    heads = {"VAR_UCRT": "UC_RHSRT ", "VAR_UCRTS": "UC_RHSRTS "}
    pat = re.compile(r"^'([^']+)'\.'([^']+)'\.")
    dropped = 0
    for f in sorted(d.glob("*.dd")):
        if f.name.startswith("zz_"):
            continue
        text = f.open(newline="", errors="replace").read()
        if not any(h in text for h in heads.values()):
            continue
        for t, h in heads.items():
            ks = key.get(t, set())
            m = lambda ln, ks=ks: (lambda mm: bool(mm) and (mm.group(1).upper(), mm.group(2).upper()) in ks)(pat.match(ln))
            text, n = block_filter(text, h, m)
            if n:
                dropped += n
                if f.is_symlink():
                    f.unlink()
                with f.open("w", newline="") as fh:
                    fh.write(text)
    lines = ["$ONEMPTY", "$ONEPS", "$ONWARNING", "",
             "* C5: right-hand sides of the user constraints the v2 optimum violates, relaxed (scripts/uc_relaxation.py)"]
    for t, h in heads.items():
        g = r[r.table == t]
        if g.empty:
            continue
        lines += ["PARAMETER", "", f"{h}' '/"]
        ts = (lambda x: f".{x}") if t == "VAR_UCRTS" else (lambda x: "")
        for (reg, uc, s, bd), _ in g[g.bd != "N"].groupby(["region", "uc", "timeslice", "bd"]):
            lines.append(f"'{reg}'.'{uc}'.0{ts(s)}.{bd} -1")
        lines += [f"'{x.region}'.'{x.uc}'.{x.period}{ts(x.timeslice)}.{x.bd} {x.value!r}" for x in g.itertuples(index=False)]
        lines += ["/;", ""]
    (d / "zz_uc_relax.dd").write_text("\n".join(lines))
    run = next(d.glob("*.run"))
    text = run.open(newline="").read()
    nl = "\r\n" if "\r\n" in text else "\n"
    at = re.search(r"^\$BATINCLUDE\s+zz_corrections\.dd[^\n]*\n", text, flags=re.M | re.I).end()
    with run.open("w", newline="") as fh:
        fh.write(text[:at] + "$BATINCLUDE zz_uc_relax.dd" + nl + text[at:])
    return f"; C5: {dropped} UC right-hand sides replaced by {len(r)} ({len(set(zip(r.region, r.uc)))} region-UC pairs)"


def dummy_fix(d: Path, data: Path, resid: str, k: float, demand: str = "") -> str:
    """C6 and C7, in zz_dummy_fix.dd, included last"""
    import pandas as pd
    lines = ["$ONEMPTY", "$ONEPS", "$ONWARNING", "", "* C6 to C8 (see scripts/make_corrected_case.py)", ""]
    msg = ""
    if resid:
        f = pd.read_csv(resid)
        duckdb.register("f", f.assign(R=f.region.str.upper(), P=f.process.str.upper()))
        rows = duckdb.sql(f"""SELECT d1, d2, d3, value * f.factor v FROM (SELECT *, row_number() OVER
                                  (PARTITION BY upper(d1), d2, upper(d3) ORDER BY seq DESC) k
                              FROM read_parquet('{data / 'inputs_params.parquet'}') WHERE param = 'PRC_RESID')
                              JOIN f ON upper(d1) = f.R AND upper(d3) = f.P WHERE k = 1 AND d2 != '0' ORDER BY 1, 3, 2""").fetchall()
        lines += ["* C6: existing capacities scaled to the base-year demands (scripts/dummy_relaxation.py)", "PARAMETER",
                  "PRC_RESID ' '/"]
        lines += [f"'{r}'.{y}.'{p}' {v!r}" for r, y, p, v in rows]
        lines += ["/;", ""]
        msg += f"; C6: {len(f)} existing capacities scaled ({len(rows)} PRC_RESID values)"
    if demand:
        dm = pd.read_csv(demand, dtype={"year": str})
        lines += ["* C8: demands lowered to what the region's plants can produce (scripts/dummy_relaxation.py)",
                  "PARAMETER", "COM_PROJ ' '/"]
        lines += [f"'{x.region}'.{x.year}.'{x.commodity}' {x.value!r}" for x in dm.itertuples(index=False)]
        lines += ["/;", ""]
        msg += f"; C8: {len(dm)} demands lowered"
    if k:
        cost = []
        for name, base in (("syssettings.dd", None), ("zz_ucdummy_cost.dd", None)):
            text = (d / name).open(errors="replace").read()
            cost += re.findall(r"^'([^']+)'\.(\d+)\.'(IMP(?:NRG|MAT|DEM|DUC)Z)'\.'([^']+)'\s+([\d.eE+-]+)\s*$", text, flags=re.M)
        last = {(r, y, p, c): float(v) for r, y, p, c, v in cost}
        lines += [f"* C7: last-resort slacks x {k:g}", "PARAMETER", "ACT_COST ' '/"]
        lines += [f"'{r}'.{y}.'{p}'.'{c}' {v * k!r}" for (r, y, p, c), v in sorted(last.items())]
        lines += ["/;", ""]
        msg += f"; C7: {len(last)} dummy costs x {k:g}"
    (d / "zz_dummy_fix.dd").write_text("\n".join(lines))
    run = next(d.glob("*.run"))
    text = run.open(newline="").read()
    nl = "\r\n" if "\r\n" in text else "\n"
    at = list(re.finditer(r"^\$BATINCLUDE\s+zz_[^\n]*\n", text, flags=re.M | re.I))[-1].end()
    with run.open("w", newline="") as fh:
        fh.write(text[:at] + "$BATINCLUDE zz_dummy_fix.dd" + nl + text[at:])
    return msg


def main(src: str, dst: str, data: str, relax: str = "", resid: str = "", dummy_cost: float = 0.0, demand: str = ""):
    s, d, data = Path(src).resolve(), Path(dst), Path(data)
    ucfix(src, dst)                                                  # C1, links, run file
    # C2
    n2 = write_filtered(s / "zatemp_calibration.dd", d / "zatemp_calibration.dd", "COM_BNDPRD ",
                        lambda ln: bool(re.match(r"^'[^']+'\.\d+\.'[^']+'\.ANNUAL\.LO\s", ln)))
    # C3
    pairs = {tuple(l.split(",")) for l in DH_FLOORS.read_text().split()[1:]}
    n3 = write_filtered(s / "uc_rsd-com.dd", d / "uc_rsd-com.dd", "SET UC_R_EACH",
                        lambda ln: tuple(x for x in ln.strip().strip("'").split("'.'")) in pairs)
    # C4, after the other DD files (and after zz_ucdummy_cost.dd)
    rows = chp_efficiencies(data)
    lines = ["$ONEMPTY", "$ONEPS", "$ONWARNING", "",
             "* Corrections of the published data (see scripts/make_corrected_case.py)",
             "* C4: JRC-IDEES-2015 electrical efficiency for the base.dd vintages of the existing CHP plants",
             "PARAMETER", "", "ACT_EFF ' '/"]
    lines += [f"'{r}'.{v}.'{prc}'.'ACT'.ANNUAL {e!r}" for r, v, prc, e in rows]
    lines += ["/;", ""]
    (d / "zz_corrections.dd").write_text("\n".join(lines))
    run = next(d.glob("*.run"))
    text = run.open(newline="").read()
    nl = "\r\n" if "\r\n" in text else "\n"
    at = re.search(r"^\$BATINCLUDE\s+zz_ucdummy_cost\.dd[^\n]*\n", text, flags=re.M | re.I).end()
    with run.open("w", newline="") as f:
        f.write(text[:at] + "$BATINCLUDE zz_corrections.dd" + nl + text[at:])
    c5 = relax_ucs(d, Path(relax)) if relax else ""
    c67 = dummy_fix(d, data, resid, dummy_cost, demand) if resid or dummy_cost or demand else ""
    print(f"C2: {n2} COM_BNDPRD LO lines dropped; C3: {n3} UC_R_EACH entries dropped ({len(pairs)} listed); "
          f"C4: {len(rows)} ACT_EFF vintages replaced" + c5 + c67)


if __name__ == "__main__":
    a = sys.argv[1:]
    opt = lambda k: a[a.index(k) + 1] if k in a else ""
    main(*a[:3], relax=opt("--relax"), resid=opt("--resid"), dummy_cost=float(opt("--dummy-cost") or 0),
         demand=opt("--demand"))
