# JRC_BAU_v5: what the solution leans on

Objective 38,400,113; discounted cost of the dummies: IMPNRGZ 204,464, IMPMATZ 4,892, IMPDEMZ 46,777, IMPDUCZ 213,824

## Dummy imports

| process   | commodity         |   total | regions     | periods        |
|:----------|:------------------|--------:|:------------|:---------------|
| IMPNRGZ   | R_ES-FL-SPHEAT    |    10.3 | EE..PT (5)  | 2019..2060 (7) |
| IMPNRGZ   | R_ES-FL-SPCOOL    |     9.0 | AT..UK (26) | 2019           |
| IMPNRGZ   | R_ES-SD-SPHEAT    |     8.6 | EE..PT (6)  | 2019..2060 (7) |
| IMPNRGZ   | R_ES-DH-70-SPHEAT |     6.8 | EE..PT (5)  | 2019..2060 (7) |
| IMPDEMZ   | IPL               |     5.1 | CH,HR,NO,SE | 2019           |
| IMPNRGZ   | NR_ES-SS-SPHEAT   |     4.1 | BE..SK (18) | 2019           |
| IMPNRGZ   | NR_ES-OF-SPHEAT   |     3.6 | BE..SK (11) | 2019           |
| IMPNRGZ   | NR_ES-SL-SPHEAT   |     3.1 | BE..SK (11) | 2019           |
| IMPDEMZ   | IPH               |     2.6 | CH,CY,HR,NO | 2019           |
| IMPNRGZ   | BIOSLU            |     2.4 | HR          | 2019           |
| IMPNRGZ   | R_ES-FL-COOK      |     2.4 | CH..SK (10) | 2019           |
| IMPNRGZ   | BIOMUN            |     2.3 | HR          | 2019           |
| IMPNRGZ   | NR_ES-HR-SPHEAT   |     2.3 | CH..SK (12) | 2019           |
| IMPNRGZ   | NR_ES-HR-COOK     |     2.2 | CH..RO (5)  | 2019           |
| IMPNRGZ   | NR_ES-HO-SPHEAT   |     2.0 | BE..SK (11) | 2019           |
| IMPNRGZ   | R_ES-DH-SPHEAT    |     1.9 | HR,LT,PT    | 2019,2030,2035 |
| IMPDEMZ   | IIS               |     1.9 | CH,HR,NO    | 2019           |
| IMPMATZ   | MISRIR            |     1.8 | IT          | 2019           |
| IMPNRGZ   | NR_ES-SR-SPHEAT   |     1.4 | BE..SK (12) | 2019           |
| IMPNRGZ   | NR_ES-OF-COOK     |     1.3 | BE,CH,HR,RO | 2019           |
| IMPNRGZ   | R_ES-DH-COOK      |     1.3 | CH..SK (10) | 2019           |
| IMPNRGZ   | BIOGAS            |     1.2 | HR          | 2019           |
| IMPNRGZ   | R_ES-SD-COOK      |     1.1 | CH..SK (10) | 2019           |
| IMPNRGZ   | INDCOG            |     0.9 | RO          | 2019           |
| IMPNRGZ   | R_ES-DH-WATHEAT   |     0.9 | CH..HR (5)  | 2019           |

## UC slack (IMPDUCZ)

| uc                        | side   |   total | regions     | periods             |
|:--------------------------|:-------|--------:|:------------|:--------------------|
| RCUC-LO_C_ES-SH-OF_HET    | +      |    11.2 | AT..SI (12) | 2019..2060 (10)     |
| RCUC-LO_C_ES-SH-SL_HET    | +      |     8.0 | AT..SI (12) | 2019..2060 (10)     |
| UC_INTERCONN_INV_MS_15PCT | +      |     7.5 | IE          | 2030..2060 (6)      |
| RCUC-LO_C_ES-SH-HO_HET    | +      |     5.0 | AT..SI (12) | 2019..2060 (10)     |
| RCUC-LO_C_ES-SH-SS_HET    | +      |     4.8 | AT..SI (12) | 2019..2060 (10)     |
| RCUC-LO_C_ES-SH-SR_HET    | +      |     3.9 | AT..SI (12) | 2019..2060 (10)     |
| AU_NUC_CAPLIFEEXT         | -      |     3.8 | BG..SK (5)  | 2019..2060 (9)      |
| RCUC-LO_C_ES-SH-HR_HET    | +      |     3.2 | AT..SI (13) | 2019..2060 (10)     |
| UC_NONDECRWINONCAP        | -      |     3.1 | AT..SE (16) | 2019                |
| RCUC-LO_R_ES-CK-FL_ELC    | +      |     1.6 | FI..SK (8)  | 2019                |
| RCUC-LO_C_ES-SH-OF_ELC    | +      |     1.4 | BE..SK (9)  | 2019                |
| RCUC-LO_R_ES-SH-SD_ELC    | +      |     1.4 | FI..SK (5)  | 2019                |
| RCUC-LO_R_ES-SH-FL_ELC    | +      |     1.4 | FI..SK (6)  | 2019                |
| RCUC-LO_R_ES-SH-DH_ELC    | +      |     1.3 | FI..SK (6)  | 2019                |
| RCUC-LO_R_ES-SH-DH-70_ELC | +      |     1.3 | FI..SK (6)  | 2019                |
| RCUC-LO_C_ES-SH-SL_ELC    | +      |     1.3 | BE..SK (9)  | 2019                |
| RCUC-LO_R_ES-CK-DH_ELC    | +      |     1.2 | FI..SK (8)  | 2019                |
| RCUC-LO_C_ES-SH-SS_ELC    | +      |     1.2 | BE..SK (15) | 2019                |
| AU_ELC_WONCAP_H           | -      |     1.2 | BE..LU (7)  | 2020,2023,2025,2030 |
| RCUC-LO_R_ES-SH-SD_HET    | +      |     1.1 | IS,PT       | 2019,2023           |
| RCUC-LO_R_ES-SH-DH-70_HET | +      |     1.1 | IS,PT       | 2019,2023           |
| RCUC-LO_C_ES-SH-HR_ELC    | +      |     1.1 | BG..SK (10) | 2019                |
| RCUC-LO_R_ES-SH-DH_HET    | +      |     1.0 | IS,PT       | 2019,2023           |
| RCUC-LO_R_ES-CK-SD_ELC    | +      |     0.9 | FI..SK (8)  | 2019                |
| AU_ELC_WONCAP_M           | -      |     0.9 | BE..HR (5)  | 2020                |

