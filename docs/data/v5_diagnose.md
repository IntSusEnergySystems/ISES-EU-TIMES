# JRC_BAU_v5: what the solution leans on

Objective 68,206,119; discounted cost of the dummies: IMPNRGZ 1,209,033, IMPMATZ 55,022, IMPDEMZ 12,430,572, IMPDUCZ 9,235,065

## Dummy imports

| process   | commodity         |   total | regions     | periods             |
|:----------|:------------------|--------:|:------------|:--------------------|
| IMPDEMZ   | R_SDETH           | 1,369.7 | BE..UK (8)  | 2019                |
| IMPDEMZ   | R_FLAT            |   701.1 | BE..UK (8)  | 2019                |
| IMPDEMZ   | R_DETH            |   541.4 | BE..UK (8)  | 2019                |
| IMPNRGZ   | COMFINOIL         |   125.2 | AT..SK (10) | 2019                |
| IMPNRGZ   | NR_ES-OF-SPHEAT   |    61.1 | AT..UK (31) | 2019                |
| IMPNRGZ   | RENGEO            |    42.9 | AT,FR,HU,IS | 2019,2020,2023      |
| IMPNRGZ   | ELCGEO            |    29.7 | AT,FR,HU,IS | 2019,2020,2023      |
| IMPDEMZ   | TCAR              |    29.2 | CY..PL (5)  | 2019                |
| IMPNRGZ   | NR_ES-SL-SPHEAT   |    27.3 | AT..UK (31) | 2019                |
| IMPNRGZ   | R_ES-DH-70-SPHEAT |    24.2 | CY..SK (9)  | 2019..2060 (7)      |
| IMPNRGZ   | NR_ES-SS-SPHEAT   |    22.0 | AT..UK (31) | 2019                |
| IMPDEMZ   | TLCV              |    19.6 | AT..SK (23) | 2019                |
| IMPNRGZ   | NR_ES-HO-SPHEAT   |    18.0 | AT..UK (30) | 2019                |
| IMPDEMZ   | TBUNK             |    17.6 | MT          | 2019,2020,2023,2025 |
| IMPNRGZ   | NR_ES-HR-SPHEAT   |    15.4 | AT..UK (30) | 2019                |
| IMPNRGZ   | R_ES-FL-SPHEAT-I  |    14.9 | CY,NO,SE,UK | 2019                |
| IMPNRGZ   | R_ES-DH-SPHEAT    |    12.7 | CY..SE (6)  | 2019,2030           |
| IMPNRGZ   | NR_ES-SR-SPHEAT   |    12.3 | AT..UK (31) | 2019                |
| IMPNRGZ   | R_ES-SD-COOK      |    11.7 | CY..UK (5)  | 2019                |
| IMPMATZ   | MISRIR            |    11.6 | BE..UK (12) | 2019                |
| IMPNRGZ   | R_ES-SD-SPHEAT-I  |    10.8 | CY,NO,SE,UK | 2019                |
| IMPMATZ   | MISCST            |    10.7 | AT..UK (13) | 2019                |
| IMPNRGZ   | LOWAF_BASE_LOWAF  |    10.2 | CY,HR,LV    | 2019                |
| IMPNRGZ   | NR_ES-HR-COOK     |     9.0 | AT..UK (24) | 2019                |
| IMPNRGZ   | AGRGEO            |     8.9 | AT..NL (5)  | 2019,2020,2023      |

## UC slack (IMPDUCZ)

| uc                          | side   |   total | regions     | periods         |
|:----------------------------|:-------|--------:|:------------|:----------------|
| UC_RSD_MINCAP-AHP_HIGH      | +      | 1,822.5 | AT..UK (17) | 2019            |
| TUC_TRA_CAR-GSL             | +      |   464.2 | AT..SI (23) | 2019,2020,2030  |
| TUC_TRA_CAR_SMA             | +      |   335.0 | AT..UK (28) | 2019            |
| UC_RSD_MINCAP-GHP_HIGH      | +      |   237.4 | BE..UK (15) | 2019            |
| UC_VARI_MINDISP             | +      |   131.7 | DK..PL (5)  | 2019            |
| TUC_EU-ELCTRANSCONS-R       | +      |   114.3 | BE..UK (17) | 2019            |
| UC_VARI_CAP_SYSTEMADEQUACY  | +      |   113.1 | AT..UK (19) | 2019            |
| UCR_OLDSTOCK-DETH-70        | +      |    95.3 | CY,EL       | 2020..2060 (9)  |
| RCUC-LO_C_ES-SH-OF_HET      | +      |    91.6 | AT..UK (18) | 2019..2060 (10) |
| UCR_OLDSTOCK-FLAT           | +      |    65.2 | CY,EL       | 2020..2060 (9)  |
| RCUC-LO_C_ES-SH-SL_HET      | +      |    59.5 | AT..UK (18) | 2019..2060 (10) |
| UCR_OLDSTOCK-SDETH          | +      |    56.5 | CY,EL       | 2020..2060 (9)  |
| UC_VARU_CAP_EEPP_COAL_TH    | +      |    56.3 | AT..HU (5)  | 2019..2060 (10) |
| UC_VARU_CAP_EEPP_LIGNITE_TH | +      |    49.4 | AT..SI (7)  | 2019..2060 (10) |
| UC_PHS-STG_DISCHLIMIT       | -      |    49.1 | AT..UK (21) | 2019            |
| TUC_TRA_CAR-LPG             | -      |    41.6 | AT..UK (19) | 2019            |
| UC_AUCOALWITHOUTCCS         | -      |    39.6 | BG..SI (9)  | 2019..2050 (9)  |
| RCUC-LO_C_ES-SH-SS_HET      | +      |    38.9 | AT..UK (18) | 2019..2060 (10) |
| UCE_BASE-IMP-CALIB-MAX      | -      |    38.2 | RO          | 2019,2020       |
| RCUC-LO_C_ES-SH-HR_HET      | +      |    32.7 | AT..UK (18) | 2019..2060 (10) |
| RCUC-LO_C_ES-SH-HO_HET      | +      |    30.4 | AT..UK (17) | 2019..2060 (10) |
| RCUC-LO_C_ES-SH-SR_HET      | +      |    23.4 | AT..UK (16) | 2019..2060 (10) |
| TUC_TRA_BUS-CNG             | -      |    23.0 | AT..SK (23) | 2019            |
| RCUC-LO_R_ES-SH-SD_ELC      | +      |    22.7 | BE..UK (14) | 2019            |
| UC_VARU_CAP_EEPP_LIGNITE_TH | -      |    22.1 | BG..RO (7)  | 2019,2020       |

