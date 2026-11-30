# JRC_BAU_v5: what the solution leans on

Objective 82,853,825; discounted cost of the dummies: IMPNRGZ 9,726,260, IMPMATZ 112,873, IMPDEMZ 12,657,791, IMPDUCZ 14,571,858

## Dummy imports

| process   | commodity         |   total | regions     | periods        |
|:----------|:------------------|--------:|:------------|:---------------|
| IMPNRGZ   | BIOWOO            | 1,441.8 | AT..UK (27) | 2019           |
| IMPDEMZ   | R_SDETH           | 1,369.7 | BE..UK (8)  | 2019           |
| IMPNRGZ   | ELCWOO            |   771.0 | BE..UK (16) | 2019           |
| IMPDEMZ   | R_FLAT            |   701.1 | BE..UK (8)  | 2019           |
| IMPNRGZ   | BIOGAS            |   691.6 | AT..SK (20) | 2019           |
| IMPNRGZ   | RSDBIO            |   671.2 | AT..UK (29) | 2019           |
| IMPDEMZ   | R_DETH            |   541.4 | BE..UK (8)  | 2019           |
| IMPNRGZ   | LOWAF_BASE_LOWAF  |   395.2 | CY..UK (6)  | 2019           |
| IMPNRGZ   | COMBIO            |   157.7 | AT..UK (28) | 2019           |
| IMPNRGZ   | COMFINOIL         |   125.2 | AT..SK (10) | 2019           |
| IMPNRGZ   | BIOMUN            |    97.5 | BE..SK (17) | 2019           |
| IMPNRGZ   | COMSOL            |    93.8 | BE..UK (7)  | 2019           |
| IMPNRGZ   | NR_ES-OF-SPHEAT   |    69.6 | AT..UK (31) | 2019           |
| IMPNRGZ   | BIOSLU            |    60.4 | AT..SK (16) | 2019           |
| IMPNRGZ   | R_ES-SD-SPHEAT-I  |    55.3 | CH..UK (6)  | 2019           |
| IMPNRGZ   | AGRBIO            |    46.2 | AT..UK (23) | 2019           |
| IMPNRGZ   | RENGEO            |    44.3 | AT,FR,HU,IS | 2019,2020,2023 |
| IMPNRGZ   | TRAELC            |    44.0 | DE..SI (5)  | 2019           |
| IMPMATZ   | MISCST            |    43.9 | AT..UK (14) | 2019           |
| IMPNRGZ   | R_ES-DH-70-SPHEAT |    33.4 | CY..SK (9)  | 2019..2060 (7) |
| IMPDEMZ   | IPL               |    32.9 | CH..SI (9)  | 2019           |
| IMPNRGZ   | NR_ES-SL-SPHEAT   |    31.5 | AT..UK (31) | 2019           |
| IMPNRGZ   | ELCMUN            |    30.9 | AT..UK (10) | 2019           |
| IMPDEMZ   | TLCV              |    30.1 | AT..SK (24) | 2019           |
| IMPNRGZ   | ELCGEO            |    30.0 | AT,FR,HU,IS | 2019,2020,2023 |

## UC slack (IMPDUCZ)

| uc                             | side   |   total | regions     | periods         |
|:-------------------------------|:-------|--------:|:------------|:----------------|
| UC_RSD_MINCAP-AHP_HIGH         | +      | 1,822.5 | AT..UK (17) | 2019            |
| UC_VARU_ACT_EEPP_NATGAS_CCGT   | -      | 1,294.3 | AT..UK (18) | 2019            |
| TUC_TRA_CAR-GSL                | +      |   464.2 | AT..SI (23) | 2019,2020,2030  |
| UC_VARU_ACT_EEPP_NATURALGAS_TH | -      |   396.5 | AT..UK (18) | 2019            |
| UC_VARU_ACT_EEPP_LIGNITE_TH    | -      |   364.4 | AT..SI (9)  | 2019            |
| TUC_TRA_CAR_SMA                | +      |   335.0 | AT..UK (28) | 2019            |
| UC_RSD_MINCAP-GHP_HIGH         | +      |   237.4 | BE..UK (15) | 2019            |
| UC_VARI_MINDISP                | +      |   211.5 | AT..PL (7)  | 2019            |
| UC_VARU_ACT_EEPP_HFO_TH        | -      |   207.5 | AT..UK (22) | 2019            |
| TUC_EU-ELCTRANSCONS-R          | +      |   191.0 | AT..UK (27) | 2019            |
| UC_VARU_ACT_EEPP_NATGAS_OCGT   | -      |   124.8 | AT..UK (20) | 2019            |
| UC_VARU_ACT_EEPP_COAL_TH       | -      |   115.6 | AT..PL (6)  | 2019            |
| UC_VARU_CAP_EEPP_NATGAS_CCGT   | -      |   105.7 | AT..UK (19) | 2019,2020       |
| UC_VARI_CAP_SYSTEMADEQUACY     | +      |   102.4 | AT..UK (19) | 2019            |
| UC_VARI_UTILISATION_BASE       | +      |    95.8 | CH..PT (7)  | 2019            |
| UCR_OLDSTOCK-DETH-70           | +      |    95.3 | CY,EL       | 2020..2060 (9)  |
| RCUC-LO_C_ES-SH-OF_HET         | +      |    92.0 | AT..UK (18) | 2019..2060 (10) |
| UCR_OLDSTOCK-FLAT              | +      |    65.2 | CY,EL       | 2020..2060 (9)  |
| RCUC-LO_R_ES-SH-SD_ELC         | +      |    64.1 | AT..UK (16) | 2019            |
| RCUC-LO_C_ES-SH-SL_HET         | +      |    61.3 | AT..UK (18) | 2019..2060 (10) |
| UCR_OLDSTOCK-SDETH             | +      |    56.5 | CY,EL       | 2020..2060 (9)  |
| UC_PHS-STG_DISCHLIMIT          | -      |    49.1 | AT..UK (21) | 2019            |
| UC_VARU_CAP_EEPP_HFO_TH        | -      |    48.8 | AT..UK (24) | 2019,2020       |
| UC_VARI_UTILISATION_PEAK       | +      |    47.1 | CH..UK (9)  | 2019            |
| UC_VARU_CAP_EEPP_NATURALGAS_TH | -      |    43.5 | AT..UK (19) | 2019,2020       |

