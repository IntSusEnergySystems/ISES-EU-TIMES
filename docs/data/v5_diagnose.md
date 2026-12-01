# JRC_BAU_v5: what the solution leans on

Objective 53,100,613; discounted cost of the dummies: IMPNRGZ 666,150, IMPMATZ 16,658, IMPDEMZ 178,687, IMPDUCZ 2,533,631

## Dummy imports

| process   | commodity         |   total | regions     | periods             |
|:----------|:------------------|--------:|:------------|:--------------------|
| IMPNRGZ   | RENGEO            |    44.1 | AT..NL (5)  | 2019,2020,2023      |
| IMPNRGZ   | ELCGEO            |    31.1 | AT,FR,HU,IS | 2019,2020,2023      |
| IMPNRGZ   | R_ES-DH-SPHEAT    |    24.3 | CY..SK (5)  | 2019,2030           |
| IMPNRGZ   | R_ES-SD-SPHEAT    |    19.9 | FI,IS,SE,SK | 2019..2050 (6)      |
| IMPNRGZ   | R_ES-DH-70-SPHEAT |    18.7 | CY..SK (6)  | 2019..2060 (5)      |
| IMPNRGZ   | LOWAF_BASE_LOWAF  |    18.1 | CH,CY,HR    | 2019                |
| IMPNRGZ   | R_ES-FL-SPHEAT    |    13.5 | EE..SK (5)  | 2019..2060 (5)      |
| IMPDEMZ   | TBUNK             |    12.3 | MT          | 2019,2020,2023,2025 |
| IMPNRGZ   | NR_ES-OF-SPHEAT   |    10.5 | AT..SK (19) | 2019                |
| IMPDEMZ   | TLCV              |     9.7 | AT..SK (14) | 2019                |
| IMPNRGZ   | R_ES-FL-SPCOOL    |     9.0 | AT..UK (26) | 2019                |
| IMPNRGZ   | NR_ES-SS-SPHEAT   |     7.2 | AT..SK (25) | 2019                |
| IMPNRGZ   | NR_ES-SL-SPHEAT   |     6.3 | AT..SK (19) | 2019                |
| IMPNRGZ   | AGRGEO            |     6.0 | AT..NL (5)  | 2019,2020,2023      |
| IMPNRGZ   | R_ES-DH-WATHEAT   |     5.3 | CY..SK (8)  | 2019                |
| IMPNRGZ   | R_ES-FL-COOK      |     5.0 | CY..SK (13) | 2019                |
| IMPNRGZ   | NR_ES-HO-SPHEAT   |     4.8 | AT..SK (20) | 2019                |
| IMPNRGZ   | NR_ES-HR-SPHEAT   |     4.4 | AT..SK (20) | 2019                |
| IMPNRGZ   | R_ES-FL-WATHEAT   |     3.7 | FI..SK (6)  | 2019                |
| IMPNRGZ   | BIOSLU            |     3.7 | HR          | 2019                |
| IMPNRGZ   | ELCLOW            |     3.6 | CY,HR,LU    | 2019                |
| IMPNRGZ   | BIOMUN            |     3.5 | HR          | 2019                |
| IMPNRGZ   | NR_ES-HR-COOK     |     3.3 | CH..RO (9)  | 2019                |
| IMPNRGZ   | R_ES-DH-COOK      |     3.0 | CY..SK (13) | 2019                |
| IMPNRGZ   | NR_ES-SR-SPHEAT   |     2.9 | AT..SK (20) | 2019                |

## UC slack (IMPDUCZ)

| uc                          | side   |   total | regions     | periods         |
|:----------------------------|:-------|--------:|:------------|:----------------|
| UCR_OLDSTOCK-DETH-70        | +      |    95.3 | CY,EL       | 2020..2060 (9)  |
| UC_VARU_CAP_EEPP_LIGNITE_TH | +      |    74.7 | AT..SI (7)  | 2019..2060 (10) |
| UCR_OLDSTOCK-FLAT           | +      |    65.2 | CY,EL       | 2020..2060 (9)  |
| UCR_OLDSTOCK-SDETH          | +      |    56.5 | CY,EL       | 2020..2060 (9)  |
| UC_PHS-STG_DISCHLIMIT       | -      |    49.1 | AT..UK (21) | 2019            |
| TUC_TRA_CAR-LPG             | -      |    46.1 | AT..UK (20) | 2019            |
| UC_AUCOALWITHOUTCCS         | -      |    39.4 | BG..SI (10) | 2019..2050 (9)  |
| UCE_BASE-IMP-CALIB-MAX      | -      |    38.2 | RO          | 2019,2020       |
| TUC_TRA_CAR_SMA             | +      |    33.6 | CH..UK (6)  | 2019            |
| RCUC-LO_R_ES-SH-SD_ELC      | +      |    32.2 | BE..UK (13) | 2019            |
| UC_VARU_CAP_EEPP_COAL_TH    | +      |    27.6 | BG,DE,HR,HU | 2019..2060 (10) |
| TUC_TRA_CAR-GSL             | +      |    25.8 | BG..RO (8)  | 2019,2023,2025  |
| TUC_TRA_BUS-CNG             | -      |    23.0 | AT..SK (23) | 2019            |
| UC_VARU_CAP_EEPP_LIGNITE_TH | -      |    22.6 | AT..RO (8)  | 2019,2020       |
| RCUC-LO_R_ES-SH-FL_ELC      | +      |    21.4 | BE..UK (13) | 2019            |
| RCUC-LO_R_ES-SH-DH_ELC      | +      |    21.4 | BE..UK (12) | 2019            |
| RCUC-LO_C_ES-CK-HR_ELC      | +      |    20.2 | BG..SI (14) | 2019            |
| RCUC-LO_R_ES-CK-FL_ELC      | +      |    17.8 | BE..SK (19) | 2019            |
| AU_ELC_HYPCAP               | -      |    17.7 | BG..SE (5)  | 2019..2060 (10) |
| UC_VARU_CAP_EEPP_COAL_TH    | -      |    16.0 | BG..RO (5)  | 2019,2020       |
| RCUC-LO_R_ES-WH-FL_ELC      | +      |    14.6 | CH..SI (12) | 2019            |
| TUC_TRA_CAR-CNG             | -      |    12.8 | AT..SK (23) | 2019            |
| RCUC-LO_C_ES-SH-OF_ELC      | +      |    12.6 | BE..SE (10) | 2019            |
| RCUC-LO_R_ES-WH-DH_ELC      | +      |    12.4 | CH..SI (13) | 2019            |
| RCUC-LO_R_ES-WH-SD_ELC      | +      |    12.3 | CH..SI (13) | 2019            |

