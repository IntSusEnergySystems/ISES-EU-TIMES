# JRC_BAU_v5: what the solution leans on

Objective 38,198,550; discounted cost of the dummies: IMPNRGZ 191,681, IMPMATZ 4,147, IMPDEMZ 27,089, IMPDUCZ 59,585

## Dummy imports

| process   | commodity         |   total | regions     | periods             |
|:----------|:------------------|--------:|:------------|:--------------------|
| IMPNRGZ   | R_ES-FL-SPHEAT    |    10.6 | CY..PT (6)  | 2019..2060 (7)      |
| IMPNRGZ   | R_ES-FL-SPCOOL    |     9.0 | AT..UK (26) | 2019                |
| IMPNRGZ   | R_ES-SD-SPHEAT    |     9.0 | CY..PT (7)  | 2019..2060 (7)      |
| IMPNRGZ   | R_ES-DH-70-SPHEAT |     7.3 | CY..PT (6)  | 2019..2060 (7)      |
| IMPNRGZ   | NR_ES-OF-SPHEAT   |     5.8 | BE,CH,HR    | 2019                |
| IMPDEMZ   | IPL               |     2.9 | CH,NO,SE    | 2019                |
| IMPDEMZ   | IPH               |     2.7 | CH..SE (5)  | 2019                |
| IMPNRGZ   | NR_ES-HR-COOK     |     2.6 | CH..RO (5)  | 2019                |
| IMPNRGZ   | R_ES-DH-SPHEAT    |     2.5 | CY..PT (5)  | 2019,2030,2035,2050 |
| IMPNRGZ   | NR_ES-SL-SPHEAT   |     2.3 | BE,CH,HR,RO | 2019                |
| IMPNRGZ   | R_ES-DH-WATHEAT   |     2.0 | CY,EL,HR    | 2019                |
| IMPNRGZ   | NR_ES-SR-SPHEAT   |     1.5 | BE..RO (7)  | 2019                |
| IMPNRGZ   | NR_ES-HO-SPHEAT   |     1.5 | BE..RO (5)  | 2019                |
| IMPNRGZ   | R_ES-FL-COOK      |     1.4 | CY..SK (8)  | 2019                |
| IMPNRGZ   | NR_ES-OF-COOK     |     1.4 | BE..RO (5)  | 2019                |
| IMPMATZ   | MISRIR            |     1.4 | IT          | 2019                |
| IMPNRGZ   | NR_ES-SS-SPHEAT   |     1.3 | BE,HR,RO    | 2019                |
| IMPNRGZ   | BIOSLU            |     1.1 | HR          | 2019                |
| IMPNRGZ   | BIOMUN            |     1.1 | HR          | 2019                |
| IMPNRGZ   | NR_ES-HR-SPHEAT   |     1.1 | CY..RO (5)  | 2019                |
| IMPNRGZ   | INDCOG            |     0.9 | RO          | 2019                |
| IMPNRGZ   | R_ES-SD-WATHEAT   |     0.8 | CY,EL,HR    | 2019                |
| IMPNRGZ   | NR_ES-SL-COOK     |     0.7 | BE..RO (5)  | 2019                |
| IMPNRGZ   | R_ES-DH-COOK      |     0.7 | CY..SK (8)  | 2019                |
| IMPNRGZ   | R_ES-SD-COOK      |     0.6 | CY..SK (8)  | 2019                |

## UC slack (IMPDUCZ)

| uc                            | side   |   total | regions     | periods             |
|:------------------------------|:-------|--------:|:------------|:--------------------|
| UC_INTERCONN_INV_MS_15PCT     | +      |     7.6 | IE          | 2030..2060 (6)      |
| AU_NUC_CAPLIFEEXT             | -      |     3.8 | BG..SK (5)  | 2019..2060 (9)      |
| UC_NONDECRWINONCAP            | -      |     3.1 | AT..SE (16) | 2019                |
| TUC_ISTRUC_PUP-CHE            | +      |     1.4 | NO,SE       | 2019                |
| AU_ELC_WONCAP_H               | -      |     1.2 | BE..LU (7)  | 2020,2023,2025,2030 |
| AU_ELC_WONCAP_M               | -      |     0.9 | BE..HR (5)  | 2020                |
| TUC_TRA_CAR-LPG               | -      |     0.8 | UK          | 2019                |
| TUC_MINSHAREOFCENELCININDELC  | +      |     0.6 | CH,LT       | 2019,2020,2023      |
| UC_VARU_CAP_EEPP_COAL_TH      | +      |     0.5 | HR          | 2019                |
| UC_VARU_CAP_EEPP_NATGAS_CCGT  | +      |     0.4 | LU          | 2019                |
| UC_VARU_ACT_EEPP_HFO_TH       | +      |     0.3 | HR          | 2019                |
| TUC_TRA_BUS-LPG               | -      |     0.3 | UK          | 2019                |
| UC_TRABATCHGSTN_LNKTO_EVS_PIH | -      |     0.2 | BE..SI (8)  | 2020                |
| TUC_TRA_LCV-LPG               | -      |     0.1 | UK          | 2019                |
| TUC_TRA_CAR_SMA               | +      |     0.1 | MT,RO       | 2019                |
| UC_VARU_CAP_EEPP_NATGAS_OCGT  | +      |     0.1 | LU          | 2019                |
| UC_NONDECRSOLCAP              | -      |     0.0 | AT..NL (6)  | 2019                |
| TUC_ISTRUC_PUP-MEC            | +      |     0.0 | CH          | 2019                |
| UC_VARU_CAP_EEPP_HFO_TH       | +      |     0.0 | FI          | 2019                |
| TUC_TRA_CAR-CNG               | -      |     0.0 | CH          | 2019                |
| TUC_TRA_BUS-CNG               | -      |     0.0 | CH          | 2019                |
| RCUC-LO_R_ES-SH-DH-70_HET     | +      |     0.0 | PT          | 2023                |
| AU_ELC_HYPCAP                 | -      |     0.0 | SE          | 2020,2023           |
| UC_NONDECRWINOFFCAP           | -      |     0.0 | DK,NL       | 2019                |
| RCUC-LO_R_ES-SH-SD_HET        | +      |     0.0 | PT          | 2023                |

