# Sistema de diseño de Odd Worlds — "Noche estrellada"

Cielo de noche con un toque de fantasía: índigo profundo, violeta y cian de neón, títulos en serif y las imágenes del JWST como escenario. Reemplaza a la dirección "Catálogo" (papel y tinta). Por qué se cambió: [`docs/diseno/README.md`](../docs/diseno/README.md) y la bitácora.

Todo el estilo vive en [`app/globals.css`](app/globals.css). Los componentes usan sus clases; no hay librería de componentes.

## Principios

1. **Primero se usa, después se lee.** La portada es la herramienta: una frase, el buscador grande y ejemplos para tocar. Las explicaciones viven en páginas aparte de la barra lateral, a las que se va cuando aparece una duda.
2. **Lo visual cuenta la historia con datos de verdad.** La galaxia de la portada y el astrolabio de "La historia" dibujan los planetas reales del catálogo. Los colores salen de `/population` (rareza, dudoso, JWST), nunca de una lista elegida a mano.
3. **Lo ilustrado se declara.** El planeta 3D y el tránsito son dibujos hechos con números (color por temperatura, tamaño por radio, tránsito a escala), y lo dicen al pie. Las fotos del JWST llevan su crédito visible.
4. **La confianza sigue a la vista.** Lo que se entendió, cuántos planetas se analizaron, qué se aflojó y qué dato es calculado o dudoso nunca queda escondido en un párrafo.

## Color

| token | valor | uso |
|---|---|---|
| `--void` / `--night` / `--deep` | `#05041a` / `#0b0930` / `#14114a` | fondo / superficies / hover |
| `--glass` / `--glass-2` | violeta translúcido | paneles con desenfoque detrás |
| `--ink` / `--ink-2` / `--ink-3` | `#eeeaff` / `#bdb7ea` / `#8f89c4` | texto principal / secundario / notas |
| `--violet` / `--cyan` | `#9d8cff` / `#67e8f9` | interfaz: foco, enlaces, puntos comunes |
| `--signal` | `#f0559a` | **lo raro**: puntos raros, planeta elegido, "por encima de lo típico". Es el único color que significa "raro". |
| `--cool` | `#3aa0f0` | "por debajo de lo típico" y JWST |
| `--ok` / `--warn` / `--bad` | `#5fe0a0` / `#f5c060` / `#ff6b6b` | estados de calidad |
| `--gold` | `#e3c07f` | solo adorno (el astrolabio, filetes de capítulo). **Nunca codifica un dato.** |

- El par `--signal` / `--cool` es el par divergente de la atribución. Se validó sobre la superficie oscura con el validador de la guía de visualización (daltonismo, contraste, banda de luminosidad). El par anterior de neón más brillante fallaba la banda de luminosidad.
- El texto va en tintas, nunca en el color de un dato: el color va en el marcador de al lado.
- Los estados de calidad se distinguen también por **forma**: círculo lleno (medido), anillo (calculado), anillo punteado (sin error), triángulo (dudoso).

## Tipografía

- **Cormorant Garamond** (serif de alto contraste): solo títulos grandes (portada, páginas, capítulos). Es la voz de relato. No se usa en datos: fina y chica se lee mal.
- **Urbanist**: nombres de planetas, títulos de sección.
- **IBM Plex Sans**: interfaz, etiquetas, texto.
- **IBM Plex Mono**: números que se comparan en columna, filtros, la fecha del catálogo.
- Números en formato argentino (1.125; 1,6), con `lib/format.mjs`.
- `next/font` descarga las fuentes al compilar y las sirve desde el propio servidor: en uso no hay pedidos a Google.

## Arquitectura de la información

Barra lateral (arriba, como pestañas, en el celular):

- **Explorar.** Sin turnos: la portada (galaxia, buscador, ejemplos, filtros sin escribir, tres pasos). Con turnos: el buscador queda fijo arriba de los resultados (abajo pasaba desapercibido).
- **La historia.** Scrollytelling en seis capítulos: los mundos, el catálogo, lo raro, la duda, el telescopio, tu turno. Escenario fijo con las imágenes del JWST y el astrolabio con los datos.
- **Ideas para preguntar.** Analizar, entender y repreguntar, con preguntas que se tocan y se corren.
- **Cómo leer los resultados.** Rareza, σ, calidad del dato, "para observar", las ilustraciones.
- **Los datos.** Cifras calculadas en vivo desde `/population` y las fuentes.

`?v=historia` (o `ideas`, `guia`, `datos`) abre esa sección directo.

## Componentes

- **Paneles de vidrio** para agrupar (ficha, editor de filtros, tarjetas de ayuda); filetes finos para separar filas.
- **Botón principal** con degradado violeta a rosa; el resto, borde fino y fondo transparente. Deshabilitado sigue visible.
- **Chips de pregunta**: cada ejemplo es un botón; leer una idea y probarla es un clic.
- **Etiquetas de contexto** (enana marrón, período ultracorto, super-puff): texto chico en `--ink-2`, nunca en rosa. El rosa es solo para "raro"; una etiqueta dice *qué clase* de raro, no cuánto.
- **Valores no usados:** si una variable no entró al modelo (la calculó el archivo), se dice con texto ("calculada por el archivo · no se usa"), no con una barra en cero: un cero diría "típico".
- **Gráficos:** marcas finas, grilla tenue, la población en violeta apagado, el planeta elegido en `--signal` con rótulo directo.

## Movimiento

- Cielo con estrellas en tres capas de profundidad, titileo y alguna estrella fugaz; la galaxia gira sola y se arrastra; el planeta de la ficha rota; el tránsito pasa una y otra vez; en "La historia" las capas se mueven a distinta velocidad con el scroll.
- **Con "reducir movimiento" activado** todo se dibuja una vez y queda quieto: sin titileo, sin rotación, sin parallax, sin destellos.

## Imágenes

Las fotos son del JWST (ESA/Webb, CC BY 4.0), en [`public/art/`](public/art/FUENTES.md) con su origen y su crédito. No se retocan los colores de una imagen científica: se oscurecen o desenfocan como fondo, pero no se cambia su tono.

## Estados

- **Vacío:** la portada.
- **Cargando:** una línea honesta de qué está pasando y cuánto tarda, sin barras de progreso inventadas.
- **Error:** qué falló y qué hacer (por ejemplo, levantar `python api.py`), con "Reintentar" que solo rehace ese turno.
- **Datos insuficientes:** lo que se entendió, cuántos planetas quedaron y el texto que explica por qué no se puntúa.

## Celular

Una columna. La barra lateral pasa a pestañas arriba; la galaxia, antes del texto; la ficha, debajo de la tabla. La tabla se desplaza de costado.
