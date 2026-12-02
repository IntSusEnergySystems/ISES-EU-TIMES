# JRC_BAU_v5: what the solution leans on

Objective 37,954,133; discounted cost of the dummies: IMPNRGZ 64,352, IMPMATZ 8,266, IMPDEMZ 12,210, IMPDUCZ 327,128

## Dummy imports

| process   | commodity         |   total | regions     |   periods |
|:----------|:------------------|--------:|:------------|----------:|
| IMPNRGZ   | NR_ES-SL-SPHEAT   |     3.9 | BE,CH,HR,RO |      2019 |
| IMPNRGZ   | NR_ES-HR-SPHEAT   |     3.4 | CH..RO (5)  |      2019 |
| IMPNRGZ   | NR_ES-SS-SPHEAT   |     3.1 | BE,CH,HR,RO |      2019 |
| IMPNRGZ   | NR_ES-HR-COOK     |     2.6 | CH..RO (5)  |      2019 |
| IMPMATZ   | MPPPUP            |     2.4 | AT..SK (6)  |      2019 |
| IMPDEMZ   | IPH               |     2.1 | BE..NO (6)  |      2019 |
| IMPNRGZ   | NR_ES-HO-SPHEAT   |     1.9 | BE,CH,HR,RO |      2019 |
| IMPNRGZ   | R_ES-DH-70-SPHEAT |     1.7 | CY,HR       |      2019 |
| IMPNRGZ   | R_ES-DH-SPHEAT    |     1.6 | CY,HR       |      2019 |
| IMPNRGZ   | R_ES-FL-SPHEAT    |     1.6 | CY,HR       |      2019 |
| IMPNRGZ   | NR_ES-SR-SPHEAT   |     1.5 | BE..RO (5)  |      2019 |
| IMPNRGZ   | NR_ES-OF-COOK     |     1.4 | BE..RO (5)  |      2019 |
| IMPNRGZ   | R_ES-SD-SPHEAT    |     1.4 | CY,HR       |      2019 |
| IMPMATZ   | MISRIR            |     1.3 | IT          |      2019 |
| IMPNRGZ   | R_ES-FL-COOK      |     1.2 | CY..SK (7)  |      2019 |
| IMPNRGZ   | NR_ES-OF-SPHEAT   |     1.2 | BE,HR       |      2019 |
| IMPNRGZ   | R_ES-DH-WATHEAT   |     1.1 | CY,EL,HR    |      2019 |
| IMPNRGZ   | INDCOG            |     0.9 | RO          |      2019 |
| IMPNRGZ   | NR_ES-SL-COOK     |     0.7 | BE..RO (5)  |      2019 |
| IMPNRGZ   | R_ES-SD-WATHEAT   |     0.7 | CY,EL,HR    |      2019 |
| IMPNRGZ   | NR_ES-SS-COOK     |     0.5 | BE..RO (5)  |      2019 |
| IMPNRGZ   | R_ES-DH-COOK      |     0.5 | CY..SK (7)  |      2019 |
| IMPNRGZ   | IOIPRC            |     0.4 | HR          |      2019 |
| IMPNRGZ   | R_ES-FL-WATHEAT   |     0.4 | HR          |      2019 |
| IMPNRGZ   | R_ES-SD-COOK      |     0.4 | CY..SK (7)  |      2019 |

## UC slack (IMPDUCZ)

| uc                            | side   |   total | regions     | periods             |
|:------------------------------|:-------|--------:|:------------|:--------------------|
| AU_ELC_HYRCAP                 | -      |    73.5 | BG..SI (15) | 2019..2060 (10)     |
| UC_INTERCONN_INV_MS_15PCT     | +      |     7.6 | IE          | 2030..2060 (6)      |
| AU_NUC_CAPLIFEEXT             | -      |     3.8 | BG..SK (5)  | 2019..2060 (9)      |
| UC_NONDECRWINONCAP            | -      |     3.1 | AT..SE (16) | 2019                |
| AU_ELC_HYLCAP_LC              | -      |     2.7 | BE,SK       | 2019..2060 (10)     |
| TUC_MINSHAREOFCENELCININDELC  | +      |     2.5 | CH,LT       | 2019,2020,2023      |
| AU_ELC_WONCAP_H               | -      |     1.2 | BE..LU (7)  | 2020,2023,2025,2030 |
| S_ICHM                        | -      |     0.9 | FI          | 2019                |
| AU_ELC_WONCAP_M               | -      |     0.9 | BE..HR (5)  | 2020                |
| TUC_TRA_CAR-LPG               | -      |     0.8 | UK          | 2019                |
| UC_VARU_CAP_EEPP_COAL_TH      | +      |     0.6 | HR          | 2019                |
| UC_VARI_UTILISATION_BASE      | +      |     0.5 | CY          | 2019                |
| UC_VARU_CAP_EEPP_NATGAS_CCGT  | +      |     0.4 | LU          | 2019                |
| TUC_ISTRUC_ALU-HHE            | +      |     0.4 | BG,CH,PL    | 2020,2030,2045,2050 |
| UC_VARU_ACT_EEPP_HFO_TH       | +      |     0.4 | HR          | 2019                |
| TUC_TRA_BUS-LPG               | -      |     0.3 | UK          | 2019                |
| S_INMM                        | -      |     0.2 | FI          | 2019                |
| UC_TRABATCHGSTN_LNKTO_EVS_PIH | -      |     0.2 | BE..SI (7)  | 2020                |
| UC_VARU_CAP_EEPP_HFO_TH       | +      |     0.1 | FI          | 2019                |
| TUC_TRA_LCV-LPG               | -      |     0.1 | UK          | 2019                |
| TUC_ISTRUC_PUP-MEC            | +      |     0.1 | CH          | 2019                |
| TUC_TRA_CAR_SMA               | +      |     0.1 | MT,RO       | 2019                |
| UC_VARU_CAP_EEPP_NATGAS_OCGT  | +      |     0.1 | LU          | 2019                |
| UC_NONDECRSOLCAP              | -      |     0.0 | AT..NL (6)  | 2019                |
| TUC_ISTRUC_PUP-CHE            | +      |     0.0 | BE          | 2019                |