## New capacity in the first period (2019)

| prefix     |   processes |   capacity | regions     |
|:-----------|------------:|-----------:|:------------|
| TB_ELCHIG  |          41 |      100.1 | BG..UK (24) |
| TU_GASNAT  |          13 |    6,270.5 | AT..UK (19) |
| ELE_VAR    |           6 |      558.5 | AT..UK (31) |
| LOWAF_EEPP |           6 |      252.4 | AT..UK (27) |
| ICLADVPRO0 |           2 |        1.5 | CZ..SK (8)  |
| EVTRANS_H- |           2 |       33.3 | BG..RO (10) |
| IPPLOWQUA0 |           2 |        1.8 | DE,SE       |
| NRBLDG-SHO |           2 |       78.2 | AT..UK (25) |
| COMHTH00   |           1 |        0.9 | BE..UK (9)  |
| COMGEO00   |           1 |       23.4 | AT..UK (17) |
| COMGAS00   |           1 |        0.1 | NO          |
| BRF1_ETHSU |           1 |    1,169.1 | BG..UK (13) |
| AGRGAS00   |           1 |       16.1 | AT..UK (17) |
| BRF1_ETHAM |           1 |    1,070.4 | BG..UK (13) |
| ELCGAS00   |           1 |      143.1 | AT..UK (22) |
| CRUSHING   |           1 |    9,708.3 | AT..UK (19) |
| COMSOL00   |           1 |       15.2 | AT..SK (20) |
| ELE_CONS   |           1 |      604.2 | AT..UK (31) |
| EVTRANS_M- |           1 |       56.6 | CH..SI (10) |
| GI-BE-N1-L |           1 |        0.5 | BE,LU       |
| GI-CH-N1-I |           1 |        2.9 | CH,IT       |
| ELCSOLCUR  |           1 |      104.2 | AT..UK (31) |
| GI-DE-N1-C |           1 |        0.8 | CZ,DE       |
| GI-FR-N1-I |           1 |        1.0 | FR,IT       |
| GI-IT-N1-S |           1 |        1.5 | IT,SI       |

## Energy produced and not used in 2019

| commodity       |   total | regions     |
|:----------------|--------:|:------------|
| NEU             | 4,043.8 | AT..UK (29) |
| IOI             | 3,509.7 | AT..UK (31) |
| ICH             | 1,824.4 | AT..UK (27) |
| AGR_AGR_FOR_FIS | 1,157.6 | AT..UK (30) |
| INM             |   598.2 | AT..UK (29) |
| COACOK          |   583.6 | BE..UK (13) |
| ELCGAS          |   512.4 | NO          |
| GASNAT          |   402.5 | NO          |
| AGRHET          |   390.4 | AT..UK (16) |
| INF             |   333.6 | AT..UK (22) |
| TRAELC_EV       |   307.1 | BG..UK (11) |
| AGRGAS          |   291.3 | NO          |
| COABRO          |   275.2 | AT..SE (12) |
| INDBLQ          |   252.2 | AT..UK (16) |
| GASBFG          |   235.6 | AT..UK (13) |
| COALIG          |   170.3 | BE..PT (7)  |
| SUPCOA          |   140.6 | CZ..UK (10) |
| RSDCOA          |   134.5 | AT..LU (11) |
| GASCOG          |   124.2 | AT..UK (14) |
| ELCCOL          |   114.9 | AT..SE (5)  |
| RSDHET          |    99.1 | AT..RO (11) |
| COMBIO          |    34.1 | DE,EL       |
| RSDBIO          |    18.1 | UK          |
| SUPGAS          |    12.7 | NO          |
| COMCOA          |     8.5 | DE,PL       |
