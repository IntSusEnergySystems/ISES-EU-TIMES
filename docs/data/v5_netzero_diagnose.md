# JRC_NetZero_v5: what the solution leans on

Objective 42,786,936; discounted cost of the dummies: IMPNRGZ 80,218, IMPMATZ 20,509, IMPDEMZ 15,081, IMPDUCZ 125,503

## Dummy imports

| process   | commodity         |   total | regions     |   periods |
|:----------|:------------------|--------:|:------------|----------:|
| IMPMATZ   | MISBFS            |     6.3 | BG..SI (16) |      2019 |
| IMPNRGZ   | NR_ES-OF-SPHEAT   |     5.8 | BE,CH,HR,IS |      2019 |
| IMPNRGZ   | ELCLOW            |     5.0 | IS          |      2019 |
| IMPNRGZ   | NR_ES-HR-SPHEAT   |     3.5 | CH..RO (6)  |      2019 |
| IMPNRGZ   | NR_ES-HR-COOK     |     2.6 | CH..RO (6)  |      2019 |
| IMPDEMZ   | IPH               |     2.6 | BE..NO (6)  |      2019 |
| IMPMATZ   | MPPPUP            |     2.4 | AT..SK (7)  |      2019 |
| IMPNRGZ   | ELCBFT            |     2.3 | NO          |      2060 |
| IMPNRGZ   | NR_ES-SL-SPHEAT   |     1.8 | BE..RO (5)  |      2019 |
| IMPNRGZ   | R_ES-DH-SPHEAT    |     1.7 | CY,HR       |      2019 |
| IMPNRGZ   | R_ES-DH-70-SPHEAT |     1.7 | CY,HR       |      2019 |
| IMPNRGZ   | NR_ES-SR-SPHEAT   |     1.5 | BE..RO (6)  |      2019 |
| IMPNRGZ   | R_ES-FL-SPHEAT    |     1.5 | CY,HR       |      2019 |
| IMPNRGZ   | NR_ES-OF-COOK     |     1.5 | BE..RO (6)  |      2019 |
| IMPNRGZ   | NR_ES-SS-SPHEAT   |     1.4 | BE..RO (5)  |      2019 |
| IMPNRGZ   | R_ES-FL-COOK      |     1.4 | CY..SK (8)  |      2019 |
| IMPNRGZ   | R_ES-SD-SPHEAT    |     1.4 | CY,HR       |      2019 |
| IMPMATZ   | MISRIR            |     1.3 | IT          |      2019 |
| IMPNRGZ   | NR_ES-HO-SPHEAT   |     1.2 | BE..RO (5)  |      2019 |
| IMPNRGZ   | INDCOG            |     0.9 | RO          |      2019 |
| IMPNRGZ   | NR_ES-SL-COOK     |     0.8 | BE..RO (6)  |      2019 |
| IMPNRGZ   | R_ES-DH-COOK      |     0.6 | CY..SK (8)  |      2019 |
| IMPNRGZ   | R_ES-DH-WATHEAT   |     0.5 | CY,EL,HR,IS |      2019 |
| IMPNRGZ   | R_ES-SD-COOK      |     0.5 | CY..SK (8)  |      2019 |
| IMPNRGZ   | NR_ES-SS-COOK     |     0.5 | BE..RO (6)  |      2019 |

## UC slack (IMPDUCZ)

| uc                            | side   |   total | regions     | periods             |
|:------------------------------|:-------|--------:|:------------|:--------------------|
| UC_INTERCONN_INV_MS_15PCT     | +      |    12.4 | IE          | 2030..2060 (6)      |
| AU_NUC_CAPLIFEEXT             | -      |     5.2 | BG..SK (7)  | 2019..2060 (10)     |
| TUC_ISTRUC_ALU-HHE            | +      |     5.2 | BG..SE (10) | 2019..2060 (10)     |
| TUC_ISTRUC_PUP-MEC            | +      |     3.8 | AT..UK (14) | 2019,2050,2060      |
| UC_VARU_CAP_EEPP_NATGAS_OCGT  | +      |     3.4 | DE..RO (6)  | 2019                |
| UC_NONDECRWINONCAP            | -      |     3.1 | AT..SE (16) | 2019                |
| TUC_MINSHAREOFCENELCININDELC  | +      |     2.7 | CH,LT       | 2019,2020           |
| TUC_ISTRUC_ALU-ANO            | +      |     2.4 | BG..UK (8)  | 2030..2060 (6)      |
| AU_ELC_WONCAP_H               | -      |     1.2 | BE..LU (7)  | 2020,2023,2025,2030 |
| S_ICHM                        | -      |     0.9 | FI          | 2019                |
| AU_ELC_WONCAP_M               | -      |     0.9 | BE..HR (5)  | 2020                |
| UC_VARI_UTILISATION_BASE      | +      |     0.8 | CY,HR       | 2019                |
| TUC_TRA_CAR-LPG               | -      |     0.8 | UK          | 2019                |
| UC_VARU_CAP_EEPP_COAL_TH      | +      |     0.7 | HR          | 2019                |
| UC_VARU_ACT_EEPP_HFO_TH       | +      |     0.5 | HR          | 2019                |
| UC_VARU_CAP_EEPP_NATGAS_CCGT  | +      |     0.4 | LU          | 2019                |
| TUC_TRA_BUS-LPG               | -      |     0.3 | UK          | 2019                |
| S_INMM                        | -      |     0.2 | FI          | 2019                |
| UC_TRABATCHGSTN_LNKTO_EVS_PIH | -      |     0.2 | BE..SI (7)  | 2020                |
| UC_VARI_UTILISATION_PEAK      | +      |     0.2 | HR          | 2019                |
| UC_VARU_CAP_EEPP_HFO_TH       | +      |     0.1 | DE,ES,FI    | 2019                |
| UC_VARU_ACT_EEPP_NATGAS_CCGT  | +      |     0.1 | HR          | 2019                |
| TUC_TRA_LCV-LPG               | -      |     0.1 | UK          | 2019                |
| AU_ELC_HYLCAP_SC              | -      |     0.1 | NL          | 2050,2060           |
| TUC_TRA_CAR_SMA               | +      |     0.1 | MT,RO       | 2019                |