## New capacity in the first period (2019)

| prefix     |   processes |   capacity | regions     |
|:-----------|------------:|-----------:|:------------|
| TB_ELCHIG  |          41 |      100.1 | BG..UK (24) |
| TU_GASNAT  |          14 |    3,620.2 | AT..UK (21) |
| ELE_VAR    |           6 |      510.6 | AT..UK (31) |
| LOWAF_EEPP |           6 |      327.0 | AT..UK (27) |
| NRBLDG-SHO |           2 |        2.2 | BE          |
| EVTRANS_H- |           2 |       35.1 | EE..SI (11) |
| AGRGAS00   |           1 |       63.7 | AT..UK (17) |
| COMBIO00   |           1 |       53.6 | AT..UK (23) |
| COMCOA00   |           1 |       61.5 | BG..UK (15) |
| COMSOL00   |           1 |       15.6 | AT..SK (20) |
| COMOIL00   |           1 |      159.7 | BE..UK (6)  |
| CRUSHING   |           1 |    7,903.9 | AT..UK (17) |
| ELCGAS00   |           1 |       86.2 | BE..NO (8)  |
| COMHTH00   |           1 |        0.8 | BE..UK (19) |
| COMLPG00   |           1 |      516.9 | AT..SK (26) |
| COMGAS00   |           1 |        0.2 | MT,NO       |
| COMGEO00   |           1 |       23.4 | AT..UK (17) |
| IISFINPRO0 |           1 |       36.6 | AT..UK (24) |
| EVTRANS_M- |           1 |       54.4 | CH..SI (10) |
| ELCSOLCUR  |           1 |       65.8 | AT..UK (31) |
| ELE_CONS   |           1 |      602.2 | AT..UK (31) |
| NGASTOR-SI |           1 |        0.3 | SI          |
| INDGAS00   |           1 |        9.5 | AT..SI (15) |
| NGASTOR-CH |           1 |       23.9 | CH          |
| NGASTOR-LU |           1 |        1.8 | LU          |

## Energy produced and not used in 2019

| commodity       |   total | regions     |
|:----------------|--------:|:------------|
| NEU             | 4,043.8 | AT..UK (29) |
| IOI             | 3,509.7 | AT..UK (31) |
| ICH             | 1,824.4 | AT..UK (27) |
| AGR_AGR_FOR_FIS | 1,157.6 | AT..UK (30) |
| ELCGAS          |   748.8 | NO          |
| AGRGAS          |   712.7 | NO          |
| GASNAT          |   668.5 | NO          |
| INM             |   598.2 | AT..UK (29) |
| COACOK          |   368.8 | CZ..UK (10) |
| INF             |   333.6 | AT..UK (22) |
| AGRHET          |   237.2 | BE..UK (12) |
| GASBFG          |   189.5 | BE..UK (13) |
| SUPCOA          |   185.8 | CZ..UK (9)  |
| COABRO          |   112.6 | BE..SE (9)  |
| COALIG          |    90.6 | BE..PT (7)  |
| RSDCOA          |    63.0 | CH,HR,LU    |
| GASCOG          |    46.1 | BE..UK (10) |
| INDBLQ          |    34.9 | FR,HU,RO    |
| SUPGAS          |    23.8 | NO          |
| INDHH2          |    13.8 | DE          |
| ELCCOL          |    10.4 | HR,SE       |
| COMHET          |     2.2 | IS          |
