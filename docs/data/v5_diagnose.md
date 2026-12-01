# JRC_BAU_v5: what the solution leans on

Objective 37,714,663; discounted cost of the dummies: IMPNRGZ 59,748, IMPMATZ 3,198, IMPDEMZ 24,520, IMPDUCZ 61,198

## Dummy imports

| process   | commodity         |   total | regions     |   periods |
|:----------|:------------------|--------:|:------------|----------:|
| IMPNRGZ   | NR_ES-SS-SPHEAT   |     3.5 | BE,CH,HR,RO |      2019 |
| IMPNRGZ   | NR_ES-HR-SPHEAT   |     2.6 | CH..RO (5)  |      2019 |
| IMPNRGZ   | NR_ES-HR-COOK     |     2.6 | CH..RO (5)  |      2019 |
| IMPDEMZ   | IPH               |     2.5 | CH..SE (5)  |      2019 |
| IMPDEMZ   | IPL               |     2.4 | CH,HR,NO,SE |      2019 |
| IMPNRGZ   | NR_ES-HO-SPHEAT   |     2.1 | BE,CH,HR,RO |      2019 |
| IMPNRGZ   | NR_ES-SL-SPHEAT   |     2.0 | BE,CH,HR,RO |      2019 |
| IMPNRGZ   | R_ES-DH-WATHEAT   |     1.9 | CY,EL,HR    |      2019 |
| IMPNRGZ   | NR_ES-OF-COOK     |     1.4 | BE..RO (5)  |      2019 |
| IMPNRGZ   | NR_ES-SR-SPHEAT   |     1.4 | BE..RO (5)  |      2019 |
| IMPNRGZ   | R_ES-DH-70-SPHEAT |     1.4 | CY,HR       |      2019 |
| IMPNRGZ   | R_ES-DH-SPHEAT    |     1.4 | CY,HR       |      2019 |
| IMPNRGZ   | R_ES-FL-SPHEAT    |     1.3 | CY,HR       |      2019 |
| IMPNRGZ   | R_ES-FL-COOK      |     1.2 | CY..SK (7)  |      2019 |
| IMPNRGZ   | NR_ES-OF-SPHEAT   |     1.2 | BE,HR       |      2019 |
| IMPNRGZ   | R_ES-SD-SPHEAT    |     1.2 | CY,HR       |      2019 |
| IMPNRGZ   | INDCOG            |     0.9 | RO          |      2019 |
| IMPMATZ   | MISRIR            |     0.9 | IT          |      2019 |
| IMPNRGZ   | R_ES-SD-WATHEAT   |     0.8 | CY,EL,HR    |      2019 |
| IMPNRGZ   | NR_ES-SL-COOK     |     0.7 | BE..RO (5)  |      2019 |
| IMPNRGZ   | R_ES-FL-WATHEAT   |     0.6 | HR          |      2019 |
| IMPNRGZ   | NR_ES-SS-COOK     |     0.5 | BE..RO (5)  |      2019 |
| IMPNRGZ   | R_ES-DH-COOK      |     0.5 | CY..SK (7)  |      2019 |
| IMPNRGZ   | LOWAF_BASE_LOWAF  |     0.4 | CY          |      2019 |
| IMPNRGZ   | R_ES-SD-COOK      |     0.4 | CY..SK (7)  |      2019 |

## UC slack (IMPDUCZ)

| uc                            | side   |   total | regions     | periods             |
|:------------------------------|:-------|--------:|:------------|:--------------------|
| UC_INTERCONN_INV_MS_15PCT     | +      |     7.6 | IE          | 2030..2060 (6)      |
| AU_NUC_CAPLIFEEXT             | -      |     3.8 | BG..SK (5)  | 2019..2060 (9)      |
| UC_NONDECRWINONCAP            | -      |     3.1 | AT..SE (16) | 2019                |
| TUC_ISTRUC_PUP-CHE            | +      |     1.8 | NO,SE       | 2019                |
| AU_ELC_WONCAP_H               | -      |     1.2 | BE..LU (7)  | 2020,2023,2025,2030 |
| AU_ELC_WONCAP_M               | -      |     0.9 | BE..HR (5)  | 2020                |
| TUC_TRA_CAR-LPG               | -      |     0.8 | UK          | 2019                |
| TUC_MINSHAREOFCENELCININDELC  | +      |     0.6 | CH,LT       | 2019,2020,2023      |
| UC_VARU_CAP_EEPP_COAL_TH      | +      |     0.6 | HR          | 2019                |
| UC_VARU_CAP_EEPP_NATGAS_CCGT  | +      |     0.4 | LU          | 2019                |
| UC_VARU_ACT_EEPP_HFO_TH       | +      |     0.4 | HR          | 2019                |
| UC_VARI_UTILISATION_PEAK      | +      |     0.3 | LU          | 2019                |
| TUC_TRA_BUS-LPG               | -      |     0.3 | UK          | 2019                |
| TUC_ISTRUC_ALU-HHE            | +      |     0.2 | BG,CH,NL,PL | 2020,2030,2050,2060 |
| UC_TRABATCHGSTN_LNKTO_EVS_PIH | -      |     0.2 | BE..SI (7)  | 2020                |
| TUC_TRA_LCV-LPG               | -      |     0.1 | UK          | 2019                |
| TUC_TRA_CAR_SMA               | +      |     0.1 | MT,RO       | 2019                |
| UC_VARU_CAP_EEPP_NATGAS_OCGT  | +      |     0.1 | LU          | 2019                |
| UC_NONDECRSOLCAP              | -      |     0.0 | AT..NL (6)  | 2019                |
| TUC_ISTRUC_PUP-MEC            | +      |     0.0 | CH          | 2019                |
| TUC_TRA_CAR-CNG               | -      |     0.0 | CH          | 2019                |
| TUC_TRA_BUS-CNG               | -      |     0.0 | CH          | 2019                |
| RCUC-LO_R_ES-SH-DH-70_HET     | +      |     0.0 | PT          | 2023                |
| AU_ELC_HYPCAP                 | -      |     0.0 | SE          | 2020,2023           |
| UC_NONDECRWINOFFCAP           | -      |     0.0 | DK,NL       | 2019                |

