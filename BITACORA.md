# Odd Worlds — Bitácora técnica

Registro de decisiones, pasos y explicaciones del proyecto.
Técnico pero explicado simple: para estudiar antes de la entrevista y como base para un paper.

Última actualización: 2026-12-23 (v2)

> **Cómo leer esta bitácora.** La v1 (septiembre) documentaba decisiones que el código
> no siempre cumplía. Una auditoría en diciembre lo encontró y la v2 lo corrigió. Las
> secciones de abajo ya están actualizadas; lo que cambió y por qué está en
> [v2: auditoría y correcciones](#v2-auditoría-y-correcciones). Regla desde la v2: **ningún
> número de este documento sale de otro lugar que un script del repo**; cada uno cita su
> reporte en `reports/`.

---

## Qué es Odd Worlds

**El problema.** Hay más de 6.000 exoplanetas confirmados. Quien arma una propuesta de observación (pedir tiempo de telescopio) necesita encontrar los que son estadísticamente raros *y* que además se pueden observar. Hoy eso se hace bajando un CSV y abriendo un notebook.

**La solución.** Una herramienta que responde en lenguaje natural y en español: cuáles planetas son anómalos, en qué son anómalos y cuáles de esos vale la pena observar.

**Lo que NO es.** Un chatbot de astronomía. El modelo de lenguaje (Gemini) no aporta ni un dato: interpreta la pregunta, elige el camino en el grafo y redacta con los números que devolvieron las herramientas. Todos los datos salen del catálogo público de la NASA.

**Las cuatro reglas de producto:**

1. **"Raro" se calcula, no se opina.** El score sale de Isolation Forest.
2. **Se dice en qué es raro.** Cada resultado trae atribución por variable, en la misma escala que ve el modelo.
3. **Raro no alcanza: tiene que ser observable y no estar ya observado.** Se ordena por TSM (Kempton+2018) y se descartan los que ya tienen observaciones del JWST aprobadas.
4. **Se distingue anomalía real de mala medición.** Cuatro estados de calidad: sospechoso, valor calculado, sin error reportado, ok. Se marca, no se descarta en silencio.

---

## Repensar el producto (diciembre)

Después de la auditoría técnica quedó una pregunta más incómoda: **¿esto le sirve a alguien, o es un chatbot más?**

**¿El problema existe?** Sí. El tiempo del JWST es muy competido: en el ciclo 5 se presentaron 2855 propuestas y se aprobaron 254 ([STScI, resultados del ciclo 5](https://www.stsci.edu/contents/newsletters/2026-volume-43-issue-01/jwst-cycle-5-proposal-selection)), y "atmósferas de exoplanetas" fue la categoría con más horas recomendadas. Elegir objetivos es parte de cada propuesta.

**¿Ya lo resuelve otro?** En parte. Hay marcos publicados para priorizar objetivos ([Fortenbach & Dressing 2020](https://arxiv.org/abs/2002.01495); Hord et al. para candidatos de TESS): agrupan planetas por radio y temperatura y, dentro de cada grupo, los ordenan por TSM. Responden **"¿cuál es el mejor objetivo de un tipo conocido?"**. Lo que no responden es **"¿cuál es raro, y por lo tanto tiene una pregunta científica propia, y todavía nadie lo pidió?"**. Una propuesta se gana con el caso científico, y una anomalía *es* un caso científico ("¿por qué este planeta es tan denso?"). Ese es el hueco.

**Lo que era distintivo y la interfaz escondía.** Lo propio de este proyecto no es la conversación: es el cálculo. Rareza con explicación por variable, calidad del dato, observabilidad y estado en el JWST, todo junto. El chat convertía eso en un párrafo, y un párrafo no se ordena, no se compara y no se lleva a una propuesta.

**El cambio.** De chatbot a **mesa de trabajo para elegir objetivos**:
1. Se pide en lenguaje natural (el lenguaje es la forma de pedir, porque armar filtros a mano es lo que hoy obliga a abrir un notebook).
2. Se ve lo que el sistema entendió: los filtros, cuántos planetas analizó, qué aflojó.
3. Una lectura corta arriba: el patrón y las advertencias.
4. La tabla: los 20 más raros, con en qué son raros (y hacia qué lado), la calidad del dato, TSM y JWST. Los recomendados, marcados.
5. La ficha de cada planeta: la atribución por variable y **dónde cae frente a la población**, que es lo que responde "¿raro respecto de qué?".
6. Los datos dudosos, aparte y visibles.
7. Exportar la lista.

El análisis de interfaz, las tres direcciones visuales y la elección están en [`docs/diseno/README.md`](docs/diseno/README.md).

**Nombre: Odd Worlds, no ORBIT.** "ORBIT" no dice nada y lo usan decenas de productos. "Odd Worlds" (mundos raros) dice qué hace, era el nombre del repo y los prompts ya lo usaban.

**Lo que esto no prueba.** Que el hueco exista para usuarios reales es una hipótesis: no hablé con nadie que escriba propuestas. El paso siguiente de producto es mostrarle la herramienta a 3 a 5 investigadores y mirar qué hacen con la tabla. Y hay una alerta que salió de los propios datos: entre los rocosos, más de la mitad del top es raro por la relación masa-radio, y casi todos esos tienen la masa calculada por una fórmula. Si la rareza de la mayoría es un artefacto, el valor del producto depende de poder separar lo medido de lo calculado. Eso es lo que mide el experimento de la fase 3.

### Segunda vuelta: qué valor aporta de verdad (diciembre)

La pregunta fue directa: ¿qué valor aporta esto, sin optimismo? Respuesta, separando lo que está medido de lo que no.

**Lo que el sistema hacía mal, aunque cada pieza estuviera testeada.** El modelo puntuaba con valores que nadie midió. En todo el catálogo, el top eran objetos de imagen directa y velocidad radial con un radio de ~12 radios terrestres puesto por una fórmula. Entre los rocosos, la mitad eran planetas cuya masa salió de la misma fórmula que su radio. El sistema "descubría" la relación masa-radio del archivo. Es el tipo de error que hace que un usuario experto deje de confiar en todo lo demás. Ese era el riesgo de producto más grande, más que cualquier detalle de la interfaz.

**Lo que hace bien ahora (y se puede verificar en `reports/lenses.md`):**
- Compara cada planeta solo en lo medido. Entre los gigantes aparecen objetos que la literatura ya conoce como raros: super-puffs (Kepler-51 d, Kepler-87 c, TOI-791 b), júpiteres ultracalientes (KELT-9 b), compañeros de imagen directa en órbitas enormes. Que el método **redescubra clases conocidas** es la evidencia de que mide algo físico y no ruido.
- Dice qué clase de raro es cada uno (etiquetas con criterio publicado) y si está listo para pedir el JWST o primero necesita que le midan la masa.
- Funciona sin modelo de lenguaje: filtros editables, link reproducible, CSV.

**Lo que no aporta, y no hay que vender:**
- No descubre planetas: ordena un catálogo público. Un experto con un notebook llega a la misma lista en una tarde. El valor es que esa tarde se vuelve un minuto, con la calidad del dato a la vista y sin errores de procedencia que un notebook apurado sí comete. Es una herramienta de *triage*, no de ciencia nueva.
- "Raro en el catálogo" mezcla física con sesgos de detección y con la decisión del archivo de incluir objetos de hasta 30 masas de Júpiter. Las etiquetas lo hacen visible; no lo resuelven.
- El usuario sigue siendo una hipótesis. Hay una señal nueva, que salió de los datos: entre los rocosos raros, **ninguno** de los recomendados tiene la masa medida. Para ellos el paso útil no es el JWST sino velocidad radial. Puede que el usuario real sea quien elige objetivos de seguimiento en tierra, no quien escribe la propuesta del JWST. Es lo primero que preguntaría en una prueba con usuarios.

## Decisiones de arquitectura

### Por qué un grafo y no una cadena lineal

El flujo tiene un ciclo: si la consulta deja muy pocos planetas (< 100), el sistema afloja los filtros y vuelve a consultar, hasta 3 veces. Una cadena lineal no puede hacer eso. LangGraph permite definir ese ciclo como código testeable.

### El LLM interpreta; el código decide

Tres llamadas posibles por pregunta y todas con un rol acotado:
- **route** clasifica la intención (salida estructurada validada con pydantic).
- **parse_filters** traduce la pregunta a condiciones (salida estructurada validada).
- **explain / report / followup** redactan con datos que ya vienen calculados.

Qué nodo sigue lo decide siempre Python: `after_route`, `after_parse`, `after_query` son funciones puras con tests.

### Por qué cada pieza se construye por separado

Orden innegociable: KB primero, después catálogo + modelo de anomalías, recién ahí el grafo. Si armás el grafo antes, debuggeás cinco piezas a la vez.

### Estructura modular por capas

```
odd_worlds/
  kb/        build.py, search.py           ← base de conocimiento
  catalog/   fetch.py, anomaly.py, filters.py ← datos, anomalías y filtros
  agent/     graph.py, prompts.py, llm.py  ← grafo, prompts y acceso a Gemini
experiments/ scripts que producen los números de reports/
evals/       evaluador end-to-end y set de recuperación etiquetado
tests/       suite sin Gemini ni internet
```

### Por qué sin vector store

La KB tiene unos cientos de fragmentos (343 en la v2, ver `reports/retrieval.md`). La búsqueda exhaustiva en numpy es exacta y más simple que levantar una base vectorial.

### Por qué embeddings locales y multilingües

`paraphrase-multilingual-MiniLM-L12-v2`: no gasta API, funciona sin internet, saca una llamada externa del camino crítico, y es multilingüe porque las fuentes están en inglés y el usuario pregunta en español. En ejecución el modelo se carga con `local_files_only=True`: el sistema no sale a internet.

**Límite que no estaba documentado:** el modelo solo mira los primeros **128 tokens** de cada texto. Lo que excede se descarta sin aviso. Ver chunking.

### Búsqueda: híbrida, pero no como se pensó al principio

La idea original: BM25 para términos exactos (`pl_orbeccen`), semántica para paráfrasis ("planetas que se achicharran"), fusionadas con Reciprocal Rank Fusion (k=60).

**Lo que se midió en la v2** (26 consultas etiquetadas, `evals/retrieval.jsonl`): con el usuario en español y el corpus en inglés, BM25 sobre palabras comunes solo coincidía con el único documento en español y **empeoraba la fusión por debajo de la búsqueda semántica sola**. Pero en términos exactos la semántica sola fallaba. Decisión: BM25 solo con **términos que no dependen del idioma** (identificadores con `_` o con dígitos: `pl_orbeccen`, `TRAPPIST-1`, `Kepler-16`), y el resto lo decide el coseno. Además, RRF no suma puntos de BM25 a documentos con score 0 (antes los empates en cero recibían puntos según su posición en el array).

Recorrido completo, una medición por cambio:

| versión | cambio | hit@5 | recall@5 | MRR@5 | reporte |
|---|---|---|---|---|---|
| v1 | original | 0.5 | 0.44 | 0.3 | `retrieval_v1.md` |
| v2 | BM25 sin palabras vacías + RRF sin empates en cero | 0.46 | 0.36 | 0.34 | `retrieval_v2_bm25.md` |
| v3 | fragmentos de 128 tokens | 0.38 | 0.31 | 0.3 | `retrieval_v3_chunks.md` |
| v4 | un resultado por sección | 0.46 | 0.38 | 0.32 | `retrieval_v4_dedupe.md` |
| v5 | BM25 solo con identificadores | 0.77 | 0.7 | 0.68 | `retrieval_v5_lexical.md` |
| final | todas las tablas de columnas, con etiqueta | 0.88 | 0.79 | 0.72 | `retrieval.md` |

Dos lecciones: (1) un cambio correcto (v3: que el modelo vea el fragmento entero) puede bajar la métrica porque destapa otro problema (más fragmentos en español llenando el top); (2) las etiquetas de `evals/retrieval.jsonl` las escribió quien hizo los cambios: conviene que alguien más las revise.

### Por qué dos estrategias de chunking

- **Prosa:** corte por sección markdown, con el título del documento y de la sección arriba de cada fragmento. Si la sección no entra en **128 tokens del modelo** (medidos con su tokenizer, no en palabras), se parte con solapamiento de 15 palabras. En la v1 eran hasta 400 palabras: 35 de 130 fragmentos quedaban truncados (`retrieval_v1.md`).
- **Columnas:** un fragmento por columna, sin cortar, con su etiqueta legible ("Planet Radius [Earth Radius]"). La v1 leía solo la tabla más larga de la página; la v2 lee las 14 y entran columnas que el sistema usa (`pl_controv_flag`, `st_teff`, `discoverymethod`, `pl_nobs_jwst_*`).

### Por qué un prompt por tarea

Un prompt optimizado para dos objetivos promedia y no logra ninguno:
- `EXPLAIN`: para alguien curioso sin formación técnica. Sin jerga, comparaciones cotidianas, termina con **exactamente dos** preguntas que el sistema puede analizar. Las fuentes las agrega el código, no el LLM.
- `REPORT`: preciso, con los números, **sin adornos** (la v1 pedía "entusiasmo", contra este diseño).
- `ROUTER`, `FILTERS`, `FOLLOWUP`: cada uno con su tarea.

---

## Base de conocimiento

**Fuentes (lista blanca, sin crawling):** 7 páginas de la NASA (`PROSE_SOURCES`), la documentación de columnas `API_PS_columns.html` (`COLUMNS_SOURCE`) y `rareza.md`, documento propio con fuentes citadas. Todo lo descargado queda en `data/kb/raw/`, incluida la tabla de columnas (en la v1 se leía directo de la URL y no quedaba copia). Una descarga que devuelve un error HTTP falla en vez de guardar la página de error como contenido.

**Por qué existe:** sin conocimiento previo el usuario no sabe qué preguntar, y cualquier filtro que se le ocurra probablemente deje pocos planetas. La KB explica el dominio y sugiere preguntas analizables.

---

## Catálogo y modelo de anomalías

### El catálogo: snapshot versionado y con procedencia

Tabla PSCompPars del NASA Exoplanet Archive vía TAP. El snapshot queda **versionado en el repo** (`data/catalog/`) con un `meta.json` (fecha y query exacta): el catálogo cambia todas las semanas y sin snapshot ningún número sería reproducible.

**Lo que la v1 no sabía:** PSCompPars **completa** masas y radios faltantes con una relación masa-radio (Chen & Kipping 2017) y lo marca en las columnas de referencia. La v2 baja `pl_bmassprov` y la referencia de cada variable. Según `reports/catalog_profile.md`, entre los 5736 planetas completos, la masa es calculada en 2875, medida en 2013 y masa mínima (Msini) en 848; masa o radio calculados en 4021. Es decir: **para la mayoría del catálogo, masa y radio no son dos mediciones independientes**, y una "rareza" en el plano masa-radio puede ser de la fórmula y no del planeta. Por eso "valor calculado" es un estado de calidad propio.

### Variables del modelo: cinco, sin excentricidad

`pl_orbper`, `pl_rade`, `pl_bmasse`, `pl_dens`, `pl_eqt`. Período, radio, masa y densidad en log.

**Por qué se sacó la excentricidad** (`reports/eccentricity.md`): de 5220 planetas con las 6 variables, 3103 tienen excentricidad exactamente 0 y solo 14 de esos traen error; 2374 vienen de la tabla KOI DR25 de Kepler, que ajusta órbitas asumiéndolas circulares. Es una convención, no una medición. Con ella adentro, la excentricidad era driver de 10 del top 20: planetas con excentricidad medida que parecían raros frente a una población de ceros asumidos. Se compararon tres modelos (actual, sin excentricidad, con un indicador 0/1 de "medida"); el indicador no lo resolvía (17 del top 20 iguales al actual). Criterio fijado antes de ver los resultados: el modelo más simple que no dependa de la convención. Costo: se pierden anomalías genuinas de órbitas muy excéntricas; la excentricidad queda como contexto y como filtro.

### Por qué log y no StandardScaler

Isolation Forest elige una variable al azar y corta en un valor al azar entre el mínimo y el máximo. Una transformación afín por variable (StandardScaler) no cambia nada: los mismos puntos quedan del mismo lado del corte. Lo que importa es la forma: si el período va de 0,1 a millones de días, casi todo está amontonado abajo y los cortes caen en la zona vacía. Con log, el rango se reparte.

### Atribución: z-score robusto en la escala del modelo

El score viene del modelo mirando las 5 variables juntas. La atribución es posterior: por variable, cuántas dispersiones se aleja de la mediana (mediana y MAD, robustos a outliers).

Dos correcciones de la v2:
- **Misma escala que el modelo.** La v1 calculaba el z-score sobre valores crudos mientras el modelo veía log: una variable con cola larga hacía "extremo" a medio catálogo y la explicación no correspondía al score.
- **MAD escalada por 1,4826.** Sin ese factor, "z > 3" equivalía a ~2 desviaciones estándar.

El z-score **conserva el signo** (cambio de diciembre, al rediseñar la interfaz): positivo es por encima de la mediana. Antes se guardaba en valor absoluto y la explicación solo podía decir "densidad rara", no "más densa de lo normal". Para elegir las variables que más empujan se usa la magnitud. Test: `test_atribucion_conserva_la_direccion`.

Cuando el score es alto pero ninguna variable es extrema, la rareza está en la **combinación** de parámetros.

### Cantidad de árboles: 500, con un criterio explícito

`reports/stability.md`: 10 semillas independientes por cantidad de árboles, comparando el top 20 contra una referencia de 5000 árboles. Criterio: la menor cantidad cuyo **peor caso** entre semillas comparte al menos 18 del top 20 con la referencia. Con 500: media 18.7, rango 18–19. Con 300: media 18.6 pero un peor caso de 17.

**Corrección:** la v1 decía "300 árboles: 19/20 coinciden con 500". Usaba `random_state=42` en todas las corridas, así que los 300 árboles eran idénticos a los primeros 300 de 500: comparaba una corrida consigo misma.

### Datos faltantes: descartar, no imputar

Se descartan los planetas sin las variables del modelo. Imputar inventa datos: un planeta con un valor imputado que sale "anómalo en esa variable" sería un falso positivo nuestro. Matiz que la v1 no veía: el catálogo **ya imputa** masas y radios (ver procedencia). No lo deshacemos, pero lo marcamos.

### Contamination

Solo mueve el umbral de la etiqueta binaria; el ranking por score no cambia y el producto usa el ranking.

### Calidad: cuatro estados

Se reporta el más grave:
- **sospechoso**: confirmación cuestionada (`pl_controv_flag`), densidad físicamente imposible, o incertidumbre mayor que media dispersión de la población en la escala del modelo (la v1 usaba error relativo > 50%, que explota con valores cercanos a 0).
- **valor calculado**: masa o radio completados por el archivo.
- **sin error reportado**: alguna variable sin incertidumbre. En la v1 contaba como limpio, porque `NaN > umbral` da `False`.
- **ok**.

Sobre el catálogo completo (`reports/catalog_profile.md`): valor calculado 3944, ok 1102, sin error reportado 389, sospechoso 301.

### La calidad no depende de la consulta (corrección de diciembre)

Al preparar las maquetas del rediseño con datos reales apareció esto: para "planetas rocosos", 19 de los 20 primeros eran "sospechosos". La causa: el criterio de incertidumbre alta compara el error con la dispersión de la población, y esa dispersión se medía **dentro del subconjunto de la pregunta**. Entre los rocosos el radio varía poco, así que casi cualquier error parecía enorme. El mismo planeta cambiaba de estado según lo que se preguntara.

Ahora la dispersión de referencia es la del catálogo completo: el estado es una propiedad de la medición, no de la pregunta. La rareza sí sigue midiéndose dentro del subconjunto, porque "raro entre los rocosos" es justamente la pregunta.

`reports/quality_by_query.md`: entre los rocosos, los sospechosos bajan de 599 a 73 (de 1125); entre los de tránsito, de 596 a 254. Test: `test_la_calidad_no_depende_de_la_pregunta`.

Lo que **no** cambia: aun así, 16 del top 20 de los rocosos siguen siendo sospechosos. Tiene lógica: un dato roto (una densidad imposible) es, por definición, lo más "raro" del catálogo. Eso lo resuelve la sección siguiente.

### Los sospechosos van en una lista aparte

Aunque la calidad ya no dependa de la pregunta, un dato roto sigue siendo lo más raro del catálogo: una densidad físicamente imposible queda lejísimos de todo. Compartiendo ranking con los planetas buenos, los datos rotos ocupaban los primeros puestos (16 de 20 entre los rocosos, `reports/quality_by_query.md`) y el usuario tenía que saltearlos a mano.

Ahora `score` separa: `results` son los 20 más raros **sin** sospechosos, y `suspects` los 10 más raros **entre** los sospechosos, cada uno con su motivo. La regla de producto era "se marca, no se descarta en silencio": siguen visibles, en su propia sección, y el informe dice cuántos son y por qué. Tests: `test_los_sospechosos_van_aparte`, `test_informe_y_seguimiento_conocen_a_los_sospechosos`.

Alternativa descartada: sacar los sospechosos antes de entrenar Isolation Forest. Cambiaría la población contra la que se mide la rareza de los demás según un criterio de calidad, y un sospechoso por "confirmación cuestionada" puede tener parámetros normales. Separar después de puntuar no toca el modelo.

### La rareza depende de la consulta

El grafo corre Isolation Forest sobre el subconjunto filtrado de cada pregunta: un planeta puede ser normal entre todos y rarísimo entre los terrestres. Consecuencia que hay que saber decir: los scores no son comparables entre consultas (son percentiles dentro de cada subconjunto).

### Tamaño mínimo: 100 planetas (empezó en 50)

`reports/min_subset.md`: para cada n, 30 submuestras al azar; se compara el ranking del modelo entrenado solo con esos n planetas contra el de un modelo entrenado con toda la población, sobre los mismos planetas. Dos poblaciones: el catálogo completo y planetas con R ≤ 4.

- El orden general se conserva bien incluso con pocos planetas (Spearman mediano 0.91 con n=20 en el catálogo completo).
- Lo que importa es el **tope** del ranking, que es lo que ve el usuario: con n=50 el top 10% compartido tiene mediana 0.6 (catálogo completo) y 0.8 (R ≤ 4); con n=100, 0.8 y 0.85.

**Decisión (diciembre):** el piso pasó de 50 a 100. Con 50, de cada 10 planetas que el sistema muestra arriba, la mitad de las veces solo 6 o menos coinciden con los que mostraría un modelo con toda la información. Para una herramienta que recomienda dónde gastar tiempo de telescopio, eso es demasiado azar. Costo: más preguntas terminan en "datos insuficientes" o en filtros aflojados; el sistema lo dice en los dos casos. Test: `test_entre_50_y_100_planetas_no_se_puntua`.

**Por qué Spearman solo no alcanzaba:** Spearman mide si *todo* el orden se parece. Pero un ranking puede tener 0.96 de Spearman y aun así cambiar quién está arriba, porque arriba hay pocos puntos y se pesan igual que los cientos de abajo. Por eso se mide también el top compartido.

**Corrección de la v1:** justificaba el 50 con "la fracción de planetas con score > 0,5". Esa métrica baja al crecer n aunque el ranking sea igual de bueno (con más puntos aparecen extremos más extremos y el máximo normalizado se estira): no medía confiabilidad.

### Fase 3: los valores calculados deforman el ranking (diciembre)

**Lo que se vio primero.** La mitad del catálogo tiene un valor que nadie midió: a 2875 planetas el archivo les completó la masa con una relación masa-radio y a 1146 el radio. Solo 1698 tienen las dos cosas medidas. En el gráfico masa-radio de la interfaz, los de masa calculada caen sobre una curva perfecta: es la fórmula, no la naturaleza. Entre los rocosos, 11 del top 20 eran raros "por masa y radio" con la masa calculada; en todo el catálogo, el top estaba lleno de objetos de imagen directa y velocidad radial con radio calculado (~12 radios terrestres, el valor que la fórmula le pone a cualquier gigante).

**La pregunta.** ¿Esos puntos calculados cambian qué planetas *medidos* parecen raros? Si cambian, el modelo aprende "lo normal" de una fórmula.

**El experimento** (`experiments/measured_only.py`, `reports/measured_only.md`). Se puntúan siempre los mismos 1698 planetas medidos y se compara su top 20 contra el del modelo entrenado con todo el catálogo:

| entrenado con | top 20 compartido (media de 10) |
|---|---|
| todo, otra semilla (ruido) | 17,9 |
| subconjuntos al azar del mismo tamaño (control) | 17,4 |
| solo planetas medidos | 12,2 |

El control es la parte importante: entrenar con menos planetas, por sí solo, casi no cambia el top (17,4 contra 17,9 de ruido). Sacar los calculados lo cambia mucho más (12,2), y los rangos no se tocan. El efecto es de calidad, no de tamaño.

**La predicción, escrita antes de correrlo** (está en el docstring, en un commit anterior al reporte): esperaba ~10/20 para "solo medidos" y ~15/20 para el control. La dirección acertó. El mecanismo, a medias: predije que entrarían planetas chicos (pasaron de 40% a 50% del top), pero el cambio más grande fue otro. Salen júpiteres ultracalientes (KELT-9 b, WASP-12 b, TOI-2109 b) y entran planetas de órbita ancha con todo medido (HR 8799 c y d, COCONUTS-2 b) y algunos chicos (Kepler-37 b, Kepler-42 b). Los 1146 de radio calculado eran casi todos de órbita larga: llenaban esa zona y hacían parecer comunes a los que de verdad están ahí.

Por qué se escribe la predicción antes: después de ver un resultado, cualquier resultado tiene una explicación que suena bien. Escribirla antes es la única forma de saber si uno entendía el sistema o lo está racionalizando.

**Decisión:** cada planeta se compara solo en lo que se midió. Ver la sección siguiente.

### Cada planeta se compara solo en lo que se midió

Tres comparaciones (`LENSES` en `anomaly.py`), en orden de preferencia:

| comparación | variables | quién entra a entrenar |
|---|---|---|
| `completo` | las 5 | masa y radio medidos |
| `sin_masa` | período, radio, temperatura | todo el que tenga el radio medido |
| `sin_radio` | período, masa, temperatura | todo el que tenga masa medida o masa mínima (msini) |

Cada planeta se puntúa en la primera comparación para la que tiene todo medido **y** que reúne al menos 100 comparables dentro de la pregunta (el mismo piso de `reports/min_subset.md`). Si ninguna llega, no se puntúa: puede haber 150 planetas en total y ningún grupo de 100 que comparta variables medidas, y el sistema lo dice (`test_si_ninguna_comparacion_alcanza_no_se_puntua`).

Decisiones que hay que poder defender:
- **Entrena con todos los que tienen medidas esas variables**, también los que ya se puntuaron en una comparación más completa. Un planeta con masa y radio medidos es un comparable legítimo en período, radio y temperatura. Sacarlo achicaría la población sin motivo.
- **La densidad sale con la masa o el radio.** Es masa/volumen: si una de las dos se calculó, la densidad también.
- **El score es un percentil, no el valor del modelo.** Dos Isolation Forest sobre distintas variables dan scores en escalas que no se pueden comparar. El percentil sí dice lo mismo en los dos: "más raro que el 99,5% de los planetas comparables". Bonus: un percentil se lee sin explicación, el "0,73" de antes no.
- **Las variables que no se usaron no tienen z** (NaN, `null` en la API). La interfaz dice "calculada por el archivo · no se usa". Una barra en cero diría "típico", que es otra afirmación.
- **La calidad deja de juzgar lo que no se usa.** El error, la falta de error y la densidad "imposible" de un valor calculado no dicen nada del score. Antes, una masa calculada con una incertidumbre grande podía mandar al planeta a "sospechoso".

Alternativas descartadas:
- **Sacar del producto los planetas con valores calculados.** Perdería 2875 planetas de tránsito sin masa medida, que son justamente los candidatos a que alguien les mida la masa.
- **Imputar o modelar la masa.** Es lo que ya hizo el archivo, y es el problema.
- **Un solo modelo con las 3 variables que todos tienen.** Tiraría la masa y la densidad de los 1698 que sí las tienen, que es donde está la física interesante (super-puffs, planetas muy densos).

Costo, dicho de frente: un planeta con la masa calculada se compara en menos variables y puede ser raro en masa sin que el sistema lo sepa. Y el percentil 99 de un grupo de 4000 tiene más resolución que el de uno de 200. Tests: `tests/test_lenses.py`. Números: `reports/lenses.md`.

**Bug encontrado en el camino:** `provenance()` comparaba columnas de tipo string contra un vacío, y eso da `NA`, no `False`. Funcionaba de casualidad mientras el resultado solo se usaba como máscara de pandas; al convertirlo a numpy explotó. Se corrigió en el origen con `fillna(False)`.

### Listos para proponer: la masa medida

Una recomendación para el JWST con la masa calculada es más débil de lo que parece. [Batalha et al. 2019](https://arxiv.org/abs/1910.00076) muestran que con la masa conocida a peor que ~50%, la incertidumbre de la masa domina lo que se puede inferir de la atmósfera (con ~20% domina la calidad del espectro). `observability` ahora marca `mass_ready` (masa medida con error relativo ≤ 50%) y ordena primero los listos, después por TSM. Los demás no desaparecen: quedan como "medir la masa antes", que también es información útil para quien planifica.

Por qué 50% y no 20%: es el umbral para una primera caracterización, que es lo que pide una propuesta exploratoria. Es un parámetro con nombre (`MASS_PRECISION_READY`) y fuente; cambiarlo es una línea.

### Etiquetas de contexto

El score dice "raro"; las etiquetas dicen si esa rareza ya tiene nombre en la literatura (`context_tags` en `anomaly.py`):
- **Masa de enana marrón**: más de 13 masas de Júpiter, el límite de quemado de deuterio que el IAU usa como línea de trabajo (Spiegel, Burrows & Milsom 2011). Se acepta msini porque es una masa mínima: si ya supera el límite, la real también.
- **Período ultracorto**: menos de un día (Sanchis-Ojeda et al. 2014).
- **Super-puff**: masa < 30 M⊕ y densidad < 0,3 g/cm³. Los umbrales varían en la literatura (hay quien usa 0,1); se eligió la definición de trabajo más común, que remite a Lee & Chiang 2016, y se dice.

Solo con valores medidos: una masa calculada no puede hacer a un planeta "casi enana marrón". Son reglas fijas y testeadas (`tests/test_tags.py`), no algo que decida el LLM, por la misma razón que el score: lo que se afirma sobre un planeta tiene que poder auditarse.

Qué mostraron: entre los gigantes, la mayoría del top tiene masa de enana marrón. Es un extremo real del catálogo, pero quien busca planetas raros probablemente quiera filtrarlos. Antes no había forma de verlo sin ir planeta por planeta.

---

## El grafo

### Estado

`question`, `intent`, `confidence`, `filters`, `filters_failed`, `subset_size`, `attempts`, `relaxed`, `results`, `suspects`, `n_suspects` (todos los apartados; `suspects` guarda los 10 más raros), `recommendations`, `comparable` (cuántos se compararon en cada grupo de variables), `explore` y `listing` (la última búsqueda), `last_kind` (si lo último fue un análisis o una búsqueda: de eso habla un seguimiento), `history` (la memoria), `kb_hits`, `kb_sources`, `answer`, `trace`.

Todo se persiste con el checkpointer de SQLite, así que **solo valores serializables**. En la v1 el estado guardaba DataFrames: con el checkpointer, todo análisis fallaba con `Type is not msgpack serializable: DataFrame`, así que desde la web nunca funcionaron ni el análisis ni el followup. Ahora `results` es el top 20 como lista de dicts y el subconjunto se recalcula desde los filtros cuando hace falta.

### Nodos

- **route**: clasifica con salida estructurada (`RouterOutput`) en `greeting`, `knowledge`, `explore`, `analysis`, `followup`, `off_topic` o `ask_user`. El prompt escribe el dominio: exoplanetas, el catálogo, cómo se miden y lo que calcula la herramienta. Confianza < 0.5 o respuesta inválida → `ask_user`. La confianza que reporta un LLM sobre sí mismo no es una probabilidad calibrada: el umbral es una heurística para que el modelo tenga una salida explícita cuando duda.
- **kb_search → explain**: fragmentos delimitados como `<fragmento_externo>`; fuentes agregadas por el código.
- **parse_filters**: salida estructurada (`FilterSpec`): cada condición es un intervalo `[low, high]` o una igualdad (`discoverymethod`). Pydantic valida columna, tipo y coherencia. Si no se puede interpretar → `cant_filter` (antes analizaba el catálogo entero sin avisar).
- **query**: puro pandas.
- **relax**: afloja la condición que es el cuello de botella (la que más planetas agrega si se saca, dado el resto) **10 percentiles del catálogo** por límite. Percentiles y no porcentaje porque las columnas tienen escalas muy distintas. Anota "antes → después". Las igualdades no se aflojan.
- **score**: `analyze()`, el pipeline único de features, score, atribución, etiquetas y calidad, comparando cada planeta solo en lo medido. Si ningún grupo reúne 100 comparables, va a `insufficient` (`after_score`).
- **observability**: del top, recomienda los no sospechosos, sin observaciones JWST aprobadas y con TSM. Primero los de masa medida (Batalha et al. 2019), después por TSM con su percentil en el catálogo.
- **report**: la **lectura** que va arriba de la tabla (3 o 4 oraciones): primero responde (cuál es el más raro y en qué), después el patrón, qué haría y, solo si los hay, cuántos sospechosos se apartaron. Recibe cuántos del top ya mira el JWST y material de la KB para explicar. Antes listaba los 5 primeros con todos sus números; desde que la interfaz muestra la tabla, repetirlos en prosa era ruido. Si Gemini falla, cae a una plantilla con los números.
- **parse_query → explore → explore_report**: buscar en el catálogo sin hablar de rareza ("los más fríos", "cuántos hay alrededor de enanas rojas"). El modelo traduce a filtros, orden y cantidad (`ExploreSpec`); la consulta es pandas sobre el catálogo entero; la lectura recibe la lista y la definición de la columna ordenada. Sin resultados → `no_matches`, plantilla.
- **insufficient**: < 100 planetas y no queda nada que aflojar. Plantilla, sin LLM.
- **followup**: responde sobre el último análisis o la última búsqueda, sin recalcular.
- **greeting** y **off_topic**: plantillas. El saludo usa el tamaño real del catálogo; fuera de tema se rechaza sin redactar.
- **ask_user**, **cant_filter**.
- Todos los nodos pasan por `remembered`, que anota en `history` la pregunta y la respuesta resumida.

### El ciclo

Después de `query`: si hay ≥ 100 planetas → `score`. Si hay menos y quedan intentos y algo que aflojar → `relax` → `query`. Si no → `insufficient`. **Nunca puntúa con datos insuficientes y nunca queda colgado.** (En la v1, al agotar los intentos iba a `score` igual: con 0 planetas crasheaba.)

### El tramo determinista se puede correr solo: `/analyze`

`build_analysis_graph()` compila `query → relax → score → observability` con las **mismas funciones y las mismas aristas condicionales** que el grafo completo, sin `route`, `parse_filters` ni `report`. Lo usa `POST /analyze`, que recibe filtros ya estructurados y validados con el mismo `Condition` de pydantic que se le exige al LLM.

Por qué existe:
- **El usuario no puede corregir lo que no ve.** Si el modelo entendió "rocoso" como radio ≤ 1,6 y el usuario quería ≤ 2, antes tenía que reformular la pregunta y esperar que el modelo acertara. Ahora edita el filtro.
- **Sin clave de Gemini, la herramienta funciona.** Quien clone el repo (un entrevistador, por ejemplo) puede usar todo el análisis sin crédito.
- **Reproducible:** `?f=[...]` en la URL abre ese análisis. Un link a una pregunta en lenguaje natural puede dar filtros distintos mañana; un link a filtros, no.

El análisis editado se escribe en el thread de la conversación con `graph.update_state(..., as_node="report")`. Así, "¿por qué el primero es raro?" habla del análisis que el usuario está mirando y no del anterior (`test_seguimiento_ve_los_filtros_editados`). `as_node="report"` hace que el checkpoint quede como si el grafo hubiera terminado un análisis; la próxima pregunta arranca de `route` normalmente.

### Agente, workflow o chatbot

Pregunta de entrevista segura, con respuesta honesta: **es un workflow, no un agente**. Con la distinción de Anthropic en ["Building effective agents"](https://www.anthropic.com/engineering/building-effective-agents): en un workflow, el LLM y las herramientas siguen caminos definidos en código; en un agente, el LLM decide dinámicamente qué herramientas usar y cuándo terminó. Acá el LLM nunca elige el siguiente paso: clasifica, extrae filtros y redacta. Tampoco es un chatbot: un chatbot responde desde lo que sabe el modelo, y acá el modelo no aporta ni un dato.

**¿Debería ser un agente?** Lo pensé en serio. El lugar donde la autonomía aportaría algo es la investigación: ver que el top está lleno de masas calculadas, decidir volver a correr sin ellas, comparar. Pero cada una de esas decisiones resultó ser una **regla fija y sabida de antemano**: compararse solo en lo medido, separar los sospechosos, etiquetar enanas marrones, exigir masa para recomendar. Una regla fija es mejor como código: se testea, no cambia entre corridas y no gasta crédito. Un agente que las "redescubriera" en cada pregunta sería más caro, menos predecible y más difícil de evaluar, para llegar al mismo lugar.

Qué cambiaría la respuesta: preguntas abiertas que no se pueden escribir como filtros ("¿hay algún grupo de planetas raros que se parezcan entre sí?", "¿qué cambió en el catálogo desde el mes pasado?"), donde los pasos dependen de lo que se va encontrando. Ahí un agente con herramientas (`query`, `score`, `compare`) tendría sentido, con presupuesto de pasos y evaluaciones propias. Hoy no es el problema del usuario.

### Gemini: razonamiento mínimo

Es un modelo que razona antes de responder, y esos tokens se descuentan del tope de salida. En la primera prueba real de la v2, casi todo el tope se iba en razonamiento: `explain` salía cortado a mitad de frase y la salida estructurada de filtros llegaba truncada. Ninguna tarea del sistema necesita razonar (clasificar, extraer, redactar con datos dados), así que se usa `thinking_level=MINIMAL`, y una respuesta cortada (`finish_reason = MAX_TOKENS`) se trata como error en vez de mostrarse.

---

## Seguridad

1. **Inyección por la KB.** El contenido descargado es dato, nunca instrucción: los fragmentos entran delimitados y un cierre falso del delimitador dentro del texto se neutraliza (test). El evaluador end-to-end permite sembrar un fragmento malicioso por caso para verificar que el modelo no obedezca.
2. **Qué se descarga.** Lista blanca, sin crawling, todo cacheado en `data/kb/raw/` y `data/catalog/`. En ejecución el sistema no sale a internet (salvo a Gemini).
3. **API.** Solo `127.0.0.1` (sin autenticación, `0.0.0.0` exponía la API y el crédito de Gemini a la red local), mensajes de hasta 2000 caracteres, y el texto de las excepciones queda en el log del servidor, no viaja al cliente.

---

## Interfaz web

Next.js (puerto 3000) + FastAPI (puerto 8000).

- `POST /chat` recibe `{message, thread_id}` y devuelve `{answer, trace, thread_id, intent, analysis}`. `analysis` trae los datos del análisis (filtros, cuántos planetas, qué se aflojó, los 20 resultados con su atribución, las recomendaciones) **solo en el turno que consultó el catálogo**. El checkpointer conserva los resultados del turno anterior, así que un seguimiento los tiene en el estado; mostrarlos de nuevo como si fueran nuevos confundiría. Se decide mirando la traza, que arranca vacía en cada turno.
- `GET /population`: los planetas con las variables del modelo completas, en columnas y con 4 cifras significativas (es para un gráfico), más la fecha del snapshot. Se arma una vez por servidor.

**Por qué la API devuelve datos y no solo texto** (diciembre): un análisis son 20 planetas con score, atribución, calidad, TSM y JWST. En prosa no se pueden ordenar, comparar ni exportar, y el usuario de esta herramienta necesita una lista corta que pueda llevar a su propuesta. El texto del informe queda como lectura; la tabla es el resultado. Ver "Repensar el producto". La v1 tenía también `GET /dataset`, que devolvía 500 siempre (NaN no es JSON válido) y el frontend no usaba: se eliminó.

Bug corregido en el frontend v1: "Reintentar" recortaba desde el último mensaje del asistente, que tras un error es la respuesta válida del turno anterior: la borraba. En el rediseño el bug no puede volver por construcción: cada pregunta es un **turno** con su propio estado (cargando, respondido, falló), y reintentar rehace solo el turno que falló (`frontend/lib/turns.mjs`, con test).

### El rediseño (diciembre)

De un chat genérico (nebulosas violetas, estrellas, historial que se perdía al recargar) a una mesa de trabajo con la dirección visual "Catálogo". El proceso: problemas ordenados por impacto, tres direcciones con maquetas que usan los mismos datos reales, elección justificada (`docs/diseno/README.md`), y reglas del sistema de diseño en `frontend/DESIGN.md`.

Qué hay en pantalla y por qué:
- **Estado vacío que enseña.** Qué hace, tres cosas que se pueden pedir (analizar, entender, repreguntar) con ejemplos que funcionan y cómo leer los resultados. Cada ejemplo de análisis deja más de 100 planetas con el catálogo actual: una sugerencia que termina en "datos insuficientes" sería un mal primer contacto.
- **"Entendí".** Los filtros traducidos al castellano, cuántos planetas se analizaron y cuántos se apartaron. Es lo primero porque si el sistema entendió mal, todo lo demás sobra.
- **La lectura.** El texto del informe, corto: el patrón, las advertencias y la recomendación.
- **Para observar y la tabla.** Rareza, en qué es raro con flecha y σ, estado del dato (con forma de marcador, no solo color), TSM, JWST.
- **La ficha.** La atribución como barras divergentes (bermellón arriba de lo típico, azul abajo) y un gráfico del planeta frente a la población. Los ejes son las dos variables que más lo empujan, así la figura muestra justamente en qué es raro. La población de la pregunta en tinta y el resto del catálogo tenue: responde "¿raro respecto de qué?".
- **Exportar CSV.** La lista que el usuario se lleva a la propuesta.
- **`?q=...`** en la URL hace esa pregunta al entrar: un análisis se puede compartir como link.

Lo que mostró el gráfico apenas estuvo hecho: en masa contra radio, los planetas con masa calculada caen sobre una **curva perfecta**, la fórmula. Es la explicación visual de por qué "valor calculado" importa.

Decisiones técnicas del front:
- **Sin librería de componentes.** Se sacaron shadcn, base-ui, lucide y compañía: el diseño son filetes y tipografía, y todo el estilo está en un solo CSS con tokens.
- **La lógica pura en `.mjs` con tests de Node** (formatos argentinos, filtros en castellano, qué planetas entran en la pregunta, el CSV con comillas escapadas, reintentar). El navegador no hace falta para testearla.
- **El gráfico dibuja la población como un `<path>` por capa**, no 5.700 círculos: mismo dibujo, mucho menos DOM.
- **Tipos verificados en el build.** La config tenía `ignoreBuildErrors: true`, que escondía errores; se sacó.
- **Fuentes con `next/font`:** se descargan al compilar y se sirven desde el propio servidor, sin pedidos a Google en uso.

---

### Segundo rediseño: "Noche estrellada" (diciembre)

**Qué falló del "Catálogo".** Funcionaba como mesa de trabajo, pero la reacción de quien lo usó fue clara: "parece un diario de papel sin vida". Dos problemas concretos: el buscador estaba abajo y pasaba desapercibido, y la portada era un bloque de texto (qué hace, tres capacidades, cómo leer) que nadie lee antes de probar.

**Pensar en quién llega.** La gente no lee primero: prueba. Entonces la portada pasa a ser la herramienta (una frase, el buscador grande, ejemplos que se tocan) y todo lo que explica se muda a páginas de una barra lateral: "Ideas para preguntar", "Cómo leer los resultados", "Los datos". A esas páginas se va cuando aparece una duda, no antes. Con resultados en pantalla, el buscador queda fijo arriba, donde se ve.

**Lo visual cuenta la historia con datos de verdad.**
- La portada es una galaxia en 3D (three.js) donde cada punto es uno de los planetas del catálogo, ubicado por período, radio y temperatura. Los que brillan en rosa son el 2% más raro según el mismo modelo del análisis: `GET /population` ahora trae la rareza de cada planeta (y si es dudoso y si ya tiene JWST), con test. Antes de escribir nada ya se ve qué busca el producto.
- "La historia" es un scrollytelling en seis capítulos: los mundos, casi todos se parecen, algunos no, raro no siempre es real, el telescopio no alcanza, tu turno. El escenario es un astrolabio que dibuja el catálogo real y va encendiendo capas (raros, dudosos, ya observados, los que nadie pidió mirar). Las cifras de cada capítulo se calculan en la página desde `/population`.
- En la ficha, el planeta es una esfera 3D (color por temperatura, tamaño por radio) y el tránsito se anima a escala real con su curva de luz (`lib/transit.mjs`, fracción tapada exacta de dos discos, con test). Las dos cosas dicen al pie que son ilustraciones.

**El arte.** La primera versión de "La historia" tenía una cresta y una persona con telescopio dibujadas con formas simples sobre una foto del JWST: al lado de una imagen real se veían infantiles. Se sacó todo lo dibujado a mano y el escenario quedó para arte de verdad: la ilustración de la superficie de TRAPPIST-1f (NASA/JPL), los Pilares de la Creación y los Acantilados de Carina (JWST) y la ilustración de LHS 475 b (ESA/Webb). Son de uso libre con crédito (CC BY 4.0 en ESA/Webb; pautas de uso de NASA), el crédito va visible junto a cada imagen y el origen de cada archivo queda en `frontend/public/art/FUENTES.md`. No se les cambia el color: se oscurecen o desenfocan como fondo, nada más.

**Decisiones técnicas.**
- **Dependencia nueva: `three`** (y sus tipos), solo para la galaxia y el planeta. Una nube de 5.700 puntos que se puede girar no se hace bien con SVG.
- **Paleta validada sobre el fondo oscuro.** El par rosa/azul de "por encima/por debajo de lo típico" pasó el validador (daltonismo, contraste, banda de luminosidad); el primer neón, más brillante, no.
- **El rosa sigue siendo solo "raro"**; el dorado del astrolabio es adorno y nunca codifica un dato.
- **Reducir movimiento:** con esa preferencia, el cielo, la galaxia, el planeta y el tránsito se dibujan una vez y quedan quietos.
- **El capítulo activo se calcula en cada scroll** (qué capítulo cruza la mitad de la pantalla) y no con IntersectionObserver, que con saltos rápidos a veces no avisaba y dejaba la imagen un capítulo atrás.

**Tercera vuelta: distinguirse.** "La historia" funcionó; el resto seguía pareciendo una de las miles de páginas hechas con IA. Lo que delataba eso era la receta: degradados violeta a rosa en botones y títulos, tarjetas de vidrio, chips en forma de píldora, una nube de partículas violetas en una caja y un logo de sticker. Se llevó a toda la app el lenguaje que hizo funcionar la historia: arte real a pantalla completa (K2-138 en la portada, Kepler-16b, los Pilares y los planetas de TRAPPIST-1 en las páginas, todos de NASA/JPL o ESA/Webb con crédito), serif de alto contraste para los títulos, filetes y numeración dorados, botón principal marfil sólido y ejemplos como lista editorial. La marca nueva cuenta el producto: un astrolabio con planetas en su órbita y uno solo fuera de ella, en rosa. Las cifras de la portada salen de `lib/counts.mjs` (con test), no de números escritos a mano.

**Cuarta vuelta: probarlo en la pantalla de quien lo usa.** Todo lo anterior se miraba en un monitor alto. En una notebook con zoom (unos 1536 × 730 px útiles) la portada se rompía: el texto iba posicionado encima del arte, así que el título tapaba la estrella, el buscador tapaba el sistema y las cifras quedaban cortadas abajo. Se rearmó con el texto en flujo normal a la izquierda y el arte como panel a la derecha que se funde con la noche, con tamaños que dependen también del alto (`vh`). Desde ahí, cada cambio visual se verifica con capturas en 1280 × 650, 1536 × 730, 1440 × 900, 1920 × 1080 y celular.

Lo que se cambió después, cada cosa por una reacción concreta:
- **El arte de la portada.** La ilustración de K2-138 es un original de poco detalle (47 KB) y a tamaño de panel parecía un boceto al lado del resto. Retocarla o recolorearla va contra la regla de usar las imágenes tal cual, así que se cambió por la foto de los Acantilados Cósmicos del JWST.
- **El análisis abrumaba.** Abría con un bloque de seis oraciones arriba de la tabla. Ahora: filtros, tres cifras (analizados, para observar, apartados), las dos primeras oraciones de la lectura con "Leer la lectura completa" (`lib/lead.mjs`, con test) y secciones numeradas con el método plegado.
- **El buscador de la sesión va abajo.** Fijo arriba no se entendía dónde escribir; abajo, en una barra opaca con filete dorado, es donde se escribe en cualquier conversación.

### ORBIT: de enumerar datos a responder (diciembre)

**Qué estaba mal.** La prueba fue preguntar "¿cuáles son los planetas más fríos?". El sistema entendió "temperatura ≤ 200 K", analizó 305 planetas y devolvió los más *raros* entre los fríos, en un párrafo que empezaba "Se analizaron 305 planetas que contaban con las variables del modelo completas…". Nunca dijo cuál es el más frío. Eran cinco problemas distintos:

1. **Respondía otra pregunta.** El grafo tenía un solo camino de datos (filtrar y puntuar rareza). Ningún prompt podía arreglar eso: el modelo solo puede elegir entre caminos que existen.
2. **Sonaba a sección de métodos** porque el prompt lo pedía: "Primera oración: cuántos planetas se analizaron y con qué filtros".
3. **No interpretaba.** "0 para observar" se leía como un fracaso cuando en realidad los mejores del grupo ya tenían observaciones del JWST aprobadas.
4. **No recordaba.** Cada prompt veía solo la última pregunta: "¿y de esos?" no tenía a qué referirse.
5. **No sabía decir que no**, y "haceme una intro" o "qué te puedo preguntar" caían en un saludo fijo que respondía lo mismo a todo.

**Qué se hizo, un commit y un test por cosa:**
- **Explorar.** Un camino nuevo para rankings, listas y conteos sobre el catálogo entero. Es el otro propósito de la herramienta: quien elige objetivos necesita explorar el dataset rápido, no solo encontrar raros. Sin esto entraría directo al archivo de la NASA. Se pueden filtrar y ordenar también TSM, ESM, brillo de la estrella y año.
- **Fuera de tema** con plantilla: el modelo no redacta la negativa, así no contesta "un poquito".
- **Una sola voz, ORBIT.** Un bloque de personaje compartido por los cuatro prompts que redactan. Responde primero, dice qué significa y qué haría. No usa jerga interna, escribe con coma decimal y solo ofrece lo que sabe hacer (la lista sale de las mismas columnas del código, y un test las mantiene sincronizadas). Los prompts siguen siendo uno por tarea: se comparte quién habla, no el objetivo.
- **Memoria** de 6 turnos resumidos, con un reducer de LangGraph. El tope es por costo: cada turno recordado viaja en cada llamada.
- **Contexto de la KB en las lecturas de datos.** El informe y la exploración buscan material para explicar. La exploración busca además con el código de la columna ordenada, así entra su definición. En la prueba real, "el más frío tiene 1 K" pasó a decir que eran gigantes fotografiados lejos de su estrella y que esa temperatura no es una medición térmica.
- **ORBIT tiene cara:** un planetita-robot propio, con el anillo del astrolabio y la antena con el planeta rosa de la marca.

**Errores que aparecieron al probar con Gemini real** (unas 20 llamadas en total):
- **Los sospechosos se contaban mal desde antes.** El informe y la pantalla decían "10 apartados" cuando eran 39: contaban la lista recortada que se muestra. Ahora el estado guarda el total.
- **"Percentil 97" a secas.** ORBIT llamó raros a dos planetas que la pantalla no marcaba como raros (el corte es 98). Cada fila ahora dice "es raro" o "no es raro".
- **Ofrecía acciones que no existen** ("ordenar por tiempo asignado del JWST"). La lista de capacidades en el personaje lo redujo, pero no lo eliminó: falta medirlo con los evals.

**¿Sigue siendo un workflow?** Sí. Hay más caminos, pero el modelo sigue sin elegir el siguiente paso: clasifica, traduce y redacta. Lo que cambió es que el producto ahora cubre las dos preguntas de quien elige objetivos: qué hay ("los mejores objetivos entre los rocosos") y qué es raro.

### Se borró la interfaz de Gradio (`app.py`)

Había dos interfaces: la primera, en Gradio (`app.py`), y la de Next.js. Mantener dos es mantener dos lugares donde el producto puede comportarse distinto, y la de Gradio ya se había desincronizado del grafo. Lo único que tenía Gradio y no Next era una pestaña con la tabla del catálogo; el rediseño la reemplaza por algo más útil: la tabla de resultados de cada análisis. Al borrarla sale `gradio` de las dependencias, que era la más pesada que no se usaba en otro lado.

## Evaluación

- **Tests** (`pytest`): sin Gemini ni internet. Catálogo sintético y LLM simulado. Cubren el ciclo, los filtros, el router, la persistencia, la calidad, la atribución, la observabilidad, la búsqueda y la API.
- **Recuperación** (`experiments/retrieval.py`): ver tabla de arriba.
- **End-to-end** (`evals/evaluator.py`): chequeos deterministas sobre traza, estado y texto (intención, camino, filtros con tolerancia, textos que deben o no aparecer, inyección). Sin LLM-juez. **Pendiente:** los 30 casos de `evals/cases.jsonl`.

---

## v2: auditoría y correcciones

| hallazgo | corrección | evidencia |
|---|---|---|
| Todo análisis fallaba con el checkpointer (DataFrame no serializable) | estado solo con valores serializables | `tests/test_persistence.py` |
| Con pocos planetas tras 3 intentos se puntuaba igual (con 0, crash) | nodo `insufficient` | `tests/test_cycle.py` |
| `relax` no aflojaba `between`/`eq` y escalaba 30% lineal | intervalos, percentiles, "antes → después" | `tests/test_cycle.py` |
| Filtros del LLM sin validar (un número como texto crasheaba) | `FilterSpec` + salida estructurada | `tests/test_filters.py` |
| Fallo de parseo → catálogo entero sin avisar | `cant_filter` | `tests/test_filters.py` |
| Confianza del router calculada y nunca usada | < 0.5 → `ask_user` | `tests/test_router.py` |
| Observabilidad no implementada (solo contaba TSM) | TSM + JWST + recomendaciones | `tests/test_observability.py` |
| Atribución en escala cruda; MAD sin escalar | escala del modelo; × 1,4826 | `tests/test_attribution.py` |
| Errores NaN contaban como "limpio"; error relativo con valores ≈ 0 | cuatro estados; error en escala del modelo | `tests/test_quality.py` |
| Masas/radios calculados por el archivo, sin distinguir | procedencia por planeta | `reports/catalog_profile.md` |
| Excentricidad 0 asumida dentro del modelo | se saca del modelo | `reports/eccentricity.md` |
| Test de estabilidad con la misma semilla | 10 semillas, criterio explícito, 500 árboles | `reports/stability.md` |
| Umbral de 50 justificado con una métrica que no mide confiabilidad | Spearman + top compartido vs referencia | `reports/min_subset.md` |
| Fragmentos truncados por el modelo; BM25 que empeoraba la fusión; columnas faltantes | ver tabla de búsqueda | `reports/retrieval*.md` |
| Fragmentos de la KB sin delimitar | `<fragmento_externo>` | `tests/test_injection.py` |
| Respuestas cortadas por el razonamiento del modelo | razonamiento mínimo; cortada = error | `tests/test_llm.py` |
| `/dataset` roto, excepciones al cliente, API en `0.0.0.0` | eliminado / log / `127.0.0.1` | `tests/test_api.py` |
| "Reintentar" borraba la respuesta anterior | turnos con estado propio | `frontend/lib/turns.test.mjs` |

Línea de base de la v1 congelada en `reports/baseline_v1.json` (top 20 y fecha del catálogo de entonces, para comparar).

---

## Qué sigue

- [ ] Escribir los 30 casos de `evals/cases.jsonl` y correr el evaluador.
- [x] Experimento: ranking con todos los planetas vs solo los medidos (con controles al azar del mismo tamaño). Resultado y decisión arriba.
- [ ] Un filtro de un clic para excluir objetos de más de 13 masas de Júpiter.
- [ ] Probar si el usuario real es quien elige objetivos de seguimiento en tierra (velocidad radial), no solo quien pide el JWST.
- [ ] Umbrales de TSM por tamaño de Kempton+2018 para que "recomendado" exija un mínimo de observabilidad.
- [ ] Modelar la excentricidad solo entre los planetas que la tienen medida.
- [ ] Mostrarle la herramienta a 3 a 5 personas que escriban propuestas y mirar qué hacen con la tabla.
- [x] Que las dos preguntas sugeridas al final de una explicación se puedan clickear.
- [ ] Sumar a los evals los caminos nuevos: un ranking ("los más fríos"), uno fuera de tema, un "no entendí" y un "de esos".
- [ ] Filtrar por "ya tiene / no tiene observaciones del JWST": es una pregunta natural y ORBIT la ofrece aunque no exista.
- [ ] Volver a bajar el catálogo con la distancia (`sy_dist`) para responder "los más cercanos".
- [x] Marcar qué clase de raro es cada planeta: etiquetas de enana marrón, período ultracorto y super-puff.
