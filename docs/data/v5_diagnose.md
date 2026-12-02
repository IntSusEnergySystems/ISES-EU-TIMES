# JRC_BAU_v5: what the solution leans on

Objective 37,745,735; discounted cost of the dummies: IMPNRGZ 80,523, IMPMATZ 19,720, IMPDEMZ 12,368, IMPDUCZ 63,627

## Dummy imports

| process   | commodity         |   total | regions     |   periods |
|:----------|:------------------|--------:|:------------|----------:|
| IMPMATZ   | MISBFS            |     6.3 | BG..SI (16) |      2019 |
| IMPNRGZ   | NR_ES-OF-SPHEAT   |     6.2 | BE..RO (5)  |      2019 |
| IMPNRGZ   | ELCLOW            |     5.1 | IS          |      2019 |
| IMPNRGZ   | NR_ES-HR-COOK     |     2.6 | CH..RO (6)  |      2019 |
| IMPMATZ   | MPPPUP            |     2.4 | AT..SK (6)  |      2019 |
| IMPNRGZ   | R_ES-DH-WATHEAT   |     2.3 | CY,EL,HR,IS |      2019 |
| IMPNRGZ   | NR_ES-HO-SPHEAT   |     2.1 | BE..RO (5)  |      2019 |
| IMPNRGZ   | NR_ES-SL-SPHEAT   |     2.1 | BE..RO (5)  |      2019 |
| IMPDEMZ   | IPH               |     2.1 | BE..NO (6)  |      2019 |
| IMPNRGZ   | NR_ES-HR-SPHEAT   |     2.1 | CH..LT (5)  |      2019 |
| IMPNRGZ   | NR_ES-SS-SPHEAT   |     1.8 | BE..RO (5)  |      2019 |
| IMPNRGZ   | R_ES-DH-70-SPHEAT |     1.7 | CY,HR       |      2019 |
| IMPNRGZ   | R_ES-DH-SPHEAT    |     1.7 | CY,HR       |      2019 |
| IMPNRGZ   | R_ES-FL-SPHEAT    |     1.5 | CY,HR       |      2019 |
| IMPNRGZ   | NR_ES-OF-COOK     |     1.5 | BE..RO (6)  |      2019 |
| IMPNRGZ   | R_ES-SD-SPHEAT    |     1.4 | CY,HR       |      2019 |
| IMPNRGZ   | R_ES-FL-COOK      |     1.4 | CY..SK (8)  |      2019 |
| IMPMATZ   | MISRIR            |     1.3 | IT          |      2019 |
| IMPNRGZ   | R_ES-SD-WATHEAT   |     1.0 | CY,EL,HR,IS |      2019 |
| IMPNRGZ   | INDCOG            |     0.9 | RO          |      2019 |
| IMPNRGZ   | NR_ES-SR-SPHEAT   |     0.8 | BE..RO (6)  |      2019 |
| IMPNRGZ   | NR_ES-SL-COOK     |     0.8 | BE..RO (6)  |      2019 |
| IMPNRGZ   | R_ES-FL-WATHEAT   |     0.7 | HR,IS       |      2019 |
| IMPNRGZ   | R_ES-DH-COOK      |     0.6 | CY..SK (8)  |      2019 |
| IMPNRGZ   | NR_ES-SS-COOK     |     0.5 | BE..RO (6)  |      2019 |

## UC slack (IMPDUCZ)

| uc                            | side   |   total | regions     | periods             |
|:------------------------------|:-------|--------:|:------------|:--------------------|
| UC_INTERCONN_INV_MS_15PCT     | +      |     7.5 | IE          | 2030..2060 (6)      |
| AU_NUC_CAPLIFEEXT             | -      |     3.8 | BG..SK (5)  | 2019..2060 (9)      |
| UC_NONDECRWINONCAP            | -      |     3.1 | AT..SE (16) | 2019                |
| TUC_MINSHAREOFCENELCININDELC  | +      |     2.5 | CH,LT       | 2019,2020,2023      |
| AU_ELC_WONCAP_H               | -      |     1.2 | BE..LU (7)  | 2020,2023,2025,2030 |
| S_ICHM                        | -      |     0.9 | FI          | 2019                |
| AU_ELC_WONCAP_M               | -      |     0.9 | BE..HR (5)  | 2020                |
| TUC_TRA_CAR-LPG               | -      |     0.8 | UK          | 2019                |
| UC_VARU_CAP_EEPP_COAL_TH      | +      |     0.6 | HR          | 2019                |
| UC_VARU_CAP_EEPP_NATGAS_CCGT  | +      |     0.4 | LU          | 2019                |
| UC_VARU_ACT_EEPP_HFO_TH       | +      |     0.4 | HR          | 2019                |
| UC_VARI_UTILISATION_PEAK      | +      |     0.3 | HR,LU       | 2019                |
| TUC_ISTRUC_ALU-HHE            | +      |     0.3 | BG,CH,NL,PL | 2020..2060 (5)      |
| TUC_TRA_BUS-LPG               | -      |     0.3 | UK          | 2019                |
| S_INMM                        | -      |     0.2 | FI          | 2019                |
| UC_TRABATCHGSTN_LNKTO_EVS_PIH | -      |     0.2 | BE..SI (7)  | 2020                |
| TUC_TRA_LCV-LPG               | -      |     0.1 | UK          | 2019                |
| TUC_ISTRUC_PUP-MEC            | +      |     0.1 | CH          | 2019                |
| TUC_TRA_CAR_SMA               | +      |     0.1 | MT,RO       | 2019                |
| UC_VARU_CAP_EEPP_NATGAS_OCGT  | +      |     0.1 | LU          | 2019                |
| UC_NONDECRSOLCAP              | -      |     0.0 | AT..NL (6)  | 2019                |
| TUC_ISTRUC_PUP-CHE            | +      |     0.0 | BE          | 2019                |
| TUC_TRA_CAR-CNG               | -      |     0.0 | CH          | 2019                |
| TUC_TRA_BUS-CNG               | -      |     0.0 | CH          | 2019                |
| RCUC-LO_R_ES-SH-DH-70_HET     | +      |     0.0 | PT          | 2023                |

