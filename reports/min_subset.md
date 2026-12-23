_Generado por `python -m experiments.min_subset` · catálogo del 2026-12-23 (6488 planetas) · código en 8038cef_

# Tamaño mínimo del subconjunto

30 submuestras por tamaño · modelo de 500 árboles · referencia de 2000 árboles sobre toda la población · umbral actual del grafo: 50.

p10 = el peor 10% de las submuestras.

| población | n | Spearman (mediana / p10) | top 10% compartido (mediana / p10) |
|---|---|---|---|
| catálogo completo (5736) | 20 | 0.91 / 0.83 | 0.67 / 0.33 (k=3) |
| catálogo completo (5736) | 30 | 0.91 / 0.83 | 0.67 / 0.33 (k=3) |
| catálogo completo (5736) | 50 | 0.96 / 0.91 | 0.6 / 0.6 (k=5) |
| catálogo completo (5736) | 75 | 0.97 / 0.95 | 0.75 / 0.62 (k=8) |
| catálogo completo (5736) | 100 | 0.98 / 0.96 | 0.8 / 0.7 (k=10) |
| catálogo completo (5736) | 150 | 0.98 / 0.97 | 0.87 / 0.73 (k=15) |
| catálogo completo (5736) | 200 | 0.98 / 0.97 | 0.85 / 0.8 (k=20) |
| catálogo completo (5736) | 300 | 0.99 / 0.98 | 0.87 / 0.83 (k=30) |
| catálogo completo (5736) | 500 | 0.99 / 0.99 | 0.9 / 0.84 (k=50) |
| R ≤ 4 (3660) | 20 | 0.88 / 0.78 | 0.67 / 0.33 (k=3) |
| R ≤ 4 (3660) | 30 | 0.93 / 0.84 | 0.67 / 0.63 (k=3) |
| R ≤ 4 (3660) | 50 | 0.95 / 0.92 | 0.8 / 0.6 (k=5) |
| R ≤ 4 (3660) | 75 | 0.95 / 0.91 | 0.88 / 0.75 (k=8) |
| R ≤ 4 (3660) | 100 | 0.97 / 0.94 | 0.85 / 0.7 (k=10) |
| R ≤ 4 (3660) | 150 | 0.98 / 0.96 | 0.87 / 0.8 (k=15) |
| R ≤ 4 (3660) | 200 | 0.98 / 0.97 | 0.9 / 0.8 (k=20) |
| R ≤ 4 (3660) | 300 | 0.99 / 0.97 | 0.93 / 0.83 (k=30) |
| R ≤ 4 (3660) | 500 | 0.99 / 0.98 | 0.92 / 0.88 (k=50) |
