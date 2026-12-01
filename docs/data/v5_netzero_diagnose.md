# JRC_NetZero_v5: what the solution leans on

Objective 42,747,768; discounted cost of the dummies: IMPNRGZ 60,180, IMPMATZ 3,429, IMPDEMZ 26,207, IMPDUCZ 119,313

## Dummy imports

| process   | commodity         |   total | regions     |   periods |
|:----------|:------------------|--------:|:------------|----------:|
| IMPNRGZ   | NR_ES-OF-SPHEAT   |     3.5 | BE,HR,RO    |      2019 |
| IMPNRGZ   | NR_ES-SS-SPHEAT   |     3.5 | BE,CH,HR,RO |      2019 |
| IMPNRGZ   | NR_ES-SL-SPHEAT   |     2.8 | BE,CH,HR    |      2019 |
| IMPDEMZ   | IPL               |     2.7 | CH,HR,NO,SE |      2019 |
| IMPDEMZ   | IPH               |     2.5 | CH..SE (5)  |      2019 |
| IMPNRGZ   | NR_ES-HR-COOK     |     2.5 | CH..RO (5)  |      2019 |
| IMPNRGZ   | ELCBFT            |     2.3 | NO          |      2060 |
| IMPNRGZ   | NR_ES-OF-COOK     |     1.4 | BE..RO (5)  |      2019 |
| IMPNRGZ   | R_ES-DH-SPHEAT    |     1.4 | CY,HR       |      2019 |
| IMPNRGZ   | R_ES-DH-70-SPHEAT |     1.4 | CY,HR       |      2019 |
| IMPNRGZ   | R_ES-FL-SPHEAT    |     1.3 | CY,HR       |      2019 |
| IMPNRGZ   | R_ES-FL-COOK      |     1.2 | CY..SK (7)  |      2019 |
| IMPNRGZ   | NR_ES-HO-SPHEAT   |     1.1 | BE,CH,HR,RO |      2019 |
| IMPNRGZ   | R_ES-SD-SPHEAT    |     1.1 | CY,HR       |      2019 |
| IMPNRGZ   | INDCOG            |     0.9 | RO          |      2019 |
| IMPNRGZ   | NR_ES-SR-SPHEAT   |     0.9 | BE,CH,HR,LT |      2019 |
| IMPNRGZ   | NR_ES-HR-SPHEAT   |     0.9 | CH,CY,HR,LT |      2019 |
| IMPMATZ   | MISRIR            |     0.9 | IT          |      2019 |
| IMPNRGZ   | NR_ES-SL-COOK     |     0.7 | BE..RO (5)  |      2019 |
| IMPNRGZ   | NR_ES-SS-COOK     |     0.5 | BE..RO (5)  |      2019 |
| IMPNRGZ   | R_ES-DH-COOK      |     0.5 | CY..SK (7)  |      2019 |
| IMPNRGZ   | R_ES-DH-WATHEAT   |     0.4 | CY,EL,HR    |      2019 |
| IMPNRGZ   | R_ES-SD-COOK      |     0.4 | CY..SK (7)  |      2019 |
| IMPNRGZ   | NR_ES-SR-COOK     |     0.4 | BE..RO (5)  |      2019 |
| IMPNRGZ   | INDHTH            |     0.4 | LV          |      2023 |

## UC slack (IMPDUCZ)

| uc                            | side   |   total | regions     | periods             |
|:------------------------------|:-------|--------:|:------------|:--------------------|
| UC_INTERCONN_INV_MS_15PCT     | +      |    12.4 | IE          | 2030..2060 (6)      |
| AU_NUC_CAPLIFEEXT             | -      |     5.2 | BG..SK (7)  | 2019..2060 (10)     |
| TUC_ISTRUC_ALU-HHE            | +      |     5.1 | BG..SE (10) | 2019..2060 (10)     |
| TUC_ISTRUC_PUP-MEC            | +      |     3.8 | AT..UK (14) | 2019,2050,2060      |
| UC_NONDECRWINONCAP            | -      |     3.1 | AT..SE (16) | 2019                |
| TUC_ISTRUC_ALU-ANO            | +      |     2.4 | BG..UK (8)  | 2019..2060 (7)      |
| UC_VARU_CAP_EEPP_NATGAS_OCGT  | +      |     2.0 | DE..RO (5)  | 2019                |
| TUC_ISTRUC_PUP-CHE            | +      |     1.4 | NO,SE,SI    | 2019                |
| AU_ELC_WONCAP_H               | -      |     1.2 | BE..LU (7)  | 2020,2023,2025,2030 |
| AU_ELC_WONCAP_M               | -      |     0.9 | BE..HR (5)  | 2020                |
| TUC_TRA_CAR-LPG               | -      |     0.8 | UK          | 2019                |
| UC_VARU_CAP_EEPP_COAL_TH      | +      |     0.7 | HR          | 2019                |
| TUC_MINSHAREOFCENELCININDELC  | +      |     0.7 | CH,LT       | 2019,2020           |
| UC_VARI_UTILISATION_BASE      | +      |     0.5 | CY,HR       | 2019                |
| UC_VARU_ACT_EEPP_HFO_TH       | +      |     0.5 | HR          | 2019                |
| UC_VARU_CAP_EEPP_NATGAS_CCGT  | +      |     0.4 | LU          | 2019                |
| TUC_TRA_BUS-LPG               | -      |     0.3 | UK          | 2019                |
| UC_TRABATCHGSTN_LNKTO_EVS_PIH | -      |     0.2 | BE..SI (7)  | 2020                |
| UC_VARU_ACT_EEPP_NATGAS_CCGT  | +      |     0.2 | HR          | 2019                |
| UC_VARU_CAP_EEPP_HFO_TH       | +      |     0.1 | FI          | 2019                |
| TUC_TRA_LCV-LPG               | -      |     0.1 | UK          | 2019                |
| UC_VARI_UTILISATION_PEAK      | +      |     0.1 | HR          | 2019                |
| AU_ELC_HYLCAP_SC              | -      |     0.1 | NL          | 2050,2060           |
| TUC_TRA_CAR_SMA               | +      |     0.1 | MT,RO       | 2019                |
| UC_NONDECRSOLCAP              | -      |     0.0 | AT..NL (6)  | 2019                |