## New capacity in the first period (2019)

| prefix     |   processes |   capacity | regions     |
|:-----------|------------:|-----------:|:------------|
| TB_ELCHIG  |          41 |      100.1 | BG..UK (24) |
| TU_GASNAT  |          13 |    7,115.2 | AT..UK (19) |
| ELE_VAR    |           6 |      535.6 | AT..UK (31) |
| NRBLDG-SHO |           2 |       78.2 | AT..UK (25) |
| ICLADVPRO0 |           2 |        0.3 | BE..SK (6)  |
| EVTRANS_H- |           2 |       30.9 | BG..RO (9)  |
| COMGAS00   |           1 |        0.1 | NO          |
| COMGEO00   |           1 |       23.4 | AT..UK (17) |
| COMHTH00   |           1 |        0.9 | BE..UK (9)  |
| COMLPG00   |           1 |      920.1 | AT..SK (25) |
| COMOIL00   |           1 |      382.8 | BE..UK (10) |
| COMBIO00   |           1 |       85.0 | AT..UK (19) |
| AGRGAS00   |           1 |       12.7 | AT..UK (17) |
| COMCOA00   |           1 |       95.9 | BG..UK (15) |
| ELCSOLCUR  |           1 |      155.1 | AT..UK (31) |
| ELCGAS00   |           1 |      127.6 | AT..UK (22) |
| ELE_CONS   |           1 |      555.5 | AT..UK (31) |
| EVTRANS_M- |           1 |       54.8 | BG..SI (11) |
| GI-BE-N1-L |           1 |        0.5 | BE,LU       |
| GI-CH-N1-I |           1 |        2.9 | CH,IT       |
| GI-DE-N1-A |           1 |        5.4 | AT,DE       |
| GI-DE-N1-C |           1 |        0.8 | CZ,DE       |
| GI-FR-N1-I |           1 |        1.2 | FR,IT       |
| GI-IT-N1-S |           1 |        2.8 | IT,SI       |
| GI-NL-N1-D |           1 |        0.5 | DE,NL       |

## Energy produced and not used in 2019

| commodity       |   total | regions     |
|:----------------|--------:|:------------|
| NEU             | 4,043.8 | AT..UK (29) |
| IOI             | 3,509.7 | AT..UK (31) |
| ICH             | 1,824.4 | AT..UK (27) |
| INDBLQ          | 1,286.6 | AT..UK (18) |
| AGR_AGR_FOR_FIS | 1,157.6 | AT..UK (30) |
| INM             |   598.2 | AT..UK (29) |
| AGRHET          |   552.9 | AT..RO (13) |
| COACOK          |   527.5 | AT..UK (14) |
| INF             |   333.6 | AT..UK (22) |
| ELCGAS          |   266.2 | NO          |
| COABRO          |   256.5 | BE..SE (11) |
| AGRGAS          |   235.0 | NO          |
| GASBFG          |   204.4 | AT..UK (13) |
| SUPCOA          |   197.5 | CZ..UK (10) |
| COALIG          |   187.1 | BE..PT (8)  |
| GASNAT          |   165.7 | NO          |
| GASCOG          |   115.4 | AT..UK (14) |
| RSDHET          |   109.5 | AT..RO (12) |
| COMSOL          |    91.1 | BE,FR,NL,UK |
| RSDCOA          |    75.5 | BG..HR (5)  |
| ELCCOL          |    70.6 | DE,HR,IT,SE |
| COMBIO          |    34.1 | DE,EL       |
| SUPGAS          |    21.0 | NO          |
| RSDBIO          |    18.1 | UK          |
| COMCOA          |     8.5 | DE,PL       |
