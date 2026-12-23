_Generado por `python -m experiments.measured_only` · catálogo del 2026-12-23 (6488 planetas) · código en 25dbad0_

# ¿Los valores calculados deforman el ranking de los medidos?

Se puntúan los 1698 planetas con masa y radio medidos. Top 20 comparado contra el del modelo entrenado con todo el catálogo (5736). 10 repeticiones por fila, 500 árboles.

| comparación | top 20 compartido con A (media, rango) |
|---|---|
| A con otra semilla (ruido) | 17.9/20 (17–19) |
| C: al azar, mismo tamaño | 17.4/20 (16–19) |
| B: solo medidos | 12.2/20 (11–13) |

Planetas chicos (R ≤ 4) en el top 20: A 40%, B 50%.

Salen del top al entrenar solo con medidos: GPX-1 b, HATS-70 b, KELT-9 b, TOI-1994 b, TOI-2109 b, TOI-5422 b, WASP-12 b.

Entran: COCONUTS-2 b, HD 143811 AB b, HR 8799 c, HR 8799 d, Kepler-37 b, Kepler-42 b, TOI-201 c.