## New capacity in the first period (2019)

| prefix     |   processes |   capacity | regions     |
|:-----------|------------:|-----------:|:------------|
| TB_ELCHIG  |          41 |      100.1 | BG..UK (24) |
| TU_GASNAT  |          14 |    2,963.4 | AT..UK (21) |
| LOWAF_EEPP |           6 |      327.1 | AT..UK (27) |
| ELE_VAR    |           6 |      529.0 | AT..UK (31) |
| EVTRANS_H- |           2 |       34.8 | EE..SI (11) |
| NRBLDG-SHO |           2 |        2.2 | BE          |
| AGRGAS00   |           1 |       27.8 | AT..UK (17) |
| COMBIO00   |           1 |       53.6 | AT..UK (23) |
| COMCOA00   |           1 |       61.4 | BG..UK (15) |
| COMSOL00   |           1 |       15.6 | AT..SK (20) |
| COMOIL00   |           1 |      158.2 | BE..SK (6)  |
| CRUSHING   |           1 |    7,902.5 | AT..UK (17) |
| ELCGAS00   |           1 |       52.5 | HR..NO (5)  |
| COMHTH00   |           1 |        0.8 | BE..UK (19) |
| COMLPG00   |           1 |      550.4 | AT..SK (26) |
| COMGAS00   |           1 |        0.2 | MT,NO       |
| COMGEO00   |           1 |       23.4 | AT..UK (17) |
| IALRECYCP0 |           1 |        0.0 | IS,NL,PL,UK |
| IAMSTDPRO1 |           1 |        1.2 | AT..UK (19) |
| ICHMCHELC0 |           1 |      132.7 | AT..SK (19) |
| ICHPRCBIO0 |           1 |        0.8 | DE..SE (7)  |
| ICHPRCCOA0 |           1 |        0.0 | PT          |
| ICHPRCCOK0 |           1 |        0.0 | PL          |
| ICHPRCELC0 |           1 |        0.4 | AT..SK (9)  |
| ICHPRCGAS0 |           1 |        0.4 | AT..UK (15) |

## Energy produced and not used in 2019

| commodity       |   total | regions     |
|:----------------|--------:|:------------|
| NEU             | 4,043.8 | AT..UK (29) |
| IOI             | 3,509.7 | AT..UK (31) |
| GASNAT          | 1,845.5 | NO          |
| ICH             | 1,824.4 | AT..UK (27) |
| AGR_AGR_FOR_FIS | 1,157.6 | AT..UK (30) |
| INM             |   598.2 | AT..UK (29) |
| COACOK          |   382.0 | CZ..UK (10) |
| ELCGAS          |   358.9 | NO          |
| INF             |   333.6 | AT..UK (22) |
| AGRGAS          |   235.3 | NO          |
| AGRHET          |   222.3 | CY..UK (10) |
| GASBFG          |   204.5 | BE..UK (13) |
| INDBLQ          |   172.3 | BE..UK (16) |
| SUPCOA          |   105.9 | CZ..UK (9)  |
| COABRO          |   104.4 | BE..SE (9)  |
| COALIG          |    86.6 | BE..PT (7)  |
| RSDCOA          |    65.9 | CH,HR,LU    |
| GASCOG          |    54.4 | BE..UK (11) |
| ELCCOL          |     6.8 | HR,SE       |
| IOIMCH          |     2.9 | ES          |
| SUPRPP          |     2.9 | BE          |
| SUPGAS          |     2.7 | NO          |
| OILOTH          |     2.6 | BE          |
| COMHET          |     2.2 | IS          |
| OILNAP          |     1.9 | BG          |
