# JRC_NetZero_v5: what the solution leans on

Objective 44,676,290; discounted cost of the dummies: IMPNRGZ 477,933, IMPMATZ 17,582, IMPDEMZ 168,502, IMPDUCZ 1,046,012

## Dummy imports

| process   | commodity           |   total | regions     | periods             |
|:----------|:--------------------|--------:|:------------|:--------------------|
| IMPNRGZ   | RENGEO              |    40.6 | AT..NL (5)  | 2019,2020,2023      |
| IMPNRGZ   | ELCGEO              |    33.2 | AT,FR,HU,IS | 2019,2020,2023      |
| IMPDEMZ   | TBUNK               |    13.1 | MT          | 2019,2020,2023,2025 |
| IMPNRGZ   | NR_ES-OF-SPHEAT     |     9.9 | AT..SK (20) | 2019                |
| IMPDEMZ   | TLCV                |     9.9 | AT..SK (13) | 2019                |
| IMPNRGZ   | R_ES-FL-SPCOOL      |     9.0 | AT..UK (26) | 2019                |
| IMPNRGZ   | R_ES-SD-SPHEAT-I    |     8.6 | CY..SE (5)  | 2019                |
| IMPNRGZ   | BIOGAS              |     8.2 | HR          | 2019                |
| IMPNRGZ   | AGRGEO              |     7.4 | AT..NL (5)  | 2019,2020,2023      |
| IMPNRGZ   | R_ES-DH-70-SPHEAT-I |     7.1 | FI,IS,MT,NO | 2019                |
| IMPNRGZ   | LOWAF_BASE_LOWAF    |     5.7 | CH          | 2019                |
| IMPNRGZ   | R_ES-FL-COOK        |     5.2 | CH..SK (14) | 2019                |
| IMPMATZ   | MISRIR              |     5.1 | BE..SK (8)  | 2019                |
| IMPNRGZ   | NR_ES-SL-SPHEAT     |     5.0 | AT..SK (20) | 2019                |
| IMPNRGZ   | NR_ES-SS-SPHEAT     |     4.8 | AT..SK (25) | 2019                |
| IMPNRGZ   | R_ES-DH-SPHEAT      |     4.1 | CY..SK (5)  | 2019                |
| IMPNRGZ   | R_ES-DH-WATHEAT     |     3.7 | CH..SK (9)  | 2019                |
| IMPNRGZ   | NR_ES-HO-SPHEAT     |     3.7 | AT..SK (20) | 2019                |
| IMPNRGZ   | R_ES-DH-COOK        |     3.1 | CH..SK (14) | 2019                |
| IMPNRGZ   | R_ES-DH-SPHEAT-I    |     3.0 | FI,IS,MT    | 2019                |
| IMPNRGZ   | RSDBIO              |     3.0 | HR          | 2019                |
| IMPNRGZ   | NR_ES-SR-SPHEAT     |     2.9 | AT..SK (20) | 2019                |
| IMPNRGZ   | R_ES-FL-SPHEAT-I    |     2.9 | CY,FI,IS,MT | 2019                |
| IMPMATZ   | MISCST              |     2.9 | BE..RO (6)  | 2019                |
| IMPNRGZ   | R_ES-FL-WATHEAT     |     2.9 | CH..SK (7)  | 2019                |

## UC slack (IMPDUCZ)

| uc                           | side   |   total | regions     | periods             |
|:-----------------------------|:-------|--------:|:------------|:--------------------|
| UC_VARI_CAP_ELECTROL_2       | +      |    70.1 | DE..UK (6)  | 2019,2020           |
| RCUC-LO_C_ES-SH-OF_HET       | +      |    64.4 | AT..SK (20) | 2019..2060 (10)     |
| RCUC-LO_C_ES-SH-SS_HET       | +      |    38.4 | AT..SK (20) | 2019..2060 (10)     |
| RCUC-LO_C_ES-SH-SL_HET       | +      |    38.2 | AT..SK (21) | 2019..2060 (10)     |
| UC_VARI_CAP_ELECTROL_1       | +      |    36.7 | BE,DE,DK    | 2019,2020           |
| UC_VARU_CAP_EEPP_COAL_TH     | +      |    21.5 | DE,HR,IE    | 2019,2020           |
| RCUC-LO_C_ES-SH-HR_HET       | +      |    20.3 | BG..SK (16) | 2019..2060 (10)     |
| RCUC-LO_C_ES-SH-SR_HET       | +      |    14.8 | BG..SK (16) | 2019..2060 (10)     |
| UC_INTERCONN_INV_MS_15PCT    | +      |    12.1 | IE          | 2030..2060 (6)      |
| UC_VARU_CAP_EEPP_LIGNITE_TH  | +      |    11.6 | DE          | 2019,2020           |
| RCUC-LO_C_ES-SH-HO_HET       | +      |     6.8 | BE..SK (14) | 2019..2060 (10)     |
| TUC_ISTRUC_ALU-HHE           | +      |     5.9 | BG..SE (10) | 2019..2060 (10)     |
| TUC_ISTRUC_PUP-MEC           | +      |     5.3 | AT..UK (16) | 2019,2050,2060      |
| AU_NUC_CAPLIFEEXT            | -      |     4.9 | BG..SK (7)  | 2019..2060 (10)     |
| UC_VARU_CAP_EEPP_NATGAS_OCGT | +      |     3.3 | BE..UK (6)  | 2019                |
| UC_NONDECRWINONCAP           | -      |     3.1 | AT..SE (16) | 2019                |
| UC_VARU_CAP_EEPP_HFO_TH      | +      |     2.6 | BE,DE,ES    | 2019                |
| TUC_ISTRUC_ALU-ANO           | +      |     2.4 | BG..UK (8)  | 2030..2060 (6)      |
| RCUC-LO_R_ES-CK-FL_ELC       | +      |     1.6 | FI..SK (8)  | 2019                |
| RCUC-LO_R_ES-CK-DH_ELC       | +      |     1.2 | FI..SK (8)  | 2019                |
| AU_ELC_WONCAP_H              | -      |     1.2 | BE..LU (7)  | 2020,2023,2025,2030 |
| UC_VARU_CAP_EEPP_NATGAS_CCGT | +      |     1.0 | BE,DE,IE,LU | 2019,2020           |
| RCUC-LO_R_ES-CK-SD_ELC       | +      |     0.9 | FI..SK (8)  | 2019                |
| AU_ELC_WONCAP_M              | -      |     0.9 | BE..HR (5)  | 2020                |
| UC_VARI_UTILISATION_BASE     | +      |     0.8 | CY          | 2019                |

