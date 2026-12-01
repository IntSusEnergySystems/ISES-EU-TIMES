# JRC_BAU_v5: what the solution leans on

Objective 55,146,394; discounted cost of the dummies: IMPNRGZ 1,109,093, IMPMATZ 77,392, IMPDEMZ 592,489, IMPDUCZ 3,596,629

## Dummy imports

| process   | commodity         |   total | regions     | periods             |
|:----------|:------------------|--------:|:------------|:--------------------|
| IMPNRGZ   | COMFINOIL         |   125.2 | AT..SK (10) | 2019                |
| IMPNRGZ   | RENGEO            |    42.5 | AT,FR,HU,IS | 2019,2020,2023      |
| IMPDEMZ   | TLCV              |    35.2 | AT..SK (26) | 2019                |
| IMPNRGZ   | R_ES-DH-SPHEAT    |    33.7 | CY..SK (10) | 2019,2030,2035      |
| IMPNRGZ   | R_ES-DH-70-SPHEAT |    32.9 | CY..SK (11) | 2019..2060 (7)      |
| IMPNRGZ   | ELCGEO            |    30.0 | AT,FR,HU,IS | 2019,2020,2023      |
| IMPDEMZ   | TCAR              |    26.1 | CY..PL (5)  | 2019                |
| IMPNRGZ   | NR_ES-OF-SPHEAT   |    24.9 | AT..SK (27) | 2019                |
| IMPNRGZ   | LOWAF_BASE_LOWAF  |    17.8 | CH,CY,LV    | 2019                |
| IMPDEMZ   | TBUNK             |    17.5 | MT          | 2019,2020,2023,2025 |
| IMPNRGZ   | R_ES-FL-COOK      |    16.4 | AT..UK (18) | 2019                |
| IMPNRGZ   | R_ES-SD-COOK      |    16.1 | AT..UK (18) | 2019                |
| IMPMATZ   | MISCST            |    15.3 | AT..UK (13) | 2019                |
| IMPDEMZ   | IPL               |    13.4 | CH..SK (8)  | 2019                |
| IMPNRGZ   | R_ES-FL-SPHEAT-I  |    12.3 | CY..UK (5)  | 2019                |
| IMPNRGZ   | R_ES-DH-WATHEAT   |    12.3 | AT..SK (12) | 2019                |
| IMPMATZ   | MISRIR            |    12.1 | BE..UK (12) | 2019                |
| IMPNRGZ   | R_ES-DH-COOK      |    11.1 | AT..UK (18) | 2019                |
| IMPNRGZ   | NR_ES-SL-SPHEAT   |    10.6 | AT..SK (27) | 2019                |
| IMPNRGZ   | R_ES-FL-WATHEAT   |    10.1 | AT..SK (10) | 2019                |
| IMPNRGZ   | R_ES-SD-SPHEAT    |     9.8 | FI..SK (5)  | 2019..2050 (6)      |
| IMPNRGZ   | R_ES-SD-SPHEAT-I  |     9.3 | CY..UK (5)  | 2019,2030           |
| IMPNRGZ   | R_ES-FL-SPCOOL    |     9.0 | AT..UK (26) | 2019                |
| IMPNRGZ   | AGRGEO            |     9.0 | AT..NL (5)  | 2019,2020,2023      |
| IMPNRGZ   | NR_ES-HO-SPHEAT   |     8.3 | AT..SK (27) | 2019                |

## UC slack (IMPDUCZ)

| uc                          | side   |   total | regions     | periods             |
|:----------------------------|:-------|--------:|:------------|:--------------------|
| TUC_EU-ELCTRANSCONS-R       | +      |   124.9 | BE..UK (16) | 2019                |
| UCR_OLDSTOCK-DETH-70        | +      |    95.3 | CY,EL       | 2020..2060 (9)      |
| RCUC-LO_C_ES-SH-OF_HET      | +      |    82.5 | AT..SK (15) | 2019..2060 (10)     |
| UCR_OLDSTOCK-FLAT           | +      |    65.2 | CY,EL       | 2020..2060 (9)      |
| UC_VARU_CAP_EEPP_COAL_TH    | +      |    58.0 | BG,DE,HR,HU | 2019..2060 (10)     |
| UCR_OLDSTOCK-SDETH          | +      |    56.5 | CY,EL       | 2020..2060 (9)      |
| RCUC-LO_C_ES-SH-SL_HET      | +      |    54.1 | AT..SK (15) | 2019..2060 (10)     |
| UC_PHS-STG_DISCHLIMIT       | -      |    49.1 | AT..UK (21) | 2019                |
| UC_VARU_CAP_EEPP_LIGNITE_TH | +      |    48.1 | AT..SI (7)  | 2019..2060 (10)     |
| TUC_TRA_CAR-LPG             | -      |    41.6 | AT..UK (18) | 2019                |
| UC_AUCOALWITHOUTCCS         | -      |    39.3 | BG..SI (9)  | 2019..2050 (9)      |
| UCE_BASE-IMP-CALIB-MAX      | -      |    38.2 | RO          | 2019,2020           |
| TUC_TRA_CAR_SMA             | +      |    34.2 | CH..UK (8)  | 2019                |
| RCUC-LO_C_ES-SH-SS_HET      | +      |    33.8 | AT..SK (15) | 2019..2060 (10)     |
| RCUC-LO_C_ES-SH-HR_HET      | +      |    29.6 | AT..SK (14) | 2019..2060 (10)     |
| RCUC-LO_C_ES-SH-HO_HET      | +      |    26.9 | AT..SK (14) | 2019..2060 (10)     |
| TUC_TRA_CAR-GSL             | +      |    26.6 | BG..RO (8)  | 2019,2023,2025,2030 |
| RCUC-LO_R_ES-SH-SD_ELC      | +      |    24.7 | BE..UK (12) | 2019                |
| TUC_TRA_BUS-CNG             | -      |    23.0 | AT..SK (23) | 2019                |
| UC_VARU_CAP_EEPP_LIGNITE_TH | -      |    22.0 | BG..RO (6)  | 2019,2020           |
| RCUC-LO_R_ES-SH-FL_ELC      | +      |    21.6 | BE..UK (12) | 2019                |
| TUC_TRA_CAR_EXE             | +      |    21.4 | LV,PL       | 2019                |
| RCUC-LO_R_ES-SH-DH_ELC      | +      |    21.1 | BE..UK (11) | 2019                |
| RCUC-LO_C_ES-SH-SR_HET      | +      |    20.8 | AT..SK (12) | 2019..2060 (10)     |
| RCUC-LO_C_ES-CK-HR_ELC      | +      |    18.3 | BG..SI (13) | 2019                |

