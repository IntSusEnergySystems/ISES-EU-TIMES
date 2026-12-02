# JRC_NetZero_v5: what the solution leans on

Objective 42,986,976; discounted cost of the dummies: IMPNRGZ 66,652, IMPMATZ 8,907, IMPDEMZ 14,534, IMPDUCZ 386,798

## Dummy imports

| process   | commodity         |   total | regions     |   periods |
|:----------|:------------------|--------:|:------------|----------:|
| IMPNRGZ   | NR_ES-SL-SPHEAT   |     4.0 | BE,CH,HR,RO |      2019 |
| IMPNRGZ   | NR_ES-SS-SPHEAT   |     3.6 | BE,CH,HR,RO |      2019 |
| IMPNRGZ   | NR_ES-HR-SPHEAT   |     2.8 | CH..RO (5)  |      2019 |
| IMPNRGZ   | NR_ES-HR-COOK     |     2.6 | CH..RO (5)  |      2019 |
| IMPDEMZ   | IPH               |     2.6 | BE..NO (6)  |      2019 |
| IMPMATZ   | MPPPUP            |     2.3 | AT..SK (6)  |      2019 |
| IMPNRGZ   | ELCBFT            |     2.3 | NO          |      2060 |
| IMPNRGZ   | NR_ES-OF-SPHEAT   |     2.0 | BE,CH,HR    |      2019 |
| IMPNRGZ   | R_ES-DH-70-SPHEAT |     1.7 | CY,HR       |      2019 |
| IMPNRGZ   | R_ES-DH-SPHEAT    |     1.7 | CY,HR       |      2019 |
| IMPNRGZ   | R_ES-FL-SPHEAT    |     1.5 | CY,HR       |      2019 |
| IMPNRGZ   | NR_ES-OF-COOK     |     1.4 | BE..RO (5)  |      2019 |
| IMPMATZ   | MISRIR            |     1.3 | IT          |      2019 |
| IMPNRGZ   | R_ES-SD-SPHEAT    |     1.3 | CY,HR       |      2019 |
| IMPNRGZ   | NR_ES-SR-SPHEAT   |     1.2 | BE..RO (5)  |      2019 |
| IMPNRGZ   | R_ES-FL-COOK      |     1.2 | CY..SK (7)  |      2019 |
| IMPNRGZ   | NR_ES-HO-SPHEAT   |     1.2 | BE,CH,HR,RO |      2019 |
| IMPNRGZ   | GASCOG            |     0.9 | RO          |      2019 |
| IMPNRGZ   | NR_ES-SL-COOK     |     0.7 | BE..RO (5)  |      2019 |
| IMPNRGZ   | NR_ES-SS-COOK     |     0.5 | BE..RO (5)  |      2019 |
| IMPNRGZ   | R_ES-DH-COOK      |     0.5 | CY..SK (7)  |      2019 |
| IMPNRGZ   | IOIPRC            |     0.4 | HR          |      2019 |
| IMPNRGZ   | R_ES-DH-WATHEAT   |     0.4 | CY,EL,HR    |      2019 |
| IMPNRGZ   | R_ES-SD-COOK      |     0.4 | CY..SK (7)  |      2019 |
| IMPNRGZ   | NR_ES-SR-COOK     |     0.4 | BE..RO (5)  |      2019 |

## UC slack (IMPDUCZ)

| uc                            | side   |   total | regions     | periods             |
|:------------------------------|:-------|--------:|:------------|:--------------------|
| AU_ELC_HYRCAP                 | -      |    73.5 | BG..SI (15) | 2019..2060 (10)     |
| UC_INTERCONN_INV_MS_15PCT     | +      |    12.4 | IE          | 2030..2060 (6)      |
| AU_NUC_CAPLIFEEXT             | -      |     5.2 | BG..SK (7)  | 2019..2060 (10)     |
| TUC_ISTRUC_ALU-HHE            | +      |     5.2 | BG..SE (10) | 2019..2060 (10)     |
| TUC_ISTRUC_PUP-MEC            | +      |     3.7 | AT..UK (14) | 2019,2050,2060      |
| UC_VARU_CAP_EEPP_NATGAS_OCGT  | +      |     3.4 | DE..RO (6)  | 2019                |
| UC_NONDECRWINONCAP            | -      |     3.1 | AT..SE (16) | 2019                |
| AU_ELC_HYLCAP_LC              | -      |     2.7 | BE,SK       | 2019..2060 (10)     |
| TUC_MINSHAREOFCENELCININDELC  | +      |     2.7 | CH,LT       | 2019,2020           |
| TUC_ISTRUC_ALU-ANO            | +      |     2.4 | BG..UK (8)  | 2030..2060 (6)      |
| AU_ELC_WONCAP_H               | -      |     1.2 | BE..LU (7)  | 2020,2023,2025,2030 |
| S_ICHM                        | -      |     0.9 | FI          | 2019                |
| AU_ELC_WONCAP_M               | -      |     0.9 | BE..HR (5)  | 2020                |
| TUC_TRA_CAR-LPG               | -      |     0.8 | UK          | 2019                |
| UC_VARU_CAP_EEPP_COAL_TH      | +      |     0.7 | HR          | 2019                |
| UC_VARU_ACT_EEPP_HFO_TH       | +      |     0.5 | HR          | 2019                |
| UC_VARU_CAP_EEPP_NATGAS_CCGT  | +      |     0.4 | LU          | 2019                |
| UC_VARI_UTILISATION_BASE      | +      |     0.4 | CY          | 2019                |
| TUC_TRA_BUS-LPG               | -      |     0.3 | UK          | 2019                |
| S_INMM                        | -      |     0.2 | FI          | 2019                |
| UC_TRABATCHGSTN_LNKTO_EVS_PIH | -      |     0.2 | BE..SI (7)  | 2020                |
| UC_VARU_CAP_EEPP_HFO_TH       | +      |     0.1 | DE,ES,FI    | 2019                |
| TUC_TRA_LCV-LPG               | -      |     0.1 | UK          | 2019                |
| UC_VARI_UTILISATION_PEAK      | +      |     0.1 | HR          | 2019                |
| AU_ELC_HYLCAP_SC              | -      |     0.1 | NL          | 2050,2060           |