## New capacity in the first period (2019)

| prefix     |   processes |   capacity | regions     |
|:-----------|------------:|-----------:|:------------|
| TB_ELCHIG  |          41 |      100.1 | BG..UK (24) |
| TU_GASNAT  |          19 |    6,301.2 | AT..UK (20) |
| ELE_VAR    |           8 |      510.9 | AT..UK (31) |
| LOWAF_EEPP |           6 |      290.2 | AT..UK (27) |
| NRBLDG-SHO |           2 |        2.2 | BE          |
| EVTRANS_H- |           2 |       53.3 | AT..SI (15) |
| COMGEO00   |           1 |       16.4 | AT..UK (17) |
| COMHTH00   |           1 |        0.8 | BE..UK (12) |
| COMCOO200  |           1 |        0.5 | IE,UK       |
| COMGAS00   |           1 |        0.1 | NO          |
| AGRGAS00   |           1 |       19.4 | AT..UK (17) |
| BRF1_TRANS |           1 |    1,469.7 | FR,LT       |
| CRUSHING   |           1 |    9,499.3 | AT..UK (18) |
| COMSOL00   |           1 |        4.4 | AT..SK (18) |
| ELCSOLCUR  |           1 |       70.7 | AT..UK (24) |
| ELCGAS00   |           1 |      130.3 | AT..UK (22) |
| ELE_CONS   |           1 |      646.0 | AT..UK (31) |
| EVTRANS_M- |           1 |       66.4 | BG..SI (15) |
| GI-DE-N1-A |           1 |        4.2 | AT,DE       |
| GI-DE-N1-C |           1 |        0.8 | CZ,DE       |
| GI-FR-N1-I |           1 |        1.2 | FR,IT       |
| GI-NL-N1-D |           1 |        0.5 | DE,NL       |
| IALFINPRO0 |           1 |        2.9 | DE,HR,IS,NO |
| IALHAHEPF0 |           1 |        0.0 | EL          |
| IALRECYCP0 |           1 |        0.7 | BG..UK (9)  |

## Energy produced and not used in 2019

| commodity       |   total | regions     |
|:----------------|--------:|:------------|
| NEU             | 4,043.8 | AT..UK (29) |
| IOI             | 3,509.7 | AT..UK (31) |
| ICH             | 1,824.4 | AT..UK (27) |
| AGR_AGR_FOR_FIS | 1,157.6 | AT..UK (30) |
| INM             |   598.2 | AT..UK (29) |
| AGRGAS          |   357.8 | NO          |
| COACOK          |   351.8 | BE..UK (13) |
| SUPCOA          |   347.1 | CZ..UK (9)  |
| AGRHET          |   345.1 | BG..UK (12) |
| ELCGAS          |   339.0 | NO          |
| INF             |   333.6 | AT..UK (22) |
| INDBLQ          |   300.9 | AT..UK (17) |
| GASBFG          |   234.0 | AT..UK (13) |
| GASNAT          |   183.3 | NO          |
| SUPGAS          |   160.7 | NO          |
| GASCOG          |    77.8 | AT..UK (14) |
| RSDCOA          |    66.4 | BE..UK (8)  |
| COABRO          |    60.4 | AT..PT (6)  |
| COALIG          |    37.7 | CH,DK,PT    |
| ELCCOL          |    29.2 | AT,HR,IT    |
| AGR_VEN         |    25.9 | DK,ES       |
| AGR_MOT_DRI     |    25.5 | DK,ES       |
| AGR_PUM_DEV_ELE |    25.3 | DK,ES       |
| AGR_LIG         |    25.3 | DK,ES       |
| AGR_SPE_ELE_USE |    24.6 | DK,ES       |