## New capacity in the first period (2019)

| prefix     |   processes |   capacity | regions     |
|:-----------|------------:|-----------:|:------------|
| TB_ELCHIG  |          41 |      100.1 | BG..UK (24) |
| TU_GASNAT  |          13 |    5,982.8 | AT..UK (19) |
| ELE_VAR    |           6 |      560.3 | AT..UK (31) |
| LOWAF_EEPP |           6 |      251.6 | AT..UK (27) |
| NRBLDG-SHO |           2 |        2.2 | BE          |
| EVTRANS_H- |           2 |       37.5 | BG..RO (12) |
| ICLADVPRO0 |           2 |        3.0 | DE..SE (5)  |
| COMCOO200  |           1 |        0.3 | IE          |
| COMBIO00   |           1 |       68.0 | AT..UK (21) |
| BRF1_ETHSU |           1 |       60.8 | CZ,IT       |
| COMCOA00   |           1 |       78.8 | BG..UK (15) |
| COMGEO00   |           1 |       23.4 | AT..UK (17) |
| COMSOL00   |           1 |       15.4 | AT..SK (20) |
| COMOIL00   |           1 |      182.0 | BE..SK (7)  |
| ELCSOLCUR  |           1 |      110.2 | AT..UK (31) |
| ELCGAS00   |           1 |      129.7 | AT..UK (22) |
| COMHTH00   |           1 |        0.7 | BE..UK (11) |
| COMLPG00   |           1 |      771.7 | AT..SK (26) |
| COMGAS00   |           1 |        0.1 | NO          |
| AGRGAS00   |           1 |       12.6 | AT..UK (17) |
| GI-CH-N1-I |           1 |        1.3 | CH,IT       |
| GI-DE-N1-A |           1 |        5.4 | AT,DE       |
| GI-FR-N1-I |           1 |        1.2 | FR,IT       |
| GI-DE-N1-C |           1 |        0.8 | CZ,DE       |
| GI-NL-N1-D |           1 |        0.5 | DE,NL       |

## Energy produced and not used in 2019

| commodity       |   total | regions     |
|:----------------|--------:|:------------|
| NEU             | 4,043.8 | AT..UK (29) |
| IOI             | 3,509.7 | AT..UK (31) |
| ICH             | 1,824.4 | AT..UK (27) |
| AGR_AGR_FOR_FIS | 1,157.6 | AT..UK (30) |
| GASNAT          |   838.3 | NO          |
| INM             |   598.2 | AT..UK (29) |
| AGRHET          |   557.8 | AT..UK (16) |
| COACOK          |   445.1 | AT..UK (14) |
| INF             |   333.6 | AT..UK (22) |
| INDBLQ          |   316.5 | AT..UK (16) |
| ELCGAS          |   247.0 | NO          |
| COABRO          |   218.7 | BE..PT (8)  |
| GASBFG          |   217.5 | BE..UK (12) |
| AGRGAS          |   188.7 | NO          |
| COALIG          |   139.1 | BE..PT (6)  |
| RSDCOA          |   127.5 | BE,CH,HR,LU |
| ELCCOL          |    92.1 | HR,IT       |
| GASCOG          |    77.6 | BE..UK (10) |
| SUPCOA          |    72.9 | CZ..UK (9)  |
| COMBIO          |    23.3 | DE          |
| RSDGAS          |    13.8 | CZ,EL,RO    |
| RSDBIO          |    12.0 | UK          |
| BRFH2           |     9.2 | DE          |
| COMHET          |     6.1 | IS          |
| OILOTH          |     6.0 | BE          |
