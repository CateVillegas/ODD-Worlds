# Sistema de diseño de Odd Worlds — "Catálogo"

La interfaz se parece a la página de datos de una revista científica: papel, tinta, filetes finos, números alineados. Por qué esta dirección y no otras: [`docs/diseno/README.md`](../docs/diseno/README.md).

Todo el estilo vive en [`app/globals.css`](app/globals.css). Los componentes usan sus clases; no hay librería de componentes.

## Principios

1. **La tabla manda.** La tarea es comparar candidatos y elegir pocos. El texto es la lectura de la tabla, no un reemplazo.
2. **Cada número trae su contexto.** Rareza "dentro de la pregunta", σ "respecto de la mediana del grupo", TSM con su percentil, la fecha del catálogo en el encabezado.
3. **La confianza está a la vista.** Lo que se entendió, cuántos planetas se analizaron, qué se aflojó, qué dato es calculado o dudoso: nunca escondido en un párrafo.
4. **Nada de estética de "espacio".** Sin fondos oscuros con estrellas, sin degradados, sin brillos.

## Color

| token | valor | uso |
|---|---|---|
| `--paper` / `--paper-2` | `#f5f2ea` / `#ece7db` | fondo / fila elegida y hover |
| `--ink` / `--ink-2` / `--ink-3` | `#1d1b17` / `#5d574c` / `#7a7365` | texto principal / secundario / notas |
| `--rule` | `#d6cfbf` | filetes entre filas |
| `--signal` | `#c2410c` | **lo raro**: barra de rareza, planeta elegido, "por encima de lo típico". Es el único color de acento. |
| `--cool` | `#1f5fa8` | "por debajo de lo típico" y JWST |
| `--ok` / `--warn` / `--bad` | `#3f6b3a` / `#9a6a00` / `#a3271d` | estados de calidad |

- El par `--signal` / `--cool` es el par divergente de la atribución. Pasa el chequeo de daltonismo, contraste y saturación sobre `--paper` (validador de la guía de visualización).
- El texto va en tintas, nunca en el color de un dato. El color va en el marcador de al lado.
- Los estados de calidad se distinguen también por **forma**: círculo lleno (medido), anillo (calculado), anillo punteado (sin error), triángulo (dudoso).

## Tipografía

- **Newsreader** (serif): títulos, nombres de planetas, preguntas, la lectura. Es la voz de "publicación".
- **IBM Plex Sans**: interfaz, etiquetas, notas.
- **IBM Plex Mono**: números que se comparan en columna, filtros, la fecha del catálogo.
- Etiquetas de sección: Plex Sans 11 px, mayúsculas, espaciado 0,08 em, en `--ink-3`.
- Texto largo: como mucho 66 caracteres por línea.
- Números en formato argentino (1.125; 1,6), con `lib/format.mjs`.

## Componentes

- **Filetes, no tarjetas.** Las secciones se separan con una línea de tinta arriba (2 px la marca, 1 px las secciones) y las filas con `--rule`. Sin sombras ni bordes redondeados.
- **Botones:** borde de tinta y fondo transparente; el principal (Preguntar), relleno de tinta. Deshabilitado sigue visible.
- **Gráficos:** marcas finas, grilla de 1 px en `--rule`, la población en tinta tenue, el planeta elegido en `--signal` con anillo del color del papel y rótulo directo. Los ejes son las dos variables que más alejan al planeta de la mediana.

- **Etiquetas de contexto** (enana marrón, período ultracorto, super-puff): texto chico en `--ink-2` con filete `--rule`, nunca en bermellón. El bermellón es solo para "raro"; una etiqueta dice *qué clase* de raro, no cuánto.
- **Valores no usados:** si una variable no entró al modelo (la calculó el archivo), se dice con texto ("calculada por el archivo · no se usa"), no con una barra en cero: un cero diría "típico".
- **Filtros editables:** lo que el modelo entendió se puede corregir en el lugar (filas con filete, controles planos con subrayado). Volver a analizar no pasa por el modelo de lenguaje y lo dice.

## Estados

- **Vacío:** qué hace, qué se puede pedir (con ejemplos que funcionan) y cómo leer los resultados.
- **Cargando:** una línea honesta de qué está pasando y cuánto tarda, sin barras de progreso inventadas.
- **Error:** qué falló y qué hacer (por ejemplo, levantar `python api.py`), con "Reintentar" que solo rehace ese turno.
- **Datos insuficientes:** lo que se entendió, cuántos planetas quedaron y el texto que explica por qué no se puntúa.

## Celular

Una columna. La ficha va debajo de la tabla y, al elegir un planeta, la pantalla se lleva hasta ella. La tabla se desplaza de costado.
