# JRC_BAU_v5: what the solution leans on

Objective 39,254,969; discounted cost of the dummies: IMPNRGZ 576,600, IMPMATZ 7,051, IMPDEMZ 167,152, IMPDUCZ 274,566

## Dummy imports

| process   | commodity           |   total | regions     | periods             |
|:----------|:--------------------|--------:|:------------|:--------------------|
| IMPNRGZ   | RENGEO              |    43.3 | AT,FR,HU,IS | 2019,2020,2023      |
| IMPNRGZ   | ELCGEO              |    29.4 | AT,FR,HU,IS | 2019,2020,2023      |
| IMPDEMZ   | TBUNK               |    12.5 | MT          | 2019,2020,2023,2025 |
| IMPNRGZ   | R_ES-FL-SPHEAT      |    11.0 | EE..SK (6)  | 2019..2060 (7)      |
| IMPNRGZ   | NR_ES-OF-SPHEAT     |    10.8 | AT..SK (19) | 2019                |
| IMPDEMZ   | TLCV                |     9.5 | BE..SK (12) | 2019                |
| IMPNRGZ   | R_ES-SD-SPHEAT      |     9.3 | EE..SK (7)  | 2019..2060 (7)      |
| IMPNRGZ   | R_ES-SD-SPHEAT-I    |     9.2 | CY..SE (5)  | 2019,2030           |
| IMPNRGZ   | R_ES-FL-SPCOOL      |     9.0 | AT..UK (26) | 2019                |
| IMPNRGZ   | AGRGEO              |     8.4 | AT..NL (5)  | 2019,2020,2023      |
| IMPNRGZ   | R_ES-DH-70-SPHEAT   |     8.1 | CY..SK (8)  | 2019..2060 (7)      |
| IMPNRGZ   | R_ES-DH-SPHEAT      |     6.0 | CY..SK (7)  | 2019,2030,2035,2050 |
| IMPNRGZ   | NR_ES-SS-SPHEAT     |     5.5 | AT..SK (24) | 2019                |
| IMPNRGZ   | R_ES-FL-COOK        |     5.1 | CH..SK (14) | 2019                |
| IMPNRGZ   | NR_ES-SL-SPHEAT     |     4.5 | AT..SK (19) | 2019                |
| IMPNRGZ   | NR_ES-HR-SPHEAT     |     4.4 | AT..SK (19) | 2019                |
| IMPNRGZ   | R_ES-DH-WATHEAT     |     4.3 | CH..SK (10) | 2019                |
| IMPNRGZ   | NR_ES-HO-SPHEAT     |     4.2 | AT..SK (19) | 2019                |
| IMPNRGZ   | BIOSLU              |     4.0 | HR          | 2019                |
| IMPNRGZ   | BIOMUN              |     3.7 | HR          | 2019                |
| IMPNRGZ   | R_ES-DH-70-SPHEAT-I |     3.5 | FI,IS,MT    | 2019,2030           |
| IMPNRGZ   | R_ES-DH-SPHEAT-I    |     3.5 | FI,IS,MT    | 2019,2030           |
| IMPNRGZ   | R_ES-FL-SPHEAT-I    |     3.3 | CY,FI,IS,MT | 2019                |
| IMPNRGZ   | R_ES-DH-COOK        |     3.1 | CH..SK (14) | 2019                |
| IMPNRGZ   | NR_ES-SR-SPHEAT     |     3.1 | AT..SK (19) | 2019                |

## UC slack (IMPDUCZ)

| uc                            | side   |   total | regions     | periods             |
|:------------------------------|:-------|--------:|:------------|:--------------------|
| TUC_TRA_CAR-GSL               | +      |    50.7 | CH..UK (5)  | 2019,2020           |
| RCUC-LO_C_ES-SH-OF_HET        | +      |     9.9 | BE..SK (13) | 2019..2060 (10)     |
| UC_INTERCONN_INV_MS_15PCT     | +      |     7.5 | IE          | 2030..2060 (6)      |
| RCUC-LO_C_ES-SH-SL_HET        | +      |     6.7 | BE..SK (13) | 2019..2060 (10)     |
| RCUC-LO_C_ES-SH-HO_HET        | +      |     4.9 | BE..SK (13) | 2019..2060 (10)     |
| RCUC-LO_C_ES-SH-SS_HET        | +      |     4.9 | BG..SK (11) | 2019..2060 (10)     |
| RCUC-LO_C_ES-SH-SR_HET        | +      |     3.6 | BG..SK (13) | 2019..2060 (10)     |
| AU_NUC_CAPLIFEEXT             | -      |     3.5 | BG..SK (5)  | 2019..2060 (9)      |
| UC_NONDECRWINONCAP            | -      |     3.1 | AT..SE (16) | 2019                |
| RCUC-LO_C_ES-SH-HR_HET        | +      |     2.4 | BG..SK (13) | 2019..2060 (10)     |
| RCUC-LO_R_ES-CK-FL_ELC        | +      |     1.6 | FI..SK (8)  | 2019                |
| RCUC-LO_C_ES-SH-OF_ELC        | +      |     1.4 | BE..SK (9)  | 2019                |
| RCUC-LO_C_ES-SH-SL_ELC        | +      |     1.3 | BE..SK (9)  | 2019                |
| RCUC-LO_R_ES-CK-DH_ELC        | +      |     1.2 | FI..SK (8)  | 2019                |
| RCUC-LO_C_ES-SH-SS_ELC        | +      |     1.2 | BE..SK (15) | 2019                |
| AU_ELC_WONCAP_H               | -      |     1.2 | BE..LU (7)  | 2020,2023,2025,2030 |
| RCUC-LO_C_ES-SH-HR_ELC        | +      |     1.1 | BG..SK (10) | 2019                |
| RCUC-LO_R_ES-CK-SD_ELC        | +      |     0.9 | FI..SK (8)  | 2019                |
| UC_TRABATCHGSTN_LNKTO_EVS_PIH | -      |     0.9 | BE..SI (12) | 2020                |
| AU_ELC_WONCAP_M               | -      |     0.9 | BE..HR (5)  | 2020                |
| TUC_TRA_CAR-LPG               | -      |     0.8 | UK          | 2019                |
| RCUC-LO_C_ES-SH-SR_ELC        | +      |     0.7 | BG..SK (8)  | 2019                |
| RCUC-LO_C_ES-SH-HO_ELC        | +      |     0.6 | BE..SK (9)  | 2019                |
| UC_VARU_CAP_EEPP_COAL_TH      | +      |     0.6 | HR          | 2019                |
| RCUC-LO_R_ES-WH-DH_ELC        | +      |     0.5 | CY..SK (6)  | 2019                |

