# JRC_BAU_v5: what the solution leans on

Objective 37,864,661; discounted cost of the dummies: IMPNRGZ 96,317, IMPMATZ 28,199, IMPDEMZ 52,965, IMPDUCZ 115,554

## Dummy imports

| process   | commodity         |   total | regions     |   periods |
|:----------|:------------------|--------:|:------------|----------:|
| IMPMATZ   | MISBFS            |    11.5 | BE..SK (24) |      2019 |
| IMPNRGZ   | INMHTH            |     8.0 | BE..RO (9)  |      2019 |
| IMPDEMZ   | IPL               |     5.7 | CH..SI (6)  |      2019 |
| IMPDEMZ   | IPH               |     5.4 | BE..SK (9)  |      2019 |
| IMPNRGZ   | ELCLOW            |     5.1 | IS          |      2019 |
| IMPNRGZ   | NR_ES-SS-SPHEAT   |     3.5 | BE..RO (5)  |      2019 |
| IMPNRGZ   | IOIPRC            |     3.0 | DE..SK (5)  |      2019 |
| IMPNRGZ   | NR_ES-HR-COOK     |     2.6 | CH..RO (6)  |      2019 |
| IMPNRGZ   | NR_ES-HR-SPHEAT   |     2.5 | CH..RO (6)  |      2019 |
| IMPNRGZ   | NR_ES-SL-SPHEAT   |     2.3 | BE..RO (5)  |      2019 |
| IMPMATZ   | MPPPUP            |     2.3 | AT..SK (5)  |      2019 |
| IMPNRGZ   | NR_ES-HO-SPHEAT   |     1.9 | BE..RO (5)  |      2019 |
| IMPNRGZ   | R_ES-DH-WATHEAT   |     1.8 | CY,EL,HR,IS |      2019 |
| IMPNRGZ   | R_ES-DH-70-SPHEAT |     1.7 | CY,HR       |      2019 |
| IMPNRGZ   | R_ES-DH-SPHEAT    |     1.7 | CY,HR       |      2019 |
| IMPNRGZ   | R_ES-FL-SPHEAT    |     1.5 | CY,HR       |      2019 |
| IMPNRGZ   | NR_ES-SR-SPHEAT   |     1.5 | BE..RO (6)  |      2019 |
| IMPNRGZ   | NR_ES-OF-COOK     |     1.5 | BE..RO (6)  |      2019 |
| IMPNRGZ   | NR_ES-OF-SPHEAT   |     1.4 | BE,CH,HR,IS |      2019 |
| IMPNRGZ   | R_ES-FL-COOK      |     1.4 | CY..SK (8)  |      2019 |
| IMPNRGZ   | R_ES-SD-SPHEAT    |     1.4 | CY,HR       |      2019 |
| IMPMATZ   | MISRIR            |     0.9 | IT          |      2019 |
| IMPNRGZ   | R_ES-SD-WATHEAT   |     0.9 | CY,EL,HR,IS |      2019 |
| IMPNRGZ   | INDCOG            |     0.9 | RO          |      2019 |
| IMPNRGZ   | NR_ES-SL-COOK     |     0.8 | BE..RO (6)  |      2019 |

## UC slack (IMPDUCZ)

| uc                            | side   |   total | regions     | periods             |
|:------------------------------|:-------|--------:|:------------|:--------------------|
| TUC_LO_IOIPRC-INDGA           | +      |     9.8 | ES..SE (6)  | 2019                |
| TUC_LO_ICHPRC-INDEL           | +      |     9.0 | AT..SK (9)  | 2019                |
| UC_INTERCONN_INV_MS_15PCT     | +      |     7.5 | IE          | 2030..2060 (6)      |
| AU_NUC_CAPLIFEEXT             | -      |     3.8 | BG..SK (5)  | 2019..2060 (9)      |
| UC_NONDECRWINONCAP            | -      |     3.1 | AT..SE (16) | 2019                |
| TUC_MINSHAREOFCENELCININDELC  | +      |     2.6 | CH,LT       | 2019,2020,2023      |
| TUC_UP_IOIHET-INDCO           | -      |     2.5 | EL,HR,SK    | 2019                |
| TUC_LO_INMPRC-INDGA           | +      |     1.8 | DE..SK (8)  | 2019                |
| TUC_LO_ICHPRC-INDGA           | +      |     1.7 | BG..SI (7)  | 2019                |
| TUC_LO_IOIPRC-INDEL           | +      |     1.3 | NL,NO       | 2019                |
| TUC_ISTRUC_PUP-CHE            | +      |     1.3 | BE,PT,SE,SI | 2019                |
| AU_ELC_WONCAP_H               | -      |     1.2 | BE..LU (7)  | 2020,2023,2025,2030 |
| S_ICHM                        | -      |     0.9 | FI          | 2019                |
| AU_ELC_WONCAP_M               | -      |     0.9 | BE..HR (5)  | 2020                |
| TUC_TRA_CAR-LPG               | -      |     0.8 | UK          | 2019                |
| UC_VARU_CAP_EEPP_COAL_TH      | +      |     0.6 | HR          | 2019                |
| TUC_LO_INMPRC-INDEL           | +      |     0.5 | DK,NO       | 2019                |
| UC_VARI_UTILISATION_BASE      | +      |     0.4 | CY          | 2019                |
| UC_VARU_CAP_EEPP_NATGAS_CCGT  | +      |     0.4 | LU          | 2019                |
| TUC_UP_INMHET-INDCO           | -      |     0.4 | NL          | 2019                |
| UC_VARU_ACT_EEPP_HFO_TH       | +      |     0.4 | HR          | 2019                |
| TUC_ISTRUC_ALU-HHE            | +      |     0.3 | BG,CH,NL,PL | 2020..2060 (5)      |
| TUC_TRA_BUS-LPG               | -      |     0.3 | UK          | 2019                |
| S_INMM                        | -      |     0.2 | FI          | 2019                |
| UC_TRABATCHGSTN_LNKTO_EVS_PIH | -      |     0.2 | BE..SI (7)  | 2020                |

