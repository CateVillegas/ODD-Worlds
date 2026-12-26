# Sistema de diseño de Odd Worlds — "Noche estrellada"

Cielo de noche con un toque de fantasía, tratado como una publicación: arte de NASA/JPL y fotos del JWST a pantalla completa, títulos en serif, filetes dorados, numeración y mucho aire. Reemplaza a la dirección "Catálogo" (papel y tinta). Por qué se cambió: [`docs/diseno/README.md`](../docs/diseno/README.md) y la bitácora.

Todo el estilo vive en [`app/globals.css`](app/globals.css). Los componentes usan sus clases; no hay librería de componentes.

## Principios

1. **Primero se usa, después se lee.** La portada es la herramienta: una frase, el buscador grande y ejemplos para tocar. Las explicaciones viven en páginas aparte de la barra lateral, a las que se va cuando aparece una duda.
2. **Lo visual cuenta la historia con datos de verdad.** La galaxia de la portada y el astrolabio de "La historia" dibujan los planetas reales del catálogo. Los colores salen de `/population` (rareza, dudoso, JWST), nunca de una lista elegida a mano.
3. **Lo ilustrado se declara.** El planeta 3D y el tránsito son dibujos hechos con números (color por temperatura, tamaño por radio, tránsito a escala), y lo dicen al pie. Las fotos del JWST llevan su crédito visible.
4. **Nada de la receta genérica.** Sin degradados violeta a rosa en botones ni textos, sin tarjetas de vidrio por todos lados, sin íconos de un set cualquiera, sin nubes de partículas violetas. Es lo que hace que una página parezca una más de las miles hechas con IA.
5. **La confianza sigue a la vista.** Lo que se entendió, cuántos planetas se analizaron, qué se aflojó y qué dato es calculado o dudoso nunca queda escondido en un párrafo.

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
| `--gold` / `--gold-line` | `#e3c07f` | solo adorno: la marca, filetes, numeración, el astrolabio. **Nunca codifica un dato.** |
| `--ivory` | `#f4ead2` | títulos grandes y el botón principal |

- El par `--signal` / `--cool` es el par divergente de la atribución. Se validó sobre la superficie oscura con el validador de la guía de visualización (daltonismo, contraste, banda de luminosidad). El par anterior de neón más brillante fallaba la banda de luminosidad.
- El texto va en tintas, nunca en el color de un dato: el color va en el marcador de al lado.
- Los estados de calidad se distinguen también por **forma**: círculo lleno (medido), anillo (calculado), anillo punteado (sin error), triángulo (dudoso).

## Marca

- **Símbolo:** un sistema dibujado como astrolabio, en línea dorada fina: una estrella, una órbita inclinada con planetas sobre ella y **uno solo fuera de la órbita, en rosa**. Es el producto en un dibujo: el mundo raro. Está en `components/logo.tsx` y, simplificado, en `app/icon.svg` (favicon).
- **Logotipo:** *Odd* en Cormorant itálica rosada + Worlds en Cormorant recta marfil, con la bajada "mundos fuera de órbita" en versalitas doradas.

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

- **Portada en tres movimientos:** I, el héroe: texto en flujo normal a la izquierda (título, buscador, ejemplos y tres cifras reales) y los Acantilados Cósmicos de Carina (foto del JWST) como panel a la derecha que se funde con la noche. Antes iba una ilustración del sistema K2-138, pero el original es de poco detalle y a ese tamaño parecía un boceto al lado del resto del arte; no se retoca ni se recolorea, así que se cambió por otra imagen. Nada va encima del cuadro: la primera versión ponía el texto sobre la imagen y en una notebook con zoom el título tapaba la estrella y las cifras quedaban cortadas. Los tamaños dependen también del alto de la pantalla (`vh`), no solo del ancho; II, el mapa (la galaxia, en marfil y azul pálido con órbitas doradas, dentro de esquinas de encuadre), con título y explicación lado a lado para que entre entero en una pantalla baja; III, las tres maneras de preguntar como arcos con íconos de línea dorada dibujados para esta marca.
- **Páginas de ayuda:** cabecera con arte a todo el ancho y título en serif; contenido en columnas separadas por filetes, con numeración romana.
- **Barra lateral como índice:** números dorados en mono, filetes entre ítems, el activo marcado con ✦. Sin íconos genéricos ni bloques resaltados.
- **Botón principal** marfil sólido; el resto, borde fino transparente que se vuelve dorado al pasar. Deshabilitado sigue visible.
- **Ejemplos como lista editorial:** número dorado, pregunta en serif itálica y una flecha que aparece al pasar. Cada ejemplo es un botón: leer una idea y probarla es un clic.
- **La sesión es una bitácora:** cabecera con el arte de la portada atenuado ("Tu bitácora", cuántas entradas y análisis), buscador fijo abajo, como en cualquier conversación, en una barra opaca con filete dorado arriba (fijo arriba no se entendía dónde escribir), y una línea de tiempo dorada con un nodo numerado por turno (rosa si fue un análisis). La pregunta va en tamaño de lectura con la etiqueta "Tu pregunta", nunca como título: es texto del usuario, con sus errores. La respuesta lleva su clase (Respuesta, Análisis, Sobre el resultado) y las preguntas que sugiere el sistema van al margen como botones (`lib/suggest.mjs`, con test).
- **ORBIT tiene cara:** un planetita-robot propio (cabeza redonda con pantalla, anillo dorado inclinado como el astrolabio, antena con el planeta rosa de la marca), en `components/orbit-avatar.tsx`. Firma cada respuesta ("ORBIT · Búsqueda en el catálogo") y late la antena mientras piensa. Flota y parpadea; con "reducir movimiento" queda quieto. Es un ícono chico, no una ilustración que compita con el arte.
- **Una búsqueda en el catálogo usa la misma gramática que un análisis:** qué busqué y en qué orden, tres cifras (cumplen, raros de la lista, ya los mira el JWST), la lectura, la tabla con la columna ordenada resaltada en dorado y marcas con forma y palabra (◆ raro, dato dudoso, JWST), la ficha al costado y "Buscar los raros de este grupo" como paso siguiente.
- **Un análisis se lee de arriba hacia abajo y de lo corto a lo largo:** filtros entendidos; tres cifras (analizados, para observar, apartados); la lectura del modelo recortada a dos oraciones con "Leer la lectura completa" (`lib/lead.mjs`, con test), porque un bloque de seis oraciones arriba de la tabla abrumaba a quien llega por primera vez; después las secciones numeradas I y II con una línea de qué son y el método plegado en "Cómo se ordenan". La ficha queda al costado.
- **Paneles de vidrio** solo donde agrupan datos (ficha, editor de filtros); filetes finos para separar filas.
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