## New capacity in the first period (2019)

| prefix     |   processes |   capacity | regions     |
|:-----------|------------:|-----------:|:------------|
| TB_ELCHIG  |          41 |      100.1 | BG..UK (24) |
| TU_GASNAT  |          14 |    3,615.4 | AT..UK (21) |
| ELE_VAR    |           6 |      505.1 | AT..UK (31) |
| LOWAF_EEPP |           6 |      326.9 | AT..UK (27) |
| NRBLDG-SHO |           2 |        2.2 | BE          |
| EVTRANS_H- |           2 |       34.6 | EE..SI (11) |
| AGRGAS00   |           1 |       55.3 | AT..UK (17) |
| COMBIO00   |           1 |       53.6 | AT..UK (23) |
| COMCOA00   |           1 |       61.5 | BG..UK (15) |
| COMSOL00   |           1 |       15.6 | AT..SK (20) |
| COMOIL00   |           1 |      159.8 | BE..UK (6)  |
| CRUSHING   |           1 |    7,904.9 | AT..UK (17) |
| ELCGAS00   |           1 |       84.8 | BE..PT (8)  |
| COMHTH00   |           1 |        0.8 | BE..UK (19) |
| COMLPG00   |           1 |      540.4 | AT..SK (26) |
| COMGAS00   |           1 |        0.2 | MT,NO       |
| COMGEO00   |           1 |       23.4 | AT..UK (17) |
| IISFINPRO0 |           1 |       36.6 | AT..UK (24) |
| EVTRANS_M- |           1 |       54.1 | CH..SI (9)  |
| ELCSOLCUR  |           1 |       66.2 | AT..UK (31) |
| ELE_CONS   |           1 |      602.8 | AT..UK (31) |
| NGASTOR-SI |           1 |        0.1 | SI          |
| INDGAS00   |           1 |        9.5 | AT..SI (15) |
| NGASTOR-CH |           1 |       23.9 | CH          |
| NGASTOR-LU |           1 |        1.7 | LU          |

## Energy produced and not used in 2019

| commodity       |   total | regions     |
|:----------------|--------:|:------------|
| NEU             | 4,043.8 | AT..UK (29) |
| IOI             | 3,509.7 | AT..UK (31) |
| ICH             | 1,824.4 | AT..UK (27) |
| AGR_AGR_FOR_FIS | 1,157.6 | AT..UK (30) |
| GASNAT          | 1,098.6 | NO          |
| INM             |   598.2 | AT..UK (29) |
| ELCGAS          |   583.5 | NO          |
| AGRGAS          |   476.0 | NO          |
| COACOK          |   385.7 | CZ..UK (10) |
| INF             |   333.6 | AT..UK (22) |
| AGRHET          |   262.9 | BE..UK (12) |
| GASBFG          |   193.4 | BE..UK (13) |
| SUPCOA          |   163.2 | CZ..UK (9)  |
| COABRO          |   113.2 | BE..SE (9)  |
| COALIG          |    90.4 | BE..PT (7)  |
| RSDCOA          |    65.5 | CH,HR,LU    |
| GASCOG          |    48.1 | BE..UK (10) |
| INDBLQ          |    34.9 | FR,HU,RO    |
| INDHH2          |    13.8 | DE          |
| ELCCOL          |    11.7 | HR,SE       |
| SUPGAS          |     6.7 | NO          |
| COMHET          |     2.2 | IS          |