## New capacity in the first period (2019)

| prefix     |   processes |   capacity | regions     |
|:-----------|------------:|-----------:|:------------|
| TB_ELCHIG  |          41 |      100.1 | BG..UK (24) |
| TU_GASNAT  |          19 |    3,926.1 | AT..UK (21) |
| ELE_VAR    |           8 |      527.5 | AT..UK (31) |
| LOWAF_EEPP |           6 |      310.8 | AT..UK (27) |
| NRBLDG-SHO |           2 |        2.2 | BE          |
| EVTRANS_H- |           2 |       34.7 | EE..SI (11) |
| COMHTH00   |           1 |        0.8 | BE..UK (19) |
| COMLPG00   |           1 |    1,198.1 | AT..SK (26) |
| COMOIL00   |           1 |      129.8 | CH,DE,NL    |
| COMSOL00   |           1 |        5.5 | AT..SK (18) |
| COMBIO00   |           1 |       45.4 | AT..UK (24) |
| COMCOA00   |           1 |       66.4 | BG..UK (15) |
| AGRGAS00   |           1 |       46.9 | AT..UK (17) |
| BRF1_TRANS |           1 |      105.1 | FR          |
| ELE_CONS   |           1 |      593.6 | AT..UK (31) |
| ELCSOLCUR  |           1 |       57.4 | AT..SI (22) |
| EVTRANS_M- |           1 |       53.0 | CH..SI (10) |
| IALFINPRO0 |           1 |        2.5 | DE..SE (5)  |
| IALRECYCP0 |           1 |        0.2 | BG..UK (10) |
| IAMSTDPRO0 |           1 |        0.3 | DE          |
| IAMSTDPRO1 |           1 |        1.2 | AT..UK (19) |
| ICHMCHELC0 |           1 |      151.0 | BE..SI (15) |
| ICHPRCBIO0 |           1 |        1.0 | AT..UK (12) |
| ICHPRCCOK0 |           1 |        0.0 | PL          |
| ICHPRCELC0 |           1 |        0.4 | AT..SK (9)  |

## Energy produced and not used in 2019

| commodity       |   total | regions     |
|:----------------|--------:|:------------|
| NEU             | 4,043.8 | AT..UK (29) |
| IOI             | 3,509.7 | AT..UK (31) |
| ICH             | 1,824.4 | AT..UK (27) |
| AGR_AGR_FOR_FIS | 1,157.6 | AT..UK (30) |
| ELCGAS          |   787.3 | NO          |
| AGRGAS          |   715.3 | NO          |
| INM             |   598.2 | AT..UK (29) |
| RSDCOA          |   419.8 | BG..RO (8)  |
| GASNAT          |   378.9 | NO          |
| SUPCOA          |   378.5 | CZ..UK (11) |
| INF             |   333.6 | AT..UK (22) |
| COACOK          |   295.1 | CZ..UK (10) |
| GASBFG          |   263.1 | AT..UK (14) |
| AGRHET          |   231.2 | CY..UK (11) |
| ELCCOL          |   206.2 | AT..SE (9)  |
| INDBLQ          |   198.1 | AT..UK (16) |
| SUPGAS          |   125.3 | NO          |
| COABRO          |    57.4 | AT..SE (8)  |
| GASCOG          |    40.9 | BE..UK (9)  |
| COALIG          |     9.8 | BE,CH,PT    |
| COMCOA          |     9.5 | CZ          |
| AGRCOA          |     8.2 | CZ,ES       |
| ELCCOH          |     4.4 | CZ,ES       |
| COMHET          |     1.1 | IS          |
| SUPRPP          |     1.1 | BG          |
