# JRC_BAU_v5: what the solution leans on

Objective 38,102,595; discounted cost of the dummies: IMPNRGZ 421,892, IMPMATZ 5,797, IMPDEMZ 13,786, IMPDUCZ 64,486

## Dummy imports

| process   | commodity           |   total | regions     |   periods |
|:----------|:--------------------|--------:|:------------|----------:|
| IMPNRGZ   | R_ES-DH-SPHEAT      |    54.3 | CY..SI (10) |      2019 |
| IMPNRGZ   | R_ES-SD-SPHEAT      |    40.2 | CY..SI (11) |      2019 |
| IMPNRGZ   | R_ES-FL-SPHEAT      |    36.5 | CY..SI (11) |      2019 |
| IMPNRGZ   | R_ES-DH-70-SPHEAT   |    35.3 | CY..SI (11) |      2019 |
| IMPNRGZ   | R_ES-SD-COOK        |    11.3 | CY..UK (13) |      2019 |
| IMPNRGZ   | R_ES-DH-SPHEAT-I    |     7.7 | FI,MT,NO    |      2019 |
| IMPNRGZ   | R_ES-DH-70-SPHEAT-I |     6.2 | FI,MT       |      2019 |
| IMPNRGZ   | R_ES-FL-COOK        |     5.3 | CY..UK (13) |      2019 |
| IMPNRGZ   | R_ES-SD-SPHEAT-I    |     5.0 | FI,MT       |      2019 |
| IMPNRGZ   | NR_ES-OF-SPHEAT     |     4.6 | CH,HR       |      2019 |
| IMPNRGZ   | R_ES-DH-COOK        |     4.1 | CY..UK (13) |      2019 |
| IMPNRGZ   | NR_ES-HR-SPHEAT     |     3.3 | CH,HR,RO    |      2019 |
| IMPNRGZ   | R_ES-FL-SPHEAT-I    |     3.3 | FI,MT       |      2019 |
| IMPNRGZ   | NR_ES-HR-COOK       |     2.4 | CH,CY,HR,RO |      2019 |
| IMPMATZ   | MPPPUP              |     2.4 | AT..SK (6)  |      2019 |
| IMPDEMZ   | IPH                 |     2.2 | BE..NO (5)  |      2019 |
| IMPNRGZ   | NR_ES-SS-SPHEAT     |     1.3 | CH,HR,RO    |      2019 |
| IMPNRGZ   | NR_ES-OF-COOK       |     1.3 | CH,CY,HR,RO |      2019 |
| IMPNRGZ   | R_ES-DH-WATHEAT     |     1.2 | CY,EL,HR,NO |      2019 |
| IMPNRGZ   | NR_ES-SR-SPHEAT     |     1.0 | CH,HR,RO    |      2019 |
| IMPNRGZ   | GASCOG              |     0.9 | RO          |      2019 |
| IMPNRGZ   | NR_ES-HO-SPHEAT     |     0.8 | CH,HR,RO    |      2019 |
| IMPNRGZ   | R_ES-SD-WATHEAT     |     0.8 | CY,EL,HR,NO |      2019 |
| IMPNRGZ   | NR_ES-SL-COOK       |     0.7 | CH,CY,HR,RO |      2019 |
| IMPNRGZ   | R_ES-FL-WATHEAT     |     0.6 | HR,NO       |      2019 |

## UC slack (IMPDUCZ)

