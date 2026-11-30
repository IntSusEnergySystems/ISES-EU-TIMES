# JRC_BAU_v5_inv: what the solution leans on

Objective 48,956,343; discounted cost of the dummies: IMPNRGZ 364,613, IMPMATZ 3,784, IMPDEMZ 135,805, IMPDUCZ 2,908,852

## Dummy imports

| process   | commodity         |   total | regions     | periods             |
|:----------|:------------------|--------:|:------------|:--------------------|
| IMPNRGZ   | RENGEO            |    43.7 | AT,FR,HU,IS | 2019,2020,2023      |
| IMPNRGZ   | ELCGEO            |    29.0 | AT,FR,HU,IS | 2019,2020,2023      |
| IMPDEMZ   | TBUNK             |    14.7 | MT          | 2019,2020,2023,2025 |
| IMPNRGZ   | R_ES-DH-70-SPHEAT |    11.6 | LU,SE       | 2030..2060 (6)      |
| IMPNRGZ   | AGRGEO            |     9.0 | AT..NL (5)  | 2019,2020,2023      |
| IMPNRGZ   | LOWAF_BASE_LOWAF  |     7.7 | HR          | 2019                |
| IMPNRGZ   | R_ES-SD-SPHEAT    |     5.6 | SE          | 2030..2050 (5)      |
| IMPNRGZ   | TRAGH2            |     2.7 | MT          | 2019,2020           |
| IMPNRGZ   | R_ES-DH-SPHEAT    |     2.2 | SE          | 2030                |
| IMPNRGZ   | R_ES-FL-SPHEAT    |     2.0 | EE          | 2045,2050,2060      |
| IMPDEMZ   | IAL               |     1.9 | CH..PL (5)  | 2019                |
| IMPMATZ   | MISRIR            |     1.0 | LU          | 2019                |
| IMPMATZ   | MALCAL            |     0.7 | CH,EL,IS,UK | 2019..2060 (10)     |
| IMPDEMZ   | IIS               |     0.6 | HR,NO       | 2019                |
| IMPDEMZ   | NR_SHOPL          |     0.2 | SK          | 2019..2060 (10)     |
| IMPDEMZ   | ICL               |     0.2 | HR          | 2019                |
| IMPDEMZ   | NR_SHOPS          |     0.1 | SK          | 2019..2060 (10)     |
| IMPNRGZ   | TRAELC            |     0.1 | LU          | 2019                |
| IMPDEMZ   | IPH               |     0.1 | CY,EE,LU    | 2019                |
| IMPDEMZ   | IPL               |     0.1 | EE          | 2019                |
| IMPNRGZ   | LOWAF_PEAK_LOWAF  |     0.1 | EE          | 2019                |
| IMPDEMZ   | IGF               |     0.0 | HR          | 2019                |
| IMPDEMZ   | TAVI_PAS_DOM      |     0.0 | CZ          | 2019,2020,2030,2060 |
| IMPMATZ   | MPPPUP            |     0.0 | CY,EE,LU    | 2019                |
| IMPDEMZ   | TNAV              |     0.0 | MT          | 2019..2035 (6)      |

## UC slack (IMPDUCZ)

| uc                            | side   |   total | regions     | periods             |
|:------------------------------|:-------|--------:|:------------|:--------------------|
| UC_VARI_MINDISP               | +      |   127.6 | DK..PL (5)  | 2019                |
| RCUC-LO_C_ES-SH-OF_HET        | +      |    95.5 | BG..SK (11) | 2019..2060 (10)     |
| UCR_OLDSTOCK-DETH-70          | +      |    95.3 | CY,EL       | 2020..2060 (9)      |
| UC_VARU_CAP_EEPP_LIGNITE_TH   | +      |    76.5 | AT..HU (6)  | 2030..2060 (6)      |
| UCR_OLDSTOCK-FLAT             | +      |    65.2 | CY,EL       | 2020..2060 (9)      |
| RCUC-LO_C_ES-SH-SL_HET        | +      |    57.3 | BG..SK (11) | 2019..2060 (10)     |
| UCR_OLDSTOCK-SDETH            | +      |    56.5 | CY,EL       | 2020..2060 (9)      |
| UC_AUCOALWITHOUTCCS           | -      |    39.7 | BG..SI (9)  | 2019..2050 (9)      |
| UCE_BASE-IMP-CALIB-MAX        | -      |    38.2 | RO          | 2019,2020           |
| UC_VARI_CAP_SYSTEMADEQUACY    | +      |    34.6 | DK..UK (6)  | 2019                |
| RCUC-LO_C_ES-SH-SS_HET        | +      |    30.0 | BG..SK (11) | 2019..2060 (10)     |
| UC_VARU_CAP_EEPP_COAL_TH      | +      |    28.4 | BG,DE,HR,HU | 2019..2060 (10)     |
| RCUC-LO_C_ES-SH-HO_HET        | +      |    27.3 | BG..SK (9)  | 2019..2060 (10)     |
| RCUC-LO_C_ES-SH-HR_HET        | +      |    25.7 | BG..SK (9)  | 2019..2060 (10)     |
| UC_VARU_CAP_EEPP_LIGNITE_TH   | -      |    22.5 | AT..RO (8)  | 2019,2020           |
| RCUC-LO_C_ES-SH-SR_HET        | +      |    20.9 | BG..SK (8)  | 2019..2060 (10)     |
| TUC_EU-ELCTRANSCONS-R         | +      |    20.3 | BE..PL (6)  | 2019                |
| AU_ELC_HYPCAP                 | -      |    19.9 | BG..UK (6)  | 2019..2060 (10)     |
| UC_VARU_CAP_EEPP_COAL_TH      | -      |    15.9 | BG,ES,HU,RO | 2019,2020           |
| UC_TRABATCHGSTN_LNKTO_EVS_PIH | -      |     7.9 | AT..UK (15) | 2019,2020,2023,2025 |
| UC_INTERCONN_INV_MS_15PCT     | +      |     7.6 | IE          | 2030..2060 (6)      |
| AU_NUC_CAPLIFEEXT             | -      |     6.2 | BG..SK (5)  | 2019..2060 (8)      |
| TUC_TRA_CAR-GSL               | +      |     5.7 | LT,MT       | 2019,2020,2023,2030 |
| UCR_OLDSTOCK-DETH             | +      |     4.3 | CY,EL       | 2020..2045 (7)      |
| RCUC-LO_C_ES-SH-OF_ELC        | +      |     3.3 | DK..NO (5)  | 2019,2020           |

