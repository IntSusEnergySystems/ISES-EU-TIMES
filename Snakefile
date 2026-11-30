# The data pipeline of the model (docs/data/plan.md): `snakemake -c4 data` rebuilds data/sources/ from nothing,
# `snakemake -c1 validate` writes docs/data/validate_<scenario>.md for the scenarios of datapipe/config.yaml.
# Each rule calls a module of datapipe/, which can also be run alone (see its docstring).

configfile: "datapipe/config.yaml"

PY = ".venv/bin/python"
EUROSTAT = config["eurostat"]
PYPSA_WAL = config["pypsa_wal"]["datasets"]
WORLDBANK = config["worldbank"]
DESNZ = config["desnz"]
JRC_IDEES = config["jrc_idees"]


rule data:
    input:
        expand("data/sources/eurostat/{ds}.parquet", ds=EUROSTAT),
        expand("data/sources/pypsa-wal/{ds}.json", ds=PYPSA_WAL),
        expand("data/sources/worldbank/{ind}.parquet", ind=WORLDBANK),
        "data/sources/worldbank/cmo_real.parquet",
        expand("data/sources/desnz/{t}.parquet", t=[t.lower().replace(".", "_") for t in DESNZ]),
        expand("data/sources/jrc_idees/{s}.parquet", s=[s.lower() for s in JRC_IDEES]),


rule validate:
    input:
        expand("docs/data/validate_{scenario}.md", scenario=config["validate"]),


rule eurostat:
    output:
        "data/sources/eurostat/{ds}.parquet",
    params:
        args=lambda w: EUROSTAT[w.ds],
    shell:
        "{PY} -m datapipe.eurostat {wildcards.ds} {params.args}"


rule pypsa_wal:
    output:
        "data/sources/pypsa-wal/{ds}.json",
    params:
        version=lambda w: PYPSA_WAL[w.ds],
        root=config["pypsa_wal"]["root"],
    shell:
        "{PY} -m datapipe.pypsa_wal {wildcards.ds} {params.version} --root {params.root}"


rule worldbank:
    output:
        "data/sources/worldbank/{ind}.parquet",
    params:
        years=lambda w: WORLDBANK[w.ind],
    shell:
        "{PY} -m datapipe.worldbank {wildcards.ind} --years {params.years}"


ruleorder: worldbank_cmo > worldbank


rule worldbank_cmo:
    output:
        "data/sources/worldbank/cmo_real.parquet",
    shell:
        "{PY} -m datapipe.worldbank_cmo"


rule desnz:
    output:
        "data/sources/desnz/{t}.parquet",
    params:
        table=lambda w: next(t for t in DESNZ if t.lower().replace(".", "_") == w.t),
    shell:
        "{PY} -m datapipe.desnz {params.table}"


rule jrc_idees:
    input:
        "data/sources/pypsa-wal/jrc_idees.json",
    output:
        "data/sources/jrc_idees/{s}.parquet",
    params:
        sector=lambda w: next(s for s in JRC_IDEES if s.lower() == w.s),
    shell:
        "{PY} -m datapipe.jrc_idees {params.sector}"


rule validate_scenario:
    input:
        "data/sources/eurostat/nrg_bal_c.parquet",
        "data/{scenario}/flows.parquet",
    output:
        md="docs/data/validate_{scenario}.md",
        csv="data/{scenario}/validate.csv",
    shell:
        "{PY} -m datapipe.validate {wildcards.scenario} --out {output.csv} --md {output.md}"
