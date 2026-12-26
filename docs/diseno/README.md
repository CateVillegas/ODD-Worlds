# Rediseño de la interfaz

Las maquetas se abren directo en el navegador, sin servidor:
[`a-catalogo.html`](a-catalogo.html) · [`b-luz-roja.html`](b-luz-roja.html) · [`c-diagrama.html`](c-diagrama.html).

Las tres usan **los mismos datos reales**: el resultado del pipeline para "planetas rocosos" (radio ≤ 1,6 R⊕), generado por `python -m docs.diseno.muestra` con los mismos nodos que corre el grafo. Comparten el renderizador ([`maqueta.js`](maqueta.js)) y cambian estilo y disposición: se comparan direcciones, no contenidos.

---

## 1. Problemas de la interfaz anterior, por impacto

1. **El resultado era un párrafo.** Un análisis son 20 planetas con score, atribución, calidad, TSM y JWST. En prosa no se pueden ordenar, comparar ni exportar, y el usuario necesita justamente eso: una lista corta para llevar a una propuesta. La API ni siquiera devolvía los datos, solo el texto.
2. **No se veía qué sabe hacer.** Una caja de chat vacía y cuatro sugerencias. Nada decía qué variables se pueden filtrar, qué quiere decir "raro" ni que hay un piso de 100 planetas. Con un chat, el usuario tiene que adivinar las capacidades.
3. **La información de confianza no se veía.** Cuántos planetas se analizaron, qué filtros se aflojaron y qué datos son dudosos o calculados estaban, como mucho, en medio del texto. Es lo que distingue a esta herramienta de una lista cualquiera.
4. **"Raro" sin un "respecto de qué".** Ningún gráfico mostraba dónde cae un planeta frente a la población.
5. **Estética genérica de IA.** Nebulosas violetas, estrellas que titilan, tipografía "espacial", un indicador "en línea" con el nombre del modelo. Es la interfaz de cualquier chatbot de astronomía, y este proyecto dice explícitamente que no es uno.
6. **Funciones que no funcionaban.** El historial de conversaciones vivía solo en memoria del navegador: se perdía al recargar. Y en celular había una barra de navegación inferior con un solo ítem.

## 2. Para quién (resumen; el razonamiento completo está en la bitácora, "Repensar el producto")

Investigadoras e investigadores que arman una propuesta de observación de atmósferas de exoplanetas. Lo que hacen: elegir pocos objetivos defendibles. Lo que necesitan ver: **por qué es raro, si la rareza es creíble, si se puede observar y si alguien ya lo pidió**. La interfaz se ordena alrededor de esas cuatro preguntas; el lenguaje natural es la forma de pedir, no la forma de mostrar.

## 3. Tres direcciones

| | A — Catálogo | B — Luz roja | C — Diagrama |
|---|---|---|---|
| Idea | La página de datos de un paper | La sala de control de un observatorio de noche | Afiche científico suizo |
| Colores | Papel `#f5f2ea`, tinta `#1d1b17`, bermellón `#c2410c` para "raro", azul `#1f5fa8` para "por debajo" | Casi negro `#0e0b0a`, texto cálido, rojo `#ff5b3d` solo en datos, ámbar para avisos | Blanco, negro, cobalto `#1f3fff`, naranja para el planeta elegido |
| Tipografía | Newsreader (serif, títulos y nombres) · IBM Plex Sans · IBM Plex Mono para números | JetBrains Mono para todo · Instrument Sans para texto largo | Archivo (grotesca, muy grande) · Martian Mono |
| Espaciado | Aireado, columnas de lectura de ~64 caracteres | Denso, tres paneles fijos | Grandes márgenes, jerarquía por tamaño |
| Componentes | Filetes finos en vez de tarjetas; tablas como en una revista | Paneles con borde de 1 px, barras segmentadas tipo instrumento | Píldoras, bloques de color de fondo |
| Detalle reconocible | El símbolo del planeta con una luna bermellón; las notas de calidad como notas al margen | El modo luz roja, que tiene una razón de ser (visión nocturna) | La figura gigante con el planeta rotulado como en un paper |

> **Actualización (diciembre):** la dirección A se reemplazó por "Noche estrellada" (reglas en [`frontend/DESIGN.md`](../../frontend/DESIGN.md)). El "Catálogo" funcionaba como mesa de trabajo, pero se sentía sin vida y escondía el buscador; quien la usó pidió algo que transmitiera la mística del espacio. Lo que se conservó de A: la confianza a la vista, el rosa (antes bermellón) solo para "raro" y los estados de calidad con forma. El porqué completo está en la bitácora. Lo que sigue es el registro de la primera decisión.

## 4. Elección: A, con la figura grande de C

**Por qué A.**
- **Le habla al usuario en su idioma.** Quien arma una propuesta lee tablas y figuras de papers todos los días. Una interfaz que se parece a un catálogo impreso comunica lo que el producto promete: "raro" se calcula, no se opina.
- **Es distinta.** Casi toda interfaz de astronomía es oscura con estrellas. Papel y tinta no se confunden con nada.
- **La tabla manda.** La tarea es comparar 20 candidatos y elegir pocos; la lista tiene que ser lo primero y la ficha, lo que la explica.

**Por qué no B.** Es la más cercana al cliché (interfaz oscura de "espacio") y su densidad tiene un costo: nombres partidos en tres líneas, texto chico sobre negro para leer un rato largo, y un diseño de tres paneles que no se adapta bien al celular. Lo de la luz roja es una buena historia, pero no es donde se usa esta herramienta: las propuestas se escriben de día, en un escritorio.

**Por qué no C, pero qué se toma.** La figura grande es lo mejor de C: ver un planeta solo, lejos de la nube, explica "raro" mejor que cualquier número. Pero poner la figura antes de la lista invierte la tarea (se mira un planeta antes de elegir cuál), y la grotesca enorme con botones píldora se parece a cualquier landing de software. De C se toma el tamaño de la figura dentro de la ficha.

**Lo que mostraron los datos reales al armar las maquetas** (y que la interfaz tiene que hacer visible):
- En el gráfico masa-radio, los planetas con masa calculada por el archivo caen sobre una **curva perfecta**: la fórmula. Es la mejor explicación posible de por qué "valor calculado" importa.
- Sin separar los datos dudosos, 16 de los 20 primeros rocosos eran sospechosos (`reports/quality_by_query.md`). De ahí salió la lista aparte.

## 5. Reglas del sistema de diseño

Están en [`frontend/DESIGN.md`](../../frontend/DESIGN.md), que es lo que se aplica en el código.