## New capacity in the first period (2019)

| prefix     |   processes |   capacity | regions     |
|:-----------|------------:|-----------:|:------------|
| TB_ELCHIG  |          41 |      100.1 | BG..UK (24) |
| TU_GASNAT  |          14 |    2,854.9 | AT..UK (21) |
| ELE_VAR    |           6 |      532.4 | AT..UK (31) |
| LOWAF_EEPP |           6 |      328.4 | AT..UK (27) |
| NRBLDG-SHO |           2 |        2.2 | BE          |
| EVTRANS_H- |           2 |       35.2 | EE..SI (11) |
| COMHTH00   |           1 |        0.8 | BE..UK (19) |
| COMGEO00   |           1 |       23.4 | AT..UK (17) |
| COMLPG00   |           1 |      527.9 | AT..SK (26) |
| COMOIL00   |           1 |      162.5 | BE..UK (6)  |
| COMCOA00   |           1 |       61.4 | BG..UK (15) |
| COMGAS00   |           1 |        0.2 | MT,NO       |
| AGRGAS00   |           1 |       10.0 | AT..UK (17) |
| COMBIO00   |           1 |       60.6 | AT..UK (23) |
| EVTRANS_M- |           1 |       54.4 | CH..SI (10) |
| IALFINPRO0 |           1 |        1.8 | DE..SE (5)  |
| IALRECYCP0 |           1 |        0.0 | IS,NL,PL,UK |
| IAMSTDPRO1 |           1 |        1.2 | AT..UK (19) |
| ICHMCHELC0 |           1 |      132.7 | AT..SK (19) |
| ICHPRCBIO0 |           1 |        0.8 | DE..SE (7)  |
| ICHPRCCOA0 |           1 |        0.0 | PT          |
| ICHPRCCOK0 |           1 |        0.0 | PL          |
| ICHPRCELC0 |           1 |        0.4 | AT..SK (9)  |
| ICHPRCGAS0 |           1 |        0.4 | AT..UK (15) |
| ICHPRCHFO0 |           1 |        0.0 | AT          |

## Energy produced and not used in 2019

| commodity       |   total | regions     |
|:----------------|--------:|:------------|
| NEU             | 4,043.8 | AT..UK (29) |
| IOI             | 3,509.7 | AT..UK (31) |
| GASNAT          | 2,174.6 | NO          |
| ICH             | 1,824.4 | AT..UK (27) |
| AGR_AGR_FOR_FIS | 1,157.6 | AT..UK (30) |
| INM             |   598.2 | AT..UK (29) |
| COACOK          |   409.4 | CZ..UK (10) |
| INF             |   333.6 | AT..UK (22) |
| AGRHET          |   233.4 | CY..UK (10) |
| GASBFG          |   225.1 | BE..UK (13) |
| INDBLQ          |   194.2 | AT..UK (17) |
| ELCGAS          |   191.4 | NO          |
| AGRGAS          |   125.6 | NO          |
| COABRO          |   110.7 | BE..SE (8)  |
| COALIG          |    92.6 | BE..PT (6)  |
| GASCOG          |    60.1 | BE..UK (9)  |
| SUPCOA          |    54.0 | CZ..UK (8)  |
| RSDCOA          |    49.6 | CH,HR,LU    |
| ELCCOL          |     6.6 | HR,SE       |
| COMHET          |     4.6 | IS          |
| OILOTH          |     3.4 | BE          |
| RSDGAS          |     2.9 | RO          |
| IOIMCH          |     2.9 | ES          |
| SUPRPP          |     2.4 | BE          |
| OILNAP          |     2.4 | BG          |
