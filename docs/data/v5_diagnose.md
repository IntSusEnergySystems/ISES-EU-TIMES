# JRC_BAU_v5: what the solution leans on

Objective 37,716,750; discounted cost of the dummies: IMPNRGZ 64,607, IMPMATZ 4,146, IMPDEMZ 27,187, IMPDUCZ 61,802

## Dummy imports

| process   | commodity         |   total | regions     |   periods |
|:----------|:------------------|--------:|:------------|----------:|
| IMPNRGZ   | NR_ES-OF-SPHEAT   |     3.6 | BE,CH,HR,RO |      2019 |
| IMPNRGZ   | NR_ES-SS-SPHEAT   |     3.5 | BE,CH,HR,RO |      2019 |
| IMPDEMZ   | IPL               |     2.9 | CH,NO,SE    |      2019 |
| IMPDEMZ   | IPH               |     2.7 | CH..SE (5)  |      2019 |
| IMPNRGZ   | NR_ES-HR-COOK     |     2.6 | CH..RO (5)  |      2019 |
| IMPNRGZ   | NR_ES-HR-SPHEAT   |     2.3 | CH..PT (6)  |      2019 |
| IMPNRGZ   | R_ES-DH-WATHEAT   |     2.0 | CY,EL,HR    |      2019 |
| IMPNRGZ   | NR_ES-HO-SPHEAT   |     1.8 | BE..RO (5)  |      2019 |
| IMPNRGZ   | NR_ES-SR-SPHEAT   |     1.5 | BE..RO (6)  |      2019 |
| IMPNRGZ   | NR_ES-OF-COOK     |     1.4 | BE..RO (5)  |      2019 |
| IMPNRGZ   | R_ES-FL-COOK      |     1.4 | CY..SK (8)  |      2019 |
| IMPMATZ   | MISRIR            |     1.4 | IT          |      2019 |
| IMPNRGZ   | BIOMUN            |     1.1 | HR          |      2019 |
| IMPNRGZ   | BIOSLU            |     1.1 | HR          |      2019 |
| IMPNRGZ   | R_ES-DH-70-SPHEAT |     1.0 | CY,HR       |      2019 |
| IMPNRGZ   | R_ES-FL-SPHEAT    |     0.9 | CY,HR       |      2019 |
| IMPNRGZ   | R_ES-DH-SPHEAT    |     0.9 | CY,HR       |      2019 |
| IMPNRGZ   | GASCOG            |     0.9 | RO          |      2019 |
| IMPNRGZ   | R_ES-SD-SPHEAT    |     0.9 | CY,HR       |      2019 |
| IMPNRGZ   | NR_ES-SL-SPHEAT   |     0.9 | BE,CH,HR    |      2019 |
| IMPNRGZ   | R_ES-SD-WATHEAT   |     0.9 | CY,EL,HR    |      2019 |
| IMPNRGZ   | NR_ES-SL-COOK     |     0.7 | BE..RO (5)  |      2019 |
| IMPNRGZ   | R_ES-DH-COOK      |     0.7 | CY..SK (8)  |      2019 |
| IMPNRGZ   | R_ES-SD-COOK      |     0.6 | CY..SK (8)  |      2019 |
| IMPNRGZ   | R_ES-FL-WATHEAT   |     0.6 | HR          |      2019 |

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
| UC_VARI_UTILISATION_BASE      | +      |     0.4 | CY          | 2019                |
| UC_VARU_CAP_EEPP_NATGAS_CCGT  | +      |     0.4 | LU          | 2019                |
| TUC_ISTRUC_ALU-HHE            | +      |     0.4 | BG,CH,NL,PL | 2020..2060 (5)      |
| UC_VARU_ACT_EEPP_HFO_TH       | +      |     0.4 | HR          | 2019                |
| UC_VARI_UTILISATION_PEAK      | +      |     0.3 | LU          | 2019                |
| TUC_TRA_BUS-LPG               | -      |     0.3 | UK          | 2019                |
| UC_TRABATCHGSTN_LNKTO_EVS_PIH | -      |     0.2 | BE..SI (8)  | 2020                |
| TUC_TRA_LCV-LPG               | -      |     0.1 | UK          | 2019                |
| TUC_TRA_CAR_SMA               | +      |     0.1 | MT,RO       | 2019                |
| UC_VARU_CAP_EEPP_NATGAS_OCGT  | +      |     0.1 | LU          | 2019                |
| UC_VARU_CAP_EEPP_HFO_TH       | +      |     0.0 | FI          | 2019                |
| UC_NONDECRSOLCAP              | -      |     0.0 | AT..NL (6)  | 2019                |
| TUC_ISTRUC_PUP-MEC            | +      |     0.0 | CH          | 2019                |
| TUC_TRA_CAR-CNG               | -      |     0.0 | CH          | 2019                |
| TUC_TRA_BUS-CNG               | -      |     0.0 | CH          | 2019                |
| RCUC-LO_R_ES-SH-DH-70_HET     | +      |     0.0 | PT          | 2023                |