## New capacity in the first period (2019)

| prefix     |   processes |   capacity | regions     |
|:-----------|------------:|-----------:|:------------|
| TB_ELCHIG  |          41 |      100.1 | BG..UK (24) |
| TU_GASNAT  |          19 |    4,862.0 | AT..UK (21) |
| ELE_VAR    |           8 |      515.0 | AT..UK (31) |
| LOWAF_EEPP |           6 |      312.1 | AT..UK (27) |
| NRBLDG-SHO |           2 |        2.2 | BE          |
| EVTRANS_H- |           2 |       34.7 | EE..SI (11) |
| AGRGAS00   |           1 |       40.8 | AT..UK (17) |
| BRF1_TRANS |           1 |       31.1 | FR          |
| COMBIO00   |           1 |       45.8 | AT..UK (23) |
| COMOIL00   |           1 |      129.3 | CH,DE,NL    |
| COMLPG00   |           1 |    1,188.0 | AT..SK (26) |
| COMSOL00   |           1 |        6.6 | AT..SK (18) |
| CRUSHING   |           1 |    7,962.8 | AT..UK (17) |
| COMGEO00   |           1 |       23.4 | AT..UK (17) |
| COMHTH00   |           1 |        0.8 | BE..UK (19) |
| COMCOA00   |           1 |       65.1 | BG..UK (15) |
| COMGAS00   |           1 |        0.2 | MT,NO       |
| EVTRANS_M- |           1 |       55.0 | CH..SI (9)  |
| ELE_CONS   |           1 |      591.0 | AT..UK (31) |
| ELCGAS00   |           1 |       89.9 | CZ..UK (14) |
| ELCSOLCUR  |           1 |       53.7 | AT..SI (22) |
| NGASTOR-LU |           1 |        1.1 | LU          |
| IISFINPRO0 |           1 |       24.2 | AT..UK (24) |
| INDGAS00   |           1 |       12.4 | AT..SK (18) |
| NGASTOR-CH |           1 |       17.2 | CH          |

## Energy produced and not used in 2019

| commodity       |   total | regions     |
|:----------------|--------:|:------------|
| NEU             | 4,043.8 | AT..UK (29) |
| IOI             | 3,509.7 | AT..UK (31) |
| ICH             | 1,824.4 | AT..UK (27) |
| AGR_AGR_FOR_FIS | 1,157.6 | AT..UK (30) |
| RSDCOA          |   692.8 | BG..RO (7)  |
| INM             |   598.2 | AT..UK (29) |
| ELCGAS          |   568.3 | NO          |
| AGRGAS          |   540.9 | NO          |
| ELCCOL          |   444.6 | AT..SE (8)  |
| SUPCOA          |   433.5 | CZ..UK (12) |
| INF             |   333.6 | AT..UK (22) |
| AGRHET          |   321.2 | CY..UK (11) |
| COACOK          |   292.9 | CZ..UK (11) |
| GASNAT          |   280.0 | NO          |
| GASBFG          |   262.9 | AT..UK (14) |
| SUPGAS          |   187.1 | NO          |
| GASCOG          |    57.0 | BE..UK (11) |
| COABRO          |    56.6 | AT..SI (8)  |
| INDBLQ          |    39.5 | AT..RO (5)  |
| INDHH2          |    13.8 | DE          |
| COMCOA          |     8.3 | CZ          |
| COALIG          |     6.9 | BE,CH,IS    |
| AGRCOA          |     3.0 | CZ          |
| ELCCOH          |     1.5 | CZ          |
| COMHET          |     1.2 | IS          |
