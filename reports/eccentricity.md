_Generado por `python -m experiments.eccentricity` · catálogo del 2026-12-23 (6488 planetas) · código en 757f39d_

# Excentricidad: ¿asumida o medida?, y qué modelo usar

## Paso 1: verificación

- Planetas con las 6 variables: 5220
- Con excentricidad exactamente 0: 3103
- De esos, con error reportado: 14
- Fuentes más comunes de esos ceros: `Q1_Q17_DR25_KOI_TABLE` (2374), `STASSUN_ET_AL__2017` (74), `POLANSKI_ET_AL__2024` (64), `COLLIER_ET_AL_2026` (63), `WEISS_ET_AL__2024` (55)
- Planetas que entran al quitar la excentricidad del modelo (la tenían vacía): 516

## Paso 2: tres modelos (top 20)

| modelo | planetas | top con ecc como driver | top con ecc asumida | top con ecc vacía | top en estado ok |
|---|---|---|---|---|---|
| actual | 5220 | 10 | 0 | 0 | 1 |
| sin_ecc | 5736 | 0 | 3 | 5 | 0 |
| indicador | 5220 | 10 | 1 | 0 | 0 |

Superposición de los top 20: actual∩sin_ecc = 9, actual∩indicador = 17, sin_ecc∩indicador = 10
