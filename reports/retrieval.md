_Generado por `python -m experiments.retrieval` · catálogo del 2026-12-23 (6488 planetas) · código en 08ba315_

# Búsqueda en la KB

26 consultas etiquetadas (evals/retrieval.jsonl) · top 5 · 343 fragmentos (columna: 188, concepto: 155) · fragmentos más largos que el modelo de embeddings (128 tokens): 2

| grupo | consultas | hit@5 | recall@5 | MRR@5 |
|---|---|---|---|---|
| total | 26 | 0.88 | 0.79 | 0.72 |
| columna por concepto | 4 | 1.0 | 0.92 | 1.0 |
| columna usada por el sistema | 3 | 1.0 | 0.83 | 0.75 |
| documento propio | 3 | 0.67 | 0.67 | 0.5 |
| nombre propio en español | 1 | 1.0 | 1.0 | 0.25 |
| paráfrasis coloquial | 1 | 1.0 | 0.25 | 0.5 |
| semántica | 6 | 1.0 | 0.86 | 0.79 |
| semántica multilingüe | 6 | 0.67 | 0.67 | 0.58 |
| término exacto | 2 | 1.0 | 1.0 | 1.0 |

## Consultas sin ningún relevante en el top 5

- **cómo calcula el sistema si un planeta es raro** → recibió: definicion_de_rareza — La advertencia más importante: raro en el catálogo no es raro en el universo; nasa_is_earth_an_oddball — Rare or just difficult?; definicion_de_rareza — Qué variables se miran…
- **planeta que orbita alrededor de dos estrellas** → recibió: nasa_is_earth_an_oddball — Introducción; nasa_super_earth — Super-Earths and mini-Neptunes; nasa_archive_columns — pl_orbper…
- **planeta liviano como un malvavisco** → recibió: nasa_strange_new_worlds — WASP-12 b — Being eaten by parent star; nasa_gas_giant — Lluvia de Terror; nasa_gas_giant — Rains of Terror Poster…