## New capacity in the first period (2019)

| prefix     |   processes |   capacity | regions     |
|:-----------|------------:|-----------:|:------------|
| TB_ELCHIG  |          41 |      100.1 | BG..UK (24) |
| TU_GASNAT  |          19 |    4,752.8 | AT..UK (21) |
| ELE_VAR    |           8 |      512.7 | AT..UK (31) |
| LOWAF_EEPP |           6 |      311.1 | AT..UK (27) |
| NRBLDG-SHO |           2 |        2.2 | BE          |
| EVTRANS_H- |           2 |       35.1 | EE..SI (11) |
| AGRGAS00   |           1 |       45.8 | AT..UK (17) |
| BRF1_TRANS |           1 |       31.6 | FR          |
| COMBIO00   |           1 |       45.6 | AT..UK (23) |
| COMOIL00   |           1 |      127.3 | CH,DE,NL    |
| COMLPG00   |           1 |    1,190.2 | AT..SK (26) |
| COMSOL00   |           1 |        5.4 | AT..SK (18) |
| CRUSHING   |           1 |    7,963.2 | AT..UK (17) |
| COMGEO00   |           1 |       23.4 | AT..UK (17) |
| COMHTH00   |           1 |        0.8 | BE..UK (19) |
| COMCOA00   |           1 |       58.3 | BG..UK (15) |
| COMGAS00   |           1 |        0.2 | MT,NO       |
| EVTRANS_M- |           1 |       55.2 | CH..SI (10) |
| ELE_CONS   |           1 |      595.5 | AT..UK (31) |
| ELCGAS00   |           1 |       92.5 | CZ..UK (14) |
| ELCSOLCUR  |           1 |       53.8 | AT..SI (25) |
| NGASTOR-LU |           1 |        1.0 | LU          |
| IISFINPRO0 |           1 |       24.2 | AT..UK (24) |
| INDGAS00   |           1 |       12.4 | AT..SK (18) |
| NGASTOR-CH |           1 |       17.0 | CH          |

## Energy produced and not used in 2019

| commodity       |   total | regions     |
|:----------------|--------:|:------------|
| NEU             | 4,043.8 | AT..UK (29) |
| IOI             | 3,509.7 | AT..UK (31) |
| ICH             | 1,824.4 | AT..UK (27) |
| AGR_AGR_FOR_FIS | 1,157.6 | AT..UK (30) |
| RSDCOA          |   713.3 | BG..RO (7)  |
| ELCGAS          |   611.5 | NO          |
| AGRGAS          |   610.2 | NO          |
| INM             |   598.2 | AT..UK (29) |
| ELCCOL          |   433.4 | AT..SI (9)  |
| SUPCOA          |   372.0 | CZ..UK (12) |
| INF             |   333.6 | AT..UK (22) |
| COACOK          |   318.0 | CZ..UK (11) |
| AGRHET          |   308.6 | CY..UK (11) |
| GASNAT          |   308.1 | NO          |
| GASBFG          |   280.9 | AT..UK (14) |
| SUPGAS          |   111.1 | NO          |
| GASCOG          |    60.8 | BE..UK (10) |
| COABRO          |    45.6 | AT..SI (7)  |
| INDBLQ          |    39.5 | AT..RO (5)  |
| INDHH2          |    13.8 | DE          |
| COALIG          |     4.1 | BE,CH       |
| COMHET          |     1.1 | IS          |
