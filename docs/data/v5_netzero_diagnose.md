# JRC_NetZero_v5: what the solution leans on

Objective 42,768,261; discounted cost of the dummies: IMPNRGZ 81,594, IMPMATZ 4,373, IMPDEMZ 27,692, IMPDUCZ 121,183

## Dummy imports

| process   | commodity         |   total | regions     |   periods |
|:----------|:------------------|--------:|:------------|----------:|
| IMPNRGZ   | R_ES-FL-SPCOOL    |     9.0 | AT..UK (26) |      2019 |
| IMPNRGZ   | NR_ES-SL-SPHEAT   |     4.1 | BE..RO (5)  |      2019 |
| IMPNRGZ   | NR_ES-SS-SPHEAT   |     4.1 | BE..RO (6)  |      2019 |
| IMPDEMZ   | IPL               |     2.9 | CH,NO,SE    |      2019 |
| IMPDEMZ   | IPH               |     2.6 | CH..SE (5)  |      2019 |
| IMPNRGZ   | NR_ES-HR-COOK     |     2.4 | CH..RO (5)  |      2019 |
| IMPNRGZ   | ELCBFT            |     2.3 | NO          |      2060 |
| IMPNRGZ   | NR_ES-HO-SPHEAT   |     1.9 | BE..RO (5)  |      2019 |
| IMPNRGZ   | BIOSLU            |     1.6 | HR          |      2019 |
| IMPNRGZ   | NR_ES-OF-COOK     |     1.4 | BE..RO (5)  |      2019 |
| IMPNRGZ   | R_ES-FL-COOK      |     1.4 | CY..SK (8)  |      2019 |
| IMPMATZ   | MISRIR            |     1.4 | IT          |      2019 |
| IMPNRGZ   | NR_ES-OF-SPHEAT   |     1.2 | BE,HR       |      2019 |
| IMPNRGZ   | NR_ES-HR-SPHEAT   |     1.1 | CY,HR,LT,RO |      2019 |
| IMPNRGZ   | NR_ES-SR-SPHEAT   |     1.0 | BE..RO (5)  |      2019 |
| IMPNRGZ   | R_ES-FL-SPHEAT    |     1.0 | CY,HR       |      2019 |
| IMPNRGZ   | R_ES-DH-70-SPHEAT |     1.0 | CY,HR       |      2019 |
| IMPNRGZ   | R_ES-DH-SPHEAT    |     0.9 | CY,HR       |      2019 |
| IMPNRGZ   | GASCOG            |     0.9 | RO          |      2019 |
| IMPNRGZ   | R_ES-SD-SPHEAT    |     0.9 | CY,HR       |      2019 |
| IMPNRGZ   | NR_ES-SL-COOK     |     0.7 | BE..RO (5)  |      2019 |
| IMPNRGZ   | BIOGAS            |     0.7 | HR          |      2019 |
| IMPNRGZ   | R_ES-DH-COOK      |     0.7 | CY..SK (8)  |      2019 |
| IMPNRGZ   | R_ES-SD-COOK      |     0.6 | CY..SK (8)  |      2019 |
| IMPNRGZ   | NR_ES-SS-COOK     |     0.5 | BE..RO (5)  |      2019 |

## UC slack (IMPDUCZ)

| uc                            | side   |   total | regions     | periods             |
|:------------------------------|:-------|--------:|:------------|:--------------------|
| UC_INTERCONN_INV_MS_15PCT     | +      |    12.4 | IE          | 2030..2060 (6)      |
| AU_NUC_CAPLIFEEXT             | -      |     5.2 | BG..SK (7)  | 2019..2060 (10)     |
| TUC_ISTRUC_ALU-HHE            | +      |     5.2 | BG..SE (10) | 2019..2060 (10)     |
| TUC_ISTRUC_PUP-MEC            | +      |     3.8 | AT..UK (14) | 2019,2050,2060      |
| UC_NONDECRWINONCAP            | -      |     3.1 | AT..SE (16) | 2019                |
| UC_VARU_CAP_EEPP_NATGAS_OCGT  | +      |     2.8 | DE..RO (5)  | 2019                |
| TUC_ISTRUC_ALU-ANO            | +      |     2.4 | BG..UK (8)  | 2019..2060 (7)      |
| TUC_ISTRUC_PUP-CHE            | +      |     1.4 | NO,SE,SI    | 2019                |
| AU_ELC_WONCAP_H               | -      |     1.2 | BE..LU (7)  | 2020,2023,2025,2030 |
| AU_ELC_WONCAP_M               | -      |     0.9 | BE..HR (5)  | 2020                |
| TUC_TRA_CAR-LPG               | -      |     0.8 | UK          | 2019                |
| TUC_MINSHAREOFCENELCININDELC  | +      |     0.7 | CH,LT       | 2019,2020           |
| UC_VARU_CAP_EEPP_COAL_TH      | +      |     0.7 | HR          | 2019                |
| UC_VARU_ACT_EEPP_HFO_TH       | +      |     0.6 | HR          | 2019                |
| UC_VARU_CAP_EEPP_NATGAS_CCGT  | +      |     0.4 | LU          | 2019                |
| UC_VARI_UTILISATION_BASE      | +      |     0.4 | CY          | 2019                |
| UC_VARI_UTILISATION_PEAK      | +      |     0.3 | HR,LU       | 2019                |
| TUC_TRA_BUS-LPG               | -      |     0.3 | UK          | 2019                |
| UC_VARU_ACT_EEPP_NATGAS_CCGT  | +      |     0.2 | HR          | 2019                |
| UC_TRABATCHGSTN_LNKTO_EVS_PIH | -      |     0.2 | BE..SI (7)  | 2020                |
| UC_VARU_CAP_EEPP_HFO_TH       | +      |     0.1 | FI          | 2019                |
| TUC_TRA_LCV-LPG               | -      |     0.1 | UK          | 2019                |
| AU_ELC_HYLCAP_SC              | -      |     0.1 | NL          | 2050,2060           |
| TUC_TRA_CAR_SMA               | +      |     0.1 | MT,RO       | 2019                |
| UC_NONDECRSOLCAP              | -      |     0.0 | AT..NL (6)  | 2019                |