## New capacity in the first period (2019)

| prefix     |   processes |   capacity | regions     |
|:-----------|------------:|-----------:|:------------|
| TB_ELCHIG  |          41 |      100.1 | BG..UK (24) |
| TRA_CAR    |          18 |   57,704.3 | AT..UK (31) |
| TU_GASNAT  |          12 |    5,189.7 | AT..UK (19) |
| R_ES-SH-DH |          12 |   10,099.5 | AT..UK (30) |
| C_ES-SH-HR |          11 |       27.3 | AT..UK (31) |
| C_ES-SH-HO |          10 |       27.4 | AT..UK (31) |
| C_ES-SH-SR |          10 |       15.3 | AT..UK (31) |
| C_ES-SH-SS |          10 |       31.5 | AT..UK (31) |
| C_ES-SH-OF |           9 |      101.0 | AT..UK (31) |
| C_ES-SH-SL |           9 |       43.6 | AT..UK (31) |
| R_ES-SH-FL |           7 |    4,190.7 | AT..UK (29) |
| LOWAF_EEPP |           6 |      251.4 | AT..UK (27) |
| ELE_VAR    |           6 |      562.3 | AT..UK (31) |
| TRA_BUS    |           6 |      115.3 | AT..UK (29) |
| C_ES-SC-HR |           5 |        1.4 | AT..UK (17) |
| C_ES-SC-OF |           5 |        1.9 | AT..UK (23) |
| R_ES-SH-SD |           5 |    4,248.5 | AT..UK (25) |
| C_ES-SC-SR |           5 |        0.5 | BE..UK (18) |
| C_ES-SC-HO |           5 |        0.6 | BE..UK (17) |
| C_ES-SC-SL |           5 |        1.1 | BE..UK (15) |
| C_ES-SC-SS |           4 |        0.7 | BE..UK (13) |
| R_ES-WH-FL |           4 |       43.9 | AT..UK (31) |
| C_ES-WH-HR |           3 |       17.9 | AT..UK (30) |
| C_ES-WH-HO |           3 |        6.5 | AT..UK (31) |
| C_ES-CK-SR |           3 |      287.2 | AT..UK (31) |

## Energy produced and not used in 2019

| commodity       |   total | regions     |
|:----------------|--------:|:------------|
| NEU             | 4,043.8 | AT..UK (29) |
| IOI             | 3,509.7 | AT..UK (31) |
| ICH             | 1,824.4 | AT..UK (27) |
| AGR_AGR_FOR_FIS | 1,157.6 | AT..UK (30) |
| ELCGAS          |   674.9 | NO          |
| AGRGAS          |   654.1 | NO          |
| INM             |   598.2 | AT..UK (29) |
| GASNAT          |   427.7 | NO          |
| AGRHET          |   401.4 | BG..UK (16) |
| COACOK          |   380.6 | BE..UK (13) |
| INF             |   333.6 | AT..UK (22) |
| SUPCOA          |   307.9 | CZ..UK (10) |
| COABRO          |   208.1 | AT..SE (12) |
| GASBFG          |   163.6 | AT..UK (14) |
| BIOPROP         |   145.1 | BE..UK (8)  |
| RSDCOA          |   143.5 | BE..LU (8)  |
| COALIG          |   139.7 | BE..PT (7)  |
| TRAELC_EV       |   130.0 | BG..UK (6)  |
| COMGAS          |   109.7 | DE,ES,UK    |
| RSDHET          |   100.3 | AT..RO (12) |
| ELCCOL          |    84.8 | AT..SE (5)  |
| GASCOG          |    74.2 | BE..UK (11) |
| SUPGAS          |    51.6 | NO          |
| COMBIO          |    34.1 | DE,EL       |
| COMCOA          |     9.0 | DE,PL       |
