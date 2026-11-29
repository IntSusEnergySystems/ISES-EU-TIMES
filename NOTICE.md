# Third-party content

This repository's own code and documentation are under the MIT licence (`LICENSE`). The content below is not:
it keeps its own licence.

`model/veda/` and `reference/veda/` are the Veda workbooks of JRC-EU-TIMES converted to CSV (one file per sheet,
`scripts/xlsx2csv.py`, `datapipe/veda/xlsx2csv.py`), from [EU_TIMES_Veda2.0](https://github.com/KanORS-E4SMA/EU_TIMES_Veda2.0)
(the `veda-model` submodule). They are licensed under CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/):

- Derived from JRC-EU-TIMES. Creator: Joint Research Centre of the European Commission. Copyright: © European
  Union, 1995-2019. Licence: CC BY 4.0. Source: https://data.jrc.ec.europa.eu/collection/id-00287
  (Nijs, W. (2019). JRC-EU-TIMES v1.1.1, https://doi.org/10.5281/zenodo.3544900).
- Synchronised and adapted for Veda 2.0 by KanORS-EMR and E4SMA (2022), CC BY 4.0.
- Changes made here: the workbooks converted to CSV, and the changes in this repository's commit history.

The submodules (`xl2times/`, `TIMES-OS/`, `veda-model/`, `TIMES-OS-models/`) keep their own licences. The pipeline's
dataset list `datapipe/pypsa_wal_versions.csv` comes from PyPSA-Eur's `data/versions.csv` (MIT); the datasets it
points to keep the licences of their providers.