## New capacity in the first period (2019)

| prefix     |   processes |   capacity | regions     |
|:-----------|------------:|-----------:|:------------|
| TB_ELCHIG  |          41 |      100.1 | BG..UK (24) |
| TU_GASNAT  |          14 |    2,900.2 | AT..UK (21) |
| ELE_VAR    |           6 |      532.1 | AT..UK (31) |
| LOWAF_EEPP |           6 |      327.8 | AT..UK (27) |
| NRBLDG-SHO |           2 |        2.2 | BE          |
| EVTRANS_H- |           2 |       34.9 | EE..SI (11) |
| COMHTH00   |           1 |        0.8 | BE..UK (19) |
| COMGEO00   |           1 |       23.4 | AT..UK (17) |
| COMLPG00   |           1 |      523.5 | AT..SK (26) |
| COMOIL00   |           1 |      179.5 | BE..SK (5)  |
| COMCOA00   |           1 |       61.1 | BG..UK (15) |
| COMGAS00   |           1 |        0.2 | MT,NO       |
| AGRGAS00   |           1 |       14.4 | AT..UK (17) |
| COMBIO00   |           1 |       60.6 | AT..UK (23) |
| EVTRANS_M- |           1 |       54.5 | CH..SI (10) |
| IALFINPRO0 |           1 |        1.8 | DE..SE (5)  |
| IALRECYCP0 |           1 |        0.0 | IS,NL,PL,UK |
| IAMSTDPRO1 |           1 |        1.2 | AT..UK (19) |
| ICHMCHELC0 |           1 |      133.5 | AT..SK (20) |
| ICHPRCBIO0 |           1 |        0.8 | BG..SE (7)  |
| ICHPRCCOA0 |           1 |        0.0 | PT          |
| ICHPRCCOK0 |           1 |        0.0 | PL          |
| ICHPRCELC0 |           1 |        0.4 | AT..SK (9)  |
| ICHPRCGAS0 |           1 |        0.5 | AT..UK (14) |
| ICHPRCHFO0 |           1 |        0.0 | AT          |

## Energy produced and not used in 2019

| commodity       |   total | regions     |
|:----------------|--------:|:------------|
| NEU             | 4,043.8 | AT..UK (29) |
| IOI             | 3,509.7 | AT..UK (31) |
| GASNAT          | 2,182.1 | NO          |
| ICH             | 1,824.4 | AT..UK (27) |
| AGR_AGR_FOR_FIS | 1,157.6 | AT..UK (30) |
| INM             |   598.2 | AT..UK (29) |
| COACOK          |   400.3 | CZ..UK (10) |
| INF             |   333.6 | AT..UK (22) |
| AGRHET          |   233.2 | CY..UK (10) |
| GASBFG          |   215.4 | BE..UK (13) |
| INDBLQ          |   188.7 | AT..UK (17) |
| ELCGAS          |   183.9 | NO          |
| AGRGAS          |   118.6 | NO          |
| COABRO          |   108.2 | BE..SE (8)  |
| COALIG          |    86.7 | BE..PT (6)  |
| SUPCOA          |    77.9 | CZ..UK (8)  |
| GASCOG          |    57.3 | BE..UK (10) |
| RSDCOA          |    56.9 | CH,HR,LU    |
| ELCCOL          |     9.2 | HR,SE       |
| COMHET          |     4.6 | IS          |
| RSDGAS          |     3.8 | RO          |
| OILOTH          |     3.2 | BE          |
| IOIMCH          |     2.9 | ES          |
| SUPRPP          |     2.7 | BE          |
| OILNAP          |     2.2 | BG          |
