# JRC_BAU_v5: what the solution leans on

Objective 41,056,833; discounted cost of the dummies: IMPNRGZ 1,008,204, IMPMATZ 16,813, IMPDEMZ 191,973, IMPDUCZ 1,268,247

## Dummy imports

| process   | commodity           |   total | regions     | periods             |
|:----------|:--------------------|--------:|:------------|:--------------------|
| IMPNRGZ   | R_ES-DH-SPHEAT      |    60.4 | CY..SK (8)  | 2019..2060 (7)      |
| IMPNRGZ   | RENGEO              |    46.1 | AT..NL (5)  | 2019,2020,2023      |
| IMPNRGZ   | R_ES-DH-70-SPHEAT   |    36.9 | CY..SK (9)  | 2019..2060 (7)      |
| IMPNRGZ   | ELCGEO              |    29.1 | AT,FR,HU,IS | 2019,2020,2023      |
| IMPNRGZ   | R_ES-SD-SPHEAT      |    24.1 | EE..SK (8)  | 2019..2060 (7)      |
| IMPNRGZ   | LOWAF_BASE_LOWAF    |    17.4 | CH,CY,HR    | 2019                |
| IMPNRGZ   | R_ES-SD-SPHEAT-I    |    14.5 | CY..SE (6)  | 2019,2030           |
| IMPNRGZ   | R_ES-FL-SPHEAT      |    13.6 | EE..SK (7)  | 2019..2060 (7)      |
| IMPDEMZ   | TBUNK               |    12.3 | MT          | 2019,2020,2023,2025 |
| IMPNRGZ   | NR_ES-OF-SPHEAT     |    10.1 | AT..SK (22) | 2019                |
| IMPDEMZ   | TLCV                |     9.7 | AT..SK (14) | 2019                |
| IMPNRGZ   | R_ES-FL-SPCOOL      |     9.0 | AT..UK (26) | 2019                |
| IMPNRGZ   | AGRGEO              |     6.0 | AT..NL (5)  | 2019,2020,2023      |
| IMPNRGZ   | NR_ES-SL-SPHEAT     |     5.9 | AT..SK (22) | 2019                |
| IMPNRGZ   | ELCLOW              |     5.8 | CY,HR,LU    | 2019                |
| IMPNRGZ   | NR_ES-SS-SPHEAT     |     5.6 | AT..SK (27) | 2019                |
| IMPNRGZ   | R_ES-DH-70-SPHEAT-I |     5.3 | FI,IS,MT    | 2019,2030           |
| IMPNRGZ   | R_ES-FL-COOK        |     5.1 | CH..SK (16) | 2019                |
| IMPNRGZ   | R_ES-FL-SPHEAT-I    |     5.1 | CY..SE (5)  | 2019,2030           |
| IMPNRGZ   | NR_ES-HO-SPHEAT     |     4.6 | AT..SK (22) | 2019                |
| IMPNRGZ   | NR_ES-HR-SPHEAT     |     4.3 | AT..SK (22) | 2019                |
| IMPNRGZ   | R_ES-DH-WATHEAT     |     4.3 | CH..SK (11) | 2019                |
| IMPDEMZ   | IPL                 |     4.2 | CH..SI (5)  | 2019                |
| IMPNRGZ   | BIOSLU              |     3.8 | HR          | 2019                |
| IMPNRGZ   | BIOMUN              |     3.5 | HR          | 2019                |

## UC slack (IMPDUCZ)

| uc                           | side   |   total | regions     | periods         |
|:-----------------------------|:-------|--------:|:------------|:----------------|
| UC_VARU_CAP_EEPP_LIGNITE_TH  | +      |    73.9 | AT..SI (7)  | 2019..2060 (10) |
| UC_PHS-STG_DISCHLIMIT        | -      |    49.1 | AT..UK (21) | 2019            |
| UC_FORECASTHEAT              | -      |    44.6 | SE          | 2030..2050 (5)  |
| UC_AUCOALWITHOUTCCS          | -      |    39.3 | BG..SE (9)  | 2019..2050 (9)  |
| UCE_BASE-IMP-CALIB-MAX       | -      |    38.2 | MT,RO       | 2019,2020       |
| TUC_TRA_CAR_SMA              | +      |    33.6 | CH..UK (6)  | 2019            |
| UC_VARU_CAP_EEPP_COAL_TH     | +      |    27.8 | BG..IE (5)  | 2019..2060 (10) |
| TUC_TRA_CAR-GSL              | +      |    25.8 | BG..RO (8)  | 2019,2023,2025  |
| UC_VARU_CAP_EEPP_LIGNITE_TH  | -      |    22.6 | AT..RO (8)  | 2019,2020       |
| AU_ELC_HYPCAP                | -      |    17.7 | BG..SE (5)  | 2019..2060 (10) |
| UC_VARU_CAP_EEPP_COAL_TH     | -      |    16.0 | BG..RO (5)  | 2019,2020       |
| RCUC-LO_C_ES-SH-OF_HET       | +      |     9.7 | BE..SK (13) | 2019..2060 (10) |
| UC_INTERCONN_INV_MS_15PCT    | +      |     7.7 | IE          | 2030..2060 (6)  |
| UELC_UPSHARE-COALELC         | -      |     7.4 | BG          | 2019            |
| RCUC-LO_C_ES-SH-SS_HET       | +      |     5.8 | BG..SK (11) | 2019..2060 (10) |
| RCUC-LO_C_ES-SH-SL_HET       | +      |     5.8 | BE..SK (13) | 2019..2060 (10) |
| RCUC-LO_C_ES-SH-HO_HET       | +      |     4.8 | BE..SK (13) | 2019..2060 (10) |
| AU_NUC_CAPLIFEEXT            | -      |     4.0 | BG..SK (6)  | 2019..2060 (8)  |
| RCUC-LO_C_ES-SH-SR_HET       | +      |     3.5 | BG..SK (13) | 2019..2060 (10) |
| UC_NONDECRWINONCAP           | -      |     3.1 | AT..SE (16) | 2019            |
| RCUC-LO_C_ES-SH-HR_HET       | +      |     2.9 | BG..SK (13) | 2019..2060 (10) |
| TUC_ISTRUC_PUP-MEC           | +      |     1.9 | AT..UK (6)  | 2019            |
| UC_VARU_CAP_EEPP_NATGAS_CCGT | +      |     1.8 | LU          | 2019..2060 (10) |
| RCUC-LO_R_ES-CK-FL_ELC       | +      |     1.6 | FI..SK (8)  | 2019            |
| TUC_ISTRUC_ALU-HHE           | +      |     1.4 | BG..SE (8)  | 2019..2060 (7)  |

