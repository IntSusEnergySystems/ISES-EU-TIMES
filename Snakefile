# The data pipeline of the model (docs/data/plan.md): `snakemake -c4 data` rebuilds data/sources/ from nothing,
# `snakemake -c1 validate` writes docs/data/validate_<scenario>.md for the scenarios of datapipe/config.yaml.
# Each rule calls a module of datapipe/, which can also be run alone (see its docstring).

configfile: "datapipe/config.yaml"

PY = ".venv/bin/python"
EUROSTAT = config["eurostat"]
PYPSA_WAL = config["pypsa_wal"]["datasets"]


rule data:
    input:
        expand("data/sources/eurostat/{ds}.parquet", ds=EUROSTAT),
        expand("data/sources/pypsa-wal/{ds}.json", ds=PYPSA_WAL),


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


rule validate_scenario:
    input:
        "data/sources/eurostat/nrg_bal_c.parquet",
        "data/{scenario}/flows.parquet",
    output:
        md="docs/data/validate_{scenario}.md",
        csv="data/{scenario}/validate.csv",
    shell:
        "{PY} -m datapipe.validate {wildcards.scenario} --out {output.csv} --md {output.md}"
