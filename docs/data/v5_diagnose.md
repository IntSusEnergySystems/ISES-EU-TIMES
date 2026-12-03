# JRC_BAU_v5: what the solution leans on

Objective 38,050,102; discounted cost of the dummies: IMPNRGZ 410,826, IMPMATZ 6,877, IMPDEMZ 13,740, IMPDUCZ 64,261

## Dummy imports

| process   | commodity           |   total | regions     |   periods |
|:----------|:--------------------|--------:|:------------|----------:|
| IMPNRGZ   | R_ES-SD-WATHEAT     |    45.9 | CY..UK (11) |      2019 |
| IMPNRGZ   | R_ES-DH-WATHEAT     |    24.2 | CY..UK (11) |      2019 |
| IMPNRGZ   | R_ES-SD-COOK        |    22.7 | BG..UK (18) |      2019 |
| IMPNRGZ   | R_ES-FL-COOK        |    22.2 | BG..UK (18) |      2019 |
| IMPNRGZ   | R_ES-DH-COOK        |    16.5 | BG..UK (18) |      2019 |
| IMPNRGZ   | R_ES-FL-WATHEAT     |    13.5 | CY..UK (10) |      2019 |
| IMPNRGZ   | R_ES-FL-SPHEAT      |    12.2 | CY..SE (5)  |      2019 |
| IMPNRGZ   | R_ES-DH-SPHEAT      |    10.8 | CY..SE (5)  |      2019 |
| IMPNRGZ   | R_ES-DH-70-SPHEAT   |     9.2 | CY,HR,PT,SE |      2019 |
| IMPNRGZ   | R_ES-SD-SPHEAT      |     9.1 | CY,HR,PT,SE |      2019 |
| IMPNRGZ   | R_ES-SD-SPHEAT-I    |     6.0 | FI,MT,NO    |      2019 |
| IMPNRGZ   | R_ES-DH-70-SPHEAT-I |     5.4 | FI,MT,NO    |      2019 |
| IMPNRGZ   | R_ES-FL-SPHEAT-I    |     3.9 | FI,MT       |      2019 |
| IMPNRGZ   | NR_ES-SL-SPHEAT     |     3.3 | CH,HR,RO    |      2019 |
| IMPNRGZ   | R_ES-DH-SPHEAT-I    |     3.3 | FI,MT       |      2019 |
| IMPNRGZ   | NR_ES-SS-SPHEAT     |     2.9 | CH,HR,RO    |      2019 |
| IMPNRGZ   | NR_ES-HR-SPHEAT     |     2.5 | CH,HR,RO    |      2019 |
| IMPNRGZ   | NR_ES-HR-COOK       |     2.4 | CH,CY,HR,RO |      2019 |
| IMPMATZ   | MPPPUP              |     2.4 | AT..SK (6)  |      2019 |
| IMPDEMZ   | IPH                 |     2.1 | BE..NO (5)  |      2019 |
| IMPNRGZ   | NR_ES-HO-SPHEAT     |     1.8 | CH,HR,RO    |      2019 |
| IMPNRGZ   | NR_ES-OF-COOK       |     1.3 | CH,CY,HR,RO |      2019 |
| IMPNRGZ   | NR_ES-SR-SPHEAT     |     1.0 | CH,HR       |      2019 |
| IMPNRGZ   | INDCOG              |     0.9 | RO          |      2019 |
| IMPMATZ   | MISRIR              |     0.8 | IT          |      2019 |

## UC slack (IMPDUCZ)