| uc                            | side   |   total | regions     | periods             |
|:------------------------------|:-------|--------:|:------------|:--------------------|
| UC_INTERCONN_INV_MS_15PCT     | +      |     7.6 | IE          | 2030..2060 (6)      |
| AU_NUC_CAPLIFEEXT             | -      |     3.8 | BG..SK (5)  | 2019..2060 (9)      |
| UC_NONDECRWINONCAP            | -      |     3.1 | AT..SE (16) | 2019                |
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
| UC_TRABATCHGSTN_LNKTO_EVS_PIH | -      |     0.2 | BE..SI (7)  | 2020                |
| S_INMM                        | -      |     0.2 | FI          | 2019                |
| TUC_TRA_LCV-LPG               | -      |     0.1 | UK          | 2019                |
| UC_VARU_CAP_EEPP_HFO_TH       | +      |     0.1 | FI          | 2019                |
| TUC_ISTRUC_PUP-MEC            | +      |     0.1 | CH          | 2019                |
| TUC_TRA_CAR_SMA               | +      |     0.1 | MT,RO       | 2019                |
| UC_VARU_CAP_EEPP_NATGAS_OCGT  | +      |     0.1 | LU          | 2019                |
| UC_NONDECRSOLCAP              | -      |     0.0 | AT..NL (6)  | 2019                |
| TUC_ISTRUC_PUP-CHE            | +      |     0.0 | BE          | 2019                |
| TUC_TRA_CAR-CNG               | -      |     0.0 | CH          | 2019                |
| TUC_TRA_BUS-CNG               | -      |     0.0 | CH          | 2019                |

## New capacity in the first period (2019)

| prefix     |   processes |   capacity | regions     |
|:-----------|------------:|-----------:|:------------|
| TB_ELCHIG  |          41 |      100.1 | BG..UK (24) |
| TU_GASNAT  |          13 |    3,289.6 | AT..UK (21) |
| LOWAF_EEPP |           6 |      334.1 | AT..UK (27) |
| ELE_VAR    |           6 |      511.9 | AT..UK (31) |
| EVTRANS_H- |           2 |       51.9 | AT..UK (17) |
| COMGEO00   |           1 |       23.4 | AT..UK (17) |
| COMLPG00   |           1 |      504.3 | AT..SK (26) |
| COMHTH00   |           1 |        0.7 | BE..UK (19) |
| AGRGAS00   |           1 |       54.4 | AT..UK (17) |
| COMBIO00   |           1 |       53.0 | AT..UK (23) |
| COMCOA00   |           1 |       61.6 | BG..UK (15) |
| COMGAS00   |           1 |        0.2 | MT,NO       |
| ELCSOLCUR  |           1 |       65.7 | AT..UK (31) |
| ELCGAS00   |           1 |       76.4 | BE..NO (9)  |
| CRUSHING   |           1 |    7,909.0 | AT..UK (18) |
| COMSOL00   |           1 |       15.6 | AT..SK (20) |
| COMOIL00   |           1 |      177.7 | BE..SK (6)  |
| IISFINPRO0 |           1 |       37.4 | AT..UK (24) |
| EVTRANS_M- |           1 |       64.7 | AT..UK (14) |
| ELE_CONS   |           1 |      631.8 | AT..UK (31) |
| NGASTOR-CH |           1 |       23.9 | CH          |
| INDGAS00   |           1 |        9.8 | AT..SI (15) |
| NGASTOR-LU |           1 |        1.6 | LU          |
| NGASTOR-SI |           1 |        0.4 | SI          |
| RSDHET00   |           1 |        4.1 | AT..UK (19) |

## Energy produced and not used in 2019

| commodity       |   total | regions     |
|:----------------|--------:|:------------|
| NEU             | 4,043.8 | AT..UK (29) |
| IOI             | 3,509.7 | AT..UK (31) |
| ICH             | 1,824.4 | AT..UK (27) |
| AGR_AGR_FOR_FIS | 1,157.6 | AT..UK (30) |
| ELCGAS          |   867.0 | NO          |
| AGRGAS          |   792.2 | NO          |
| GASNAT          |   702.6 | NO          |
| INM             |   598.2 | AT..UK (29) |
| COACOK          |   371.3 | CZ..UK (10) |
| INF             |   333.6 | AT..UK (22) |
| AGRHET          |   332.8 | AT..UK (14) |
| GASBFG          |   177.0 | BE..UK (13) |
| SUPCOA          |   160.8 | CZ..UK (9)  |
| COABRO          |   102.5 | BE..SE (8)  |
| COALIG          |    86.0 | BE..PT (6)  |
| RSDCOA          |    64.2 | CH,HR,LU    |
| GASCOG          |    36.3 | BE..UK (10) |
| INDBLQ          |    30.7 | EL,FR,HU,RO |
| SUPGAS          |    21.2 | NO          |
| INDHH2          |    13.8 | DE          |
| ELCCOL          |     5.3 | HR,SE       |