## New capacity in the first period (2019)

| prefix     |   processes |   capacity | regions     |
|:-----------|------------:|-----------:|:------------|
| TB_ELCHIG  |          41 |      100.1 | BG..UK (24) |
| TU_GASNAT  |          14 |    3,606.4 | AT..UK (21) |
| ELE_VAR    |           6 |      513.4 | AT..UK (31) |
| LOWAF_EEPP |           6 |      326.6 | AT..UK (27) |
| NRBLDG-SHO |           2 |        2.2 | BE          |
| EVTRANS_H- |           2 |       34.3 | EE..SI (11) |
| AGRGAS00   |           1 |       64.9 | AT..UK (17) |
| COMBIO00   |           1 |       53.6 | AT..UK (23) |
| COMCOA00   |           1 |       61.5 | BG..UK (15) |
| COMSOL00   |           1 |       15.6 | AT..SK (20) |
| COMOIL00   |           1 |      159.8 | BE..UK (6)  |
| CRUSHING   |           1 |    7,904.9 | AT..UK (17) |
| ELCGAS00   |           1 |       98.0 | BE..PT (9)  |
| COMHTH00   |           1 |        0.8 | BE..UK (19) |
| COMLPG00   |           1 |      545.8 | AT..SK (26) |
| COMGAS00   |           1 |        0.2 | MT,NO       |
| COMGEO00   |           1 |       23.4 | AT..UK (17) |
| IISFINPRO0 |           1 |       36.6 | AT..UK (24) |
| EVTRANS_M- |           1 |       51.8 | CH..SI (9)  |
| ELCSOLCUR  |           1 |       66.2 | AT..UK (31) |
| ELE_CONS   |           1 |      598.3 | AT..UK (31) |
| NGASTOR-SI |           1 |        0.1 | SI          |
| INDGAS00   |           1 |       11.4 | AT..SK (18) |
| NGASTOR-CH |           1 |       23.9 | CH          |
| NGASTOR-LU |           1 |        1.7 | LU          |

## Energy produced and not used in 2019

| commodity       |   total | regions     |
|:----------------|--------:|:------------|
| NEU             | 4,043.8 | AT..UK (29) |
| IOI             | 3,509.7 | AT..UK (31) |
| ICH             | 1,824.4 | AT..UK (27) |
| AGR_AGR_FOR_FIS | 1,157.6 | AT..UK (30) |
| GASNAT          |   932.1 | NO          |
| ELCGAS          |   656.2 | NO          |
| INM             |   598.2 | AT..UK (29) |
| AGRGAS          |   559.6 | NO          |
| COACOK          |   377.3 | CZ..UK (10) |
| INF             |   333.6 | AT..UK (22) |
| AGRHET          |   319.9 | BE..UK (12) |
| INDBLQ          |   210.5 | DE..UK (12) |
| GASBFG          |   191.4 | BE..UK (13) |
| SUPCOA          |   173.1 | CZ..UK (9)  |
| COABRO          |   116.7 | BE..SE (9)  |
| COALIG          |    92.4 | BE..PT (7)  |
| RSDCOA          |    65.4 | CH,HR,LU    |
| GASCOG          |    46.1 | BE..UK (10) |
| INDHH2          |    13.8 | DE          |
| ELCCOL          |    13.6 | HR,SE       |
| SUPGAS          |     9.0 | NO          |
| COMHET          |     2.2 | IS          |
