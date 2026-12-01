# JRC_BAU_v5: what the solution leans on

Objective 39,717,714; discounted cost of the dummies: IMPNRGZ 603,862, IMPMATZ 10,829, IMPDEMZ 179,599, IMPDUCZ 643,888

## Dummy imports

| process   | commodity           |   total | regions     | periods             |
|:----------|:--------------------|--------:|:------------|:--------------------|
| IMPNRGZ   | RENGEO              |    43.9 | AT..NL (5)  | 2019,2020,2023      |
| IMPNRGZ   | ELCGEO              |    31.3 | AT,FR,HU,IS | 2019,2020,2023      |
| IMPDEMZ   | TBUNK               |    12.3 | MT          | 2019,2020,2023,2025 |
| IMPNRGZ   | NR_ES-OF-SPHEAT     |    11.4 | AT..SK (20) | 2019                |
| IMPNRGZ   | R_ES-FL-SPHEAT      |    11.2 | EE..SK (6)  | 2019..2060 (7)      |
| IMPNRGZ   | LOWAF_BASE_LOWAF    |    10.8 | CY,HR,SI    | 2019                |
| IMPDEMZ   | TLCV                |     9.6 | BE..SK (12) | 2019                |
| IMPNRGZ   | R_ES-SD-SPHEAT      |     9.2 | EE..SK (7)  | 2019..2060 (7)      |
| IMPNRGZ   | R_ES-FL-SPCOOL      |     9.0 | AT..UK (26) | 2019                |
| IMPNRGZ   | R_ES-DH-70-SPHEAT   |     8.3 | CY..SK (8)  | 2019..2060 (7)      |
| IMPNRGZ   | R_ES-SD-SPHEAT-I    |     8.0 | CY..SE (5)  | 2019,2030           |
| IMPNRGZ   | R_ES-DH-SPHEAT      |     6.2 | CY..SK (7)  | 2019,2030,2035,2050 |
| IMPNRGZ   | AGRGEO              |     6.0 | AT..NL (5)  | 2019,2020,2023      |
| IMPNRGZ   | NR_ES-SL-SPHEAT     |     5.5 | AT..SK (20) | 2019                |
| IMPNRGZ   | NR_ES-SS-SPHEAT     |     5.4 | AT..SK (25) | 2019                |
| IMPNRGZ   | R_ES-FL-COOK        |     5.2 | CH..SK (15) | 2019                |
| IMPNRGZ   | NR_ES-HO-SPHEAT     |     4.7 | AT..SK (20) | 2019                |
| IMPNRGZ   | R_ES-DH-WATHEAT     |     4.3 | CH..SK (11) | 2019                |
| IMPNRGZ   | BIOGAS              |     3.9 | HR          | 2019                |
| IMPDEMZ   | IPL                 |     3.6 | CH,HR,SE,SI | 2019                |
| IMPNRGZ   | R_ES-DH-70-SPHEAT-I |     3.5 | FI,IS,MT    | 2019,2030           |
| IMPNRGZ   | R_ES-DH-SPHEAT-I    |     3.5 | FI,IS,MT    | 2019,2030           |
| IMPNRGZ   | R_ES-FL-SPHEAT-I    |     3.3 | CY,FI,IS,MT | 2019                |
| IMPNRGZ   | NR_ES-SR-SPHEAT     |     3.2 | AT..SK (20) | 2019                |
| IMPNRGZ   | R_ES-DH-COOK        |     3.1 | CH..SK (15) | 2019                |

## UC slack (IMPDUCZ)

| uc                            | side   |   total | regions     | periods             |
|:------------------------------|:-------|--------:|:------------|:--------------------|
| UC_PHS-STG_DISCHLIMIT         | -      |    49.1 | AT..UK (21) | 2019                |
| UCE_BASE-IMP-CALIB-MAX        | -      |    38.2 | RO          | 2019,2020           |
| TUC_TRA_CAR_SMA               | +      |    33.6 | CH..UK (6)  | 2019                |
| UC_AUCOALWITHOUTCCS           | -      |    29.2 | AT..SE (10) | 2019,2020           |
| TUC_TRA_CAR-GSL               | +      |    25.8 | BG..RO (8)  | 2019,2023,2025      |
| AU_ELC_HYPCAP                 | -      |    17.7 | BG..SE (5)  | 2019..2060 (10)     |
| RCUC-LO_C_ES-SH-OF_HET        | +      |    10.3 | BE..SK (13) | 2019..2060 (10)     |
| UC_INTERCONN_INV_MS_15PCT     | +      |     7.5 | IE          | 2030..2060 (6)      |
| UELC_UPSHARE-COALELC          | -      |     7.4 | BG          | 2019                |
| RCUC-LO_C_ES-SH-SL_HET        | +      |     6.5 | BE..SK (13) | 2019..2060 (10)     |
| RCUC-LO_C_ES-SH-HO_HET        | +      |     5.0 | BE..SK (13) | 2019..2060 (10)     |
| RCUC-LO_C_ES-SH-SS_HET        | +      |     4.4 | BG..SK (11) | 2019..2060 (10)     |
| AU_NUC_CAPLIFEEXT             | -      |     3.8 | BG..SK (5)  | 2019..2060 (9)      |
| RCUC-LO_C_ES-SH-SR_HET        | +      |     3.7 | BG..SK (13) | 2019..2060 (10)     |
| UC_NONDECRWINONCAP            | -      |     3.1 | AT..SE (16) | 2019                |
| RCUC-LO_C_ES-SH-HR_HET        | +      |     2.7 | BG..SK (13) | 2019..2060 (10)     |
| RCUC-LO_R_ES-CK-FL_ELC        | +      |     1.6 | FI..SK (8)  | 2019                |
| RCUC-LO_C_ES-SH-OF_ELC        | +      |     1.4 | BE..SK (9)  | 2019                |
| UC_VARI_UTILISATION_PEAK      | +      |     1.3 | EE,HR,LU,LV | 2019                |
| RCUC-LO_C_ES-SH-SL_ELC        | +      |     1.3 | BE..SK (9)  | 2019                |
| RCUC-LO_R_ES-CK-DH_ELC        | +      |     1.2 | FI..SK (8)  | 2019                |
| RCUC-LO_C_ES-SH-SS_ELC        | +      |     1.2 | BE..SK (15) | 2019                |
| AU_ELC_WONCAP_H               | -      |     1.2 | BE..LU (7)  | 2020,2023,2025,2030 |
| RCUC-LO_C_ES-SH-HR_ELC        | +      |     1.1 | BG..SK (10) | 2019                |
| UC_TRABATCHGSTN_LNKTO_EVS_PIH | -      |     1.0 | BE..SI (9)  | 2020                |