## New capacity in the first period (2019)

| prefix     |   processes |   capacity | regions     |
|:-----------|------------:|-----------:|:------------|
| TB_ELCHIG  |          41 |      100.1 | BG..UK (24) |
| TU_GASNAT  |          13 |    6,822.5 | AT..UK (19) |
| LOWAF_EEPP |           6 |      252.4 | AT..UK (27) |
| ELE_VAR    |           6 |      567.2 | AT..UK (31) |
| EVTRANS_H- |           2 |       44.7 | AT..RO (15) |
| IPPLOWQUA0 |           2 |        6.1 | DE,SE       |
| ICLADVPRO0 |           2 |        0.4 | CZ..SK (7)  |
| NRBLDG-SHO |           2 |        2.2 | BE          |
| COMGEO00   |           1 |       23.4 | AT..UK (17) |
| COMCOA00   |           1 |       99.1 | BG..UK (15) |
| COMGAS00   |           1 |        0.1 | NO          |
| BRF1_ETHAM |           1 |      877.2 | BG..UK (11) |
| AGRGAS00   |           1 |       17.4 | AT..UK (17) |
| CRUSHING   |           1 |    9,708.3 | AT..UK (19) |
| COMSOL00   |           1 |       15.2 | AT..SK (20) |
| COMOIL00   |           1 |      400.4 | AT..UK (9)  |
| ELCSOLCUR  |           1 |      104.1 | AT..UK (31) |
| ELE_CONS   |           1 |      623.3 | AT..UK (31) |
| EVTRANS_M- |           1 |       62.9 | AT..SI (15) |
| GI-BE-N1-L |           1 |        0.5 | BE,LU       |
| ELCGAS00   |           1 |      137.4 | AT..UK (22) |
| GI-DE-N1-A |           1 |        5.4 | AT,DE       |
| GI-DE-N1-C |           1 |        0.8 | CZ,DE       |
| GI-FR-N1-I |           1 |        1.2 | FR,IT       |
| GI-IT-N1-S |           1 |        1.8 | IT,SI       |

## Energy produced and not used in 2019

| commodity       |   total | regions     |
|:----------------|--------:|:------------|
| NEU             | 4,043.8 | AT..UK (29) |
| IOI             | 3,509.7 | AT..UK (31) |
| ICH             | 1,824.4 | AT..UK (27) |
| AGR_AGR_FOR_FIS | 1,157.6 | AT..UK (30) |
| INM             |   598.2 | AT..UK (29) |
| COACOK          |   588.1 | AT..UK (14) |
| AGRHET          |   398.5 | AT..UK (13) |
| ELCGAS          |   356.9 | NO          |
| INF             |   333.6 | AT..UK (22) |
| COABRO          |   277.3 | AT..SE (13) |
| TRAELC_EV       |   244.9 | BG..UK (10) |
| AGRGAS          |   242.2 | NO          |
| GASNAT          |   237.7 | NO          |
| GASBFG          |   229.9 | BE..UK (12) |
| INDBLQ          |   207.9 | AT..UK (15) |
| COALIG          |   173.6 | BE..PT (8)  |
| SUPCOA          |   158.6 | CZ..UK (10) |
| RSDCOA          |   127.6 | AT..LU (10) |
| GASCOG          |   123.7 | AT..UK (14) |
| ELCCOL          |   120.2 | AT..SE (5)  |
| RSDHET          |    34.9 | AT..RO (6)  |
| COMBIO          |    34.1 | DE,EL       |
| RSDBIO          |    18.1 | UK          |
| SUPGAS          |    12.0 | NO          |
| COMCOA          |     8.5 | DE,PL       |