## New capacity in the first period (2019)

| prefix     |   processes |   capacity | regions     |
|:-----------|------------:|-----------:|:------------|
| TB_ELCHIG  |          41 |      100.1 | BG..UK (24) |
| TU_GASNAT  |          14 |    2,778.5 | AT..UK (21) |
| ELE_VAR    |           6 |      531.5 | AT..UK (31) |
| LOWAF_EEPP |           6 |      328.8 | AT..UK (27) |
| NRBLDG-SHO |           2 |        2.2 | BE          |
| EVTRANS_H- |           2 |       39.7 | BG..SI (13) |
| ICLADVPRO0 |           2 |        0.1 | FI,HU,PL,SE |
| AGRGAS00   |           1 |       32.3 | AT..UK (17) |
| COMOIL00   |           1 |      160.7 | AT..SK (7)  |
| COMLPG00   |           1 |      504.1 | AT..SK (26) |
| COMSOL00   |           1 |       15.5 | AT..SK (20) |
| ELCGAS00   |           1 |       56.7 | FI..NO (6)  |
| COMGEO00   |           1 |       16.4 | AT..UK (17) |
| COMHTH00   |           1 |        0.7 | BE..UK (17) |
| COMCOA00   |           1 |       61.5 | BG..UK (15) |
| COMBIO00   |           1 |       65.8 | AT..UK (20) |
| IALFINPRO0 |           1 |        0.2 | DE,IS       |
| IALRECYCP0 |           1 |        0.3 | IS..UK (5)  |
| ICHMCHELC0 |           1 |      143.3 | AT..SK (20) |
| IAMSTDPRO1 |           1 |        1.2 | AT..UK (19) |
| ICHPRCCOA0 |           1 |        0.0 | PT          |
| ICHPRCCOK0 |           1 |        0.0 | PL          |
| ICHPRCELC0 |           1 |        0.3 | AT..SK (9)  |
| ICHPRCBIO0 |           1 |        0.5 | DE..SE (7)  |
| ICHPRCGAS0 |           1 |        0.8 | AT..UK (13) |

## Energy produced and not used in 2019

| commodity       |   total | regions     |
|:----------------|--------:|:------------|
| NEU             | 4,043.8 | AT..UK (29) |
| IOI             | 3,509.7 | AT..UK (31) |
| ICH             | 1,824.4 | AT..UK (27) |
| GASNAT          | 1,303.5 | NO          |
| AGR_AGR_FOR_FIS | 1,157.6 | AT..UK (30) |
| ELCGAS          |   725.6 | NO          |
| INM             |   598.2 | AT..UK (29) |
| AGRGAS          |   527.2 | NO          |
| COACOK          |   394.5 | CZ..UK (12) |
| INF             |   333.6 | AT..UK (22) |
| AGRHET          |   259.9 | CY..UK (11) |
| INDBLQ          |   207.4 | AT..UK (16) |
| GASBFG          |   200.2 | BE..UK (12) |
| SUPCOA          |   105.3 | CZ..UK (9)  |
| COABRO          |   102.6 | BE..SE (8)  |
| COALIG          |    83.8 | BE..PT (6)  |
| RSDCOA          |    64.5 | CH,HR,LU,LV |
| GASCOG          |    51.6 | BE..UK (10) |
| RSDGAS          |    25.1 | PL,RO       |
| COMBIO          |     7.9 | DE          |
| SUPGAS          |     7.1 | NO          |
| RSDBIO          |     6.5 | UK          |
| ELCCOL          |     6.0 | HR,SE       |
| COMHET          |     5.3 | IS          |
| SUPRPP          |     3.1 | BE          |