## New capacity in the first period (2019)

| prefix     |   processes |   capacity | regions     |
|:-----------|------------:|-----------:|:------------|
| TB_ELCHIG  |          41 |      100.1 | BG..UK (24) |
| TU_GASNAT  |          13 |    5,964.5 | AT..UK (19) |
| LOWAF_EEPP |           6 |      251.4 | AT..UK (27) |
| ELE_VAR    |           6 |      558.6 | AT..UK (31) |
| EVTRANS_H- |           2 |       40.3 | BG..RO (13) |
| NRBLDG-SHO |           2 |        2.2 | BE          |
| ICLADVPRO0 |           2 |        3.1 | DE..SE (5)  |
| BRF1_ETHAM |           1 |       53.7 | BG          |
| BRF1_ETHSU |           1 |       55.3 | IT          |
| COMHTH00   |           1 |        0.8 | BE..UK (12) |
| COMGEO00   |           1 |       16.4 | AT..UK (17) |
| COMLPG00   |           1 |      637.3 | AT..SK (25) |
| COMOIL00   |           1 |      186.4 | BE..SK (6)  |
| ELCGAS00   |           1 |      139.7 | AT..UK (22) |
| COMSOL00   |           1 |       15.5 | AT..SK (20) |
| ELE_CONS   |           1 |      618.7 | AT..UK (31) |
| ELCSOLCUR  |           1 |      111.3 | AT..UK (31) |
| EVTRANS_M- |           1 |       60.0 | BG..SI (14) |
| GI-BE-N1-L |           1 |        0.3 | BE,LU       |
| GI-CH-N1-I |           1 |        2.9 | CH,IT       |
| GI-DE-N1-A |           1 |        5.4 | AT,DE       |
| COMCOO200  |           1 |        0.1 | IE          |
| COMGAS00   |           1 |        0.1 | NO          |
| COMBIO00   |           1 |       69.1 | AT..UK (21) |
| COMCOA00   |           1 |       78.7 | BG..UK (15) |

## Energy produced and not used in 2019

| commodity       |   total | regions     |
|:----------------|--------:|:------------|
| NEU             | 4,043.8 | AT..UK (29) |
| IOI             | 3,509.7 | AT..UK (31) |
| ICH             | 1,824.4 | AT..UK (27) |
| AGR_AGR_FOR_FIS | 1,157.6 | AT..UK (30) |
| INM             |   598.2 | AT..UK (29) |
| AGRHET          |   554.4 | AT..UK (16) |
| GASNAT          |   550.6 | NO          |
| COACOK          |   428.6 | AT..UK (14) |
| ELCGAS          |   423.4 | NO          |
| AGRGAS          |   340.2 | NO          |
| INF             |   333.6 | AT..UK (22) |
| INDBLQ          |   304.9 | AT..UK (16) |
| COABRO          |   219.0 | BE..PT (8)  |
| GASBFG          |   207.6 | BE..UK (12) |
| RSDCOA          |   138.4 | BE,CH,HR,LU |
| COALIG          |   133.9 | BE..PT (6)  |
| SUPCOA          |   108.3 | CZ..UK (8)  |
| ELCCOL          |   104.6 | HR,IT       |
| GASCOG          |    75.1 | BE..UK (11) |
| COMBIO          |    23.3 | DE          |
| RSDGAS          |    14.3 | CZ,DK,RO    |
| RSDBIO          |    12.0 | UK          |
| BRFH2           |     9.2 | DE          |
| COMHET          |     6.1 | IS          |
| OILOTH          |     6.0 | BE          |