## New capacity in the first period (2019)

| prefix     |   processes |   capacity | regions     |
|:-----------|------------:|-----------:|:------------|
| TB_ELCHIG  |          41 |      100.1 | BG..UK (24) |
| TU_GASNAT  |          13 |    5,640.6 | AT..UK (19) |
| ELE_VAR    |           6 |      556.1 | AT..UK (31) |
| LOWAF_EEPP |           6 |      294.3 | AT..UK (27) |
| NRBLDG-SHO |           2 |        2.2 | BE          |
| EVTRANS_H- |           2 |       41.3 | BG..RO (13) |
| ICLADVPRO0 |           2 |        0.1 | FI,HU,PL,SE |
| AGRGAS00   |           1 |       11.0 | AT..UK (17) |
| COMHTH00   |           1 |        0.8 | BE..UK (12) |
| COMGEO00   |           1 |       16.4 | AT..UK (17) |
| COMLPG00   |           1 |      685.4 | AT..SK (25) |
| COMOIL00   |           1 |      186.3 | BE..SK (6)  |
| COMCOA00   |           1 |       78.7 | BG..UK (15) |
| COMGAS00   |           1 |        0.1 | NO          |
| BRF1_ETHSU |           1 |       55.3 | IT          |
| BRF1_ETHAM |           1 |       36.7 | BG          |
| ELCSOLCUR  |           1 |       88.9 | AT..UK (31) |
| EVTRANS_M- |           1 |       61.9 | BG..SI (15) |
| GI-DE-N1-A |           1 |        5.4 | AT,DE       |
| GI-CH-N1-I |           1 |        1.6 | CH,IT       |
| GI-SI-N1-A |           1 |        0.4 | AT,SI       |
| IALFINPRO0 |           1 |        1.0 | IS,NO,SE    |
| IALHAHEPF0 |           1 |        0.0 | EL          |
| GI-IT-N1-S |           1 |        1.5 | IT,SI       |
| IALRECYCP1 |           1 |        0.0 | IS          |

## Energy produced and not used in 2019

| commodity       |   total | regions     |
|:----------------|--------:|:------------|
| NEU             | 4,043.8 | AT..UK (29) |
| IOI             | 3,509.7 | AT..UK (31) |
| ICH             | 1,824.4 | AT..UK (27) |
| AGR_AGR_FOR_FIS | 1,157.6 | AT..UK (30) |
| GASNAT          |   986.1 | NO          |
| INM             |   598.2 | AT..UK (29) |
| COACOK          |   432.8 | BE..UK (13) |
| AGRHET          |   398.9 | BG..UK (15) |
| INF             |   333.6 | AT..UK (22) |
| INDBLQ          |   290.9 | AT..UK (16) |
| ELCGAS          |   225.0 | NO          |
| GASBFG          |   215.1 | BE..UK (12) |
| COABRO          |   207.4 | BE..SI (9)  |
| AGRGAS          |   171.3 | NO          |
| COALIG          |   152.3 | BE..PT (6)  |
| RSDCOA          |   126.8 | BE,CH,HR,LU |
| GASCOG          |    77.2 | BE..UK (11) |
| SUPCOA          |    65.8 | CZ..UK (9)  |
| ELCCOL          |    58.4 | HR,IT       |
| COMBIO          |    23.3 | DE          |
| RSDGAS          |    18.6 | CZ,DK,EL,RO |
| RSDBIO          |    12.0 | UK          |
| OILOTH          |     6.2 | BE          |
| COMHET          |     6.1 | IS          |
| COMCOA          |     5.7 | DE          |