## New capacity in the first period (2019)

| prefix     |   processes |   capacity | regions     |
|:-----------|------------:|-----------:|:------------|
| TB_ELCHIG  |          41 |      100.1 | BG..UK (24) |
| TU_GASNAT  |          13 |    5,646.2 | AT..UK (19) |
| LOWAF_EEPP |           6 |      285.3 | AT..UK (27) |
| ELE_VAR    |           6 |      516.2 | AT..UK (31) |
| EVTRANS_H- |           2 |       43.1 | AT..SI (16) |
| NRBLDG-SHO |           2 |        2.2 | BE          |
| ICLADVPRO0 |           2 |        0.1 | FI,PL,SE    |
| BRF1_ETHAM |           1 |       53.7 | BG          |
| COMCOA00   |           1 |       78.7 | BG..UK (15) |
| COMHTH00   |           1 |        0.8 | BE..UK (12) |
| COMGEO00   |           1 |       16.4 | AT..UK (17) |
| COMGAS00   |           1 |        0.1 | NO          |
| COMLPG00   |           1 |      675.8 | AT..SK (25) |
| ELCGAS00   |           1 |      142.4 | AT..UK (22) |
| COMSOL00   |           1 |       15.4 | AT..SK (20) |
| ELE_CONS   |           1 |      626.6 | AT..UK (31) |
| COMOIL00   |           1 |      186.3 | BE..SK (6)  |
| EVTRANS_M- |           1 |       61.9 | BG..SI (15) |
| IALFINPRO0 |           1 |        0.9 | IS,NO       |
| IALHAHEPF0 |           1 |        0.0 | EL          |
| IALRECYCP0 |           1 |        0.1 | NL,NO,PL,UK |
| IALRECYCP1 |           1 |        0.0 | IS          |
| IAMSTDPRO1 |           1 |        1.2 | AT..UK (19) |
| ICHMCHELC0 |           1 |      168.0 | AT..SK (21) |
| ELCSOLCUR  |           1 |       72.5 | AT..UK (31) |

## Energy produced and not used in 2019

| commodity       |   total | regions     |
|:----------------|--------:|:------------|
| NEU             | 4,043.8 | AT..UK (29) |
| IOI             | 3,509.7 | AT..UK (31) |
| ICH             | 1,824.4 | AT..UK (27) |
| AGR_AGR_FOR_FIS | 1,157.6 | AT..UK (30) |
| INM             |   598.2 | AT..UK (29) |
| ELCGAS          |   506.4 | NO          |
| GASNAT          |   483.1 | NO          |
| AGRGAS          |   426.6 | NO          |
| COACOK          |   407.7 | BE..UK (13) |
| AGRHET          |   383.7 | BG..UK (14) |
| INF             |   333.6 | AT..UK (22) |
| INDBLQ          |   289.1 | AT..UK (17) |
| COABRO          |   201.4 | AT..PT (9)  |
| GASBFG          |   197.1 | BE..UK (12) |
| COALIG          |   150.7 | BE..PT (6)  |
| RSDCOA          |   147.7 | BE,CH,HR,LU |
| SUPCOA          |   125.7 | CZ..UK (9)  |
| GASCOG          |    72.3 | BE..UK (12) |
| ELCCOL          |    55.2 | AT,HR,IT    |
| COMBIO          |    23.3 | DE          |
| RSDGAS          |    16.4 | CZ,DE,DK,RO |
| RSDBIO          |    12.0 | UK          |
| SUPGAS          |     7.3 | NO          |
| COMHET          |     6.1 | IS          |
| COMCOA          |     5.7 | DE          |