## New capacity in the first period (2019)

| prefix     |   processes |   capacity | regions     |
|:-----------|------------:|-----------:|:------------|
| TB_ELCHIG  |          41 |      100.1 | BG..UK (24) |
| TU_GASNAT  |          19 |    3,979.4 | AT..UK (21) |
| ELE_VAR    |           8 |      533.6 | AT..UK (31) |
| LOWAF_EEPP |           6 |      311.1 | AT..UK (27) |
| NRBLDG-SHO |           2 |        2.2 | BE          |
| EVTRANS_H- |           2 |       34.8 | EE..SI (11) |
| COMLPG00   |           1 |    1,184.0 | AT..SK (26) |
| COMGAS00   |           1 |        0.2 | MT,NO       |
| COMGEO00   |           1 |       23.4 | AT..UK (17) |
| COMHTH00   |           1 |        0.8 | BE..UK (19) |
| AGRGAS00   |           1 |       46.8 | AT..UK (17) |
| ELCSOLCUR  |           1 |       55.3 | AT..SI (25) |
| ELCGAS00   |           1 |       86.3 | BE..UK (13) |
| ELE_CONS   |           1 |      596.9 | AT..UK (31) |
| EVTRANS_M- |           1 |       55.3 | CH..SI (10) |
| IALFINPRO0 |           1 |        2.5 | DE..SE (5)  |
| IALRECYCP0 |           1 |        0.3 | BG..UK (10) |
| IAMSTDPRO0 |           1 |        0.3 | DE          |
| IAMSTDPRO1 |           1 |        1.2 | AT..UK (19) |
| ICHMCHELC0 |           1 |      152.2 | AT..SI (16) |
| ICHPRCBIO0 |           1 |        1.0 | AT..UK (11) |
| ICHPRCCOK0 |           1 |        0.0 | PL          |
| ICHPRCELC0 |           1 |        0.4 | AT..SK (9)  |
| COMOIL00   |           1 |      132.7 | DE,NL       |
| COMSOL00   |           1 |        5.4 | AT..SK (18) |

## Energy produced and not used in 2019

| commodity       |   total | regions     |
|:----------------|--------:|:------------|
| NEU             | 4,043.8 | AT..UK (29) |
| IOI             | 3,509.7 | AT..UK (31) |
| ICH             | 1,824.4 | AT..UK (27) |
| AGR_AGR_FOR_FIS | 1,157.6 | AT..UK (30) |
| ELCGAS          |   726.1 | NO          |
| AGRGAS          |   678.7 | NO          |
| INM             |   598.2 | AT..UK (29) |
| RSDCOA          |   535.7 | CH..RO (7)  |
| SUPCOA          |   477.1 | CZ..UK (12) |
| GASNAT          |   365.7 | NO          |
| INF             |   333.6 | AT..UK (22) |
| COACOK          |   269.1 | CZ..UK (11) |
| ELCCOL          |   251.3 | AT..SE (9)  |
| GASBFG          |   246.9 | AT..UK (14) |
| AGRHET          |   244.8 | CY..UK (11) |
| SUPGAS          |   212.3 | NO          |
| INDBLQ          |   204.9 | AT..UK (16) |
| COABRO          |    51.4 | AT..SE (8)  |
| GASCOG          |    40.8 | BE..UK (9)  |
| AGRCOA          |     7.3 | CZ,ES       |
| COALIG          |     6.5 | BE,CH,NO    |
| COMHET          |     4.6 | IS          |
| ELCCOH          |     4.1 | ES          |
| COMCOA          |     3.6 | CZ          |
| RSDGAS          |     3.0 | RO          |