| uc                            | side   |   total | regions     | periods             |
|:------------------------------|:-------|--------:|:------------|:--------------------|
| UC_INTERCONN_INV_MS_15PCT     | +      |     7.6 | IE          | 2030..2060 (6)      |
| AU_NUC_CAPLIFEEXT             | -      |     3.8 | BG..SK (5)  | 2019..2060 (9)      |
| UC_NONDECRWINONCAP            | -      |     3.1 | AT..SE (16) | 2019                |
| TUC_MINSHAREOFCENELCININDELC  | +      |     2.5 | CH,LT       | 2019,2020,2023      |
| AU_ELC_WONCAP_H               | -      |     1.2 | BE..LU (7)  | 2020,2023,2025,2030 |
| S_ICHM                        | -      |     0.9 | FI          | 2019                |
| AU_ELC_WONCAP_M               | -      |     0.9 | BE..HR (5)  | 2020                |
| TUC_TRA_CAR-LPG               | -      |     0.8 | UK          | 2019                |
| UC_VARU_CAP_EEPP_COAL_TH      | +      |     0.6 | HR          | 2019                |
| UC_VARI_UTILISATION_BASE      | +      |     0.5 | CY          | 2019                |
| UC_VARU_CAP_EEPP_NATGAS_CCGT  | +      |     0.4 | LU          | 2019                |
| UC_VARU_ACT_EEPP_HFO_TH       | +      |     0.4 | HR          | 2019                |
| TUC_ISTRUC_ALU-HHE            | +      |     0.3 | BG,CH,PL    | 2020,2030,2045,2050 |
| TUC_TRA_BUS-LPG               | -      |     0.3 | UK          | 2019                |
| UC_TRABATCHGSTN_LNKTO_EVS_PIH | -      |     0.2 | BE..SI (7)  | 2020                |
| S_INMM                        | -      |     0.2 | FI          | 2019                |
| TUC_TRA_LCV-LPG               | -      |     0.1 | UK          | 2019                |
| UC_VARU_CAP_EEPP_HFO_TH       | +      |     0.1 | FI          | 2019                |
| TUC_ISTRUC_PUP-MEC            | +      |     0.1 | CH          | 2019                |
| TUC_TRA_CAR_SMA               | +      |     0.1 | MT,RO       | 2019                |
| UC_VARU_CAP_EEPP_NATGAS_OCGT  | +      |     0.1 | LU          | 2019                |
| UC_NONDECRSOLCAP              | -      |     0.0 | AT..NL (6)  | 2019                |
| TUC_ISTRUC_PUP-CHE            | +      |     0.0 | BE          | 2019                |
| TUC_TRA_CAR-CNG               | -      |     0.0 | CH          | 2019                |
| TUC_TRA_BUS-CNG               | -      |     0.0 | CH          | 2019                |

## New capacity in the first period (2019)

| prefix     |   processes |   capacity | regions     |
|:-----------|------------:|-----------:|:------------|
| TB_ELCHIG  |          41 |      100.1 | BG..UK (24) |
| TU_GASNAT  |          13 |    3,355.9 | AT..UK (21) |
| ELE_VAR    |           6 |      517.8 | AT..UK (31) |
| LOWAF_EEPP |           6 |      330.4 | AT..UK (27) |
| EVTRANS_H- |           2 |       50.4 | BG..UK (15) |
| COMGEO00   |           1 |       23.4 | AT..UK (17) |
| COMHTH00   |           1 |        0.7 | BE..UK (19) |
| COMLPG00   |           1 |      519.7 | AT..SK (26) |
| AGRGAS00   |           1 |       56.4 | AT..UK (17) |
| BRF1_TRANS |           1 |       39.4 | LT          |
| COMBIO00   |           1 |       53.2 | AT..UK (23) |
| COMCOA00   |           1 |       61.6 | BG..UK (15) |
| COMGAS00   |           1 |        0.2 | MT,NO       |
| ELCSOLCUR  |           1 |       65.7 | AT..UK (31) |
| ELCGAS00   |           1 |       78.6 | BE..NO (8)  |
| CRUSHING   |           1 |    7,909.6 | AT..UK (16) |
| COMSOL00   |           1 |       15.6 | AT..SK (20) |
| COMOIL00   |           1 |      163.1 | BE..SK (6)  |
| IISFINPRO0 |           1 |       37.4 | AT..UK (24) |
| EVTRANS_M- |           1 |       64.6 | CH..UK (12) |
| ELE_CONS   |           1 |      631.2 | AT..UK (31) |
| NGASTOR-CH |           1 |       23.9 | CH          |
| INDGAS00   |           1 |        9.5 | AT..SI (15) |
| NGASTOR-LU |           1 |        1.8 | LU          |
| NGASTOR-SI |           1 |        0.5 | SI          |

## Energy produced and not used in 2019

| commodity       |   total | regions     |
|:----------------|--------:|:------------|
| NEU             | 4,043.8 | AT..UK (29) |
| IOI             | 3,509.7 | AT..UK (31) |
| ICH             | 1,824.4 | AT..UK (27) |
| AGR_AGR_FOR_FIS | 1,157.6 | AT..UK (30) |
| ELCGAS          |   875.4 | NO          |
| AGRGAS          |   815.2 | NO          |
| GASNAT          |   634.7 | NO          |
| INM             |   598.2 | AT..UK (29) |
| COACOK          |   363.7 | CZ..UK (10) |
| INF             |   333.6 | AT..UK (22) |
| AGRHET          |   319.6 | AT..UK (14) |
| SUPCOA          |   189.5 | CZ..UK (9)  |
| GASBFG          |   179.1 | BE..UK (13) |
| COABRO          |   102.3 | BE..SE (8)  |
| COALIG          |    86.3 | BE..PT (6)  |
| RSDCOA          |    64.9 | CH,HR,LU    |
| GASCOG          |    41.1 | BE..UK (10) |
| SUPGAS          |    26.6 | NO          |
| INDBLQ          |    24.8 | EL,FR,HU,RO |
| INDHH2          |    13.8 | DE          |
| ELCCOL          |     5.5 | HR,SE       |
| COMHET          |     1.0 | IS          |
