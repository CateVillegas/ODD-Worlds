# Odd Worlds — exoplanetas raros que todavía nadie pidió mirar

Una herramienta que responde **en español y en lenguaje natural** cuáles de los exoplanetas confirmados son **estadísticamente anómalos**, **en qué** son anómalos y **cuáles de esos conviene observar**.

![Análisis de planetas rocosos: recomendados para observar, los 20 más raros con en qué es raro cada uno, y la ficha con el planeta ilustrado y en qué variables se aleja de lo típico](docs/img/analisis.png)

*Planetas gigantes (radio ≥ 6), con los filtros armados a mano: los recomendados para observar (primero los que tienen la masa medida), los 20 más raros con en qué lo son, qué valor calculó el archivo y qué clase de raro es (enana marrón, super-puff), y la ficha del elegido frente a la población. Captura de la app con datos reales, sin modelo de lenguaje.*

**Para quién:** quien arma una propuesta de observación de atmósferas de exoplanetas. El tiempo de telescopio es el recurso escaso: en el ciclo 5 del JWST se aprobaron 254 de 2855 propuestas ([STScI](https://www.stsci.edu/contents/newsletters/2026-volume-43-issue-01/jwst-cycle-5-proposal-selection)). Hoy elegir objetivos raros se hace bajando un CSV y abriendo un notebook.

**Qué tiene de distinto:** las herramientas de priorización publicadas ordenan por TSM dentro de cada tipo de planeta: responden "¿cuál es el mejor objetivo de un tipo conocido?". Esta responde **"¿cuál es raro, y por lo tanto tiene una pregunta científica propia, y todavía nadie lo pidió?"**, y dice cuánto confiar en esa rareza.

**Lo que no es:** un chatbot de astronomía. **El modelo de lenguaje no aporta ni un dato.** Interpreta la pregunta y redacta; los números salen del catálogo de la NASA y de código determinista. La interfaz se usa primero y se lee después: se pide en lenguaje natural **o con filtros**, y el resultado es una tabla que se puede corregir, comparar y exportar. Sin clave de Gemini, todo el análisis funciona igual.

**Tampoco es un agente autónomo, y es a propósito.** Es un *workflow*: un grafo fijo donde el LLM está en los bordes (clasificar, extraer filtros, redactar) y cada decisión de flujo la toma código testeable. Un agente que eligiera sus propios pasos agregaría costo, resultados que cambian entre corridas y evaluaciones más difíciles, para hacer lo que acá son unas pocas reglas fijas. La parte que sí itera (aflojar filtros hasta tener datos suficientes) es un ciclo determinista. Por qué y qué cambiaría esa decisión: [bitácora](BITACORA.md#agente-workflow-o-chatbot).

---

## Cuatro reglas de producto

1. **"Raro" se calcula, no se opina, y solo con lo medido.** Isolation Forest sobre período, radio, masa, densidad y temperatura de equilibrio. A la mitad del catálogo el archivo le completó la masa o el radio con una fórmula: esos planetas se comparan con los demás solo en las variables medidas. La rareza es un percentil entre comparables.
2. **Se dice en qué es raro.** Atribución por variable (z-score robusto en la misma escala que ve el modelo).
3. **Raro no alcanza.** Se descartan los planetas con observaciones del JWST ya aprobadas y se ordena por TSM, la métrica de espectroscopía de [Kempton et al. 2018](https://arxiv.org/abs/1805.03671) que ya trae el catálogo. Primero van los **listos para proponer**: con la masa medida con error menor al 50%, sin la cual no se puede interpretar el espectro ([Batalha et al. 2019](https://arxiv.org/abs/1910.00076)). Los demás quedan como "medir la masa antes".
4. **Anomalía real ≠ mala medición.** Cada planeta lleva un estado de calidad: `sospechoso`, `valor calculado`, `sin error reportado` u `ok`. Los sospechosos van en una lista aparte, visible y con su motivo: no se descartan en silencio, pero tampoco ocupan el lugar de los planetas interesantes.

---

## Cómo funciona

Un grafo de LangGraph. **El LLM clasifica, extrae filtros y redacta; qué paso sigue lo decide siempre código Python testeable.** Quien responde es ORBIT, el asistente: una sola voz para todo lo que se redacta, que responde primero lo que se preguntó, recuerda los últimos turnos de la conversación y solo habla del dominio (exoplanetas, el catálogo y lo que calcula la herramienta).

```mermaid
flowchart TD
    Q([pregunta]) --> route
    route -->|conocimiento| kb_search --> explain --> E([respuesta])
    route -->|análisis| parse_filters
    route -->|explorar| parse_query --> explore
    explore -->|hay planetas| explore_report --> E
    explore -->|ninguno| no_matches --> E
    route -->|seguimiento| followup --> E
    route -->|saludo| greeting --> E
    route -->|fuera de tema| off_topic --> E
    route -->|confianza baja| ask_user --> E
    parse_filters -->|no se pudo interpretar| cant_filter --> E
    parse_filters --> query
    query -->|≥ 100 planetas| score --> observability --> report --> E
    query -->|< 100 y quedan intentos| relax --> query
    query -->|< 100 y nada que aflojar| insufficient --> E
    score -->|ningún grupo de 100 comparables| insufficient
    F([filtros editados]) -.->|POST /analyze, sin LLM| query
```

- **Dos maneras de usar el catálogo.** *Analizar* busca los raros de un grupo con Isolation Forest. *Explorar* responde lo demás: los más o los menos de algo, listar y contar ("¿cuáles son los planetas más fríos?", "los mejores objetivos para el JWST entre los rocosos"). Explorar es pandas sobre el catálogo entero y cada fila trae su rareza frente al catálogo, si es dato dudoso y si ya la mira el JWST.
- **Solo el dominio.** Lo que queda afuera (aunque sea astronomía) se rechaza con una plantilla: no gasta crédito y el modelo no tiene la chance de contestar "solo un poco".
- **Memoria:** los últimos 6 turnos (pregunta y respuesta resumida) entran al router, a los traductores y a la redacción, con un reducer de LangGraph. Así funcionan "y de esos, los rocosos" o "no entendí lo de σ".
- **El ciclo:** si los filtros dejan menos de 100 planetas, `relax` afloja la condición que más limita (10 percentiles del catálogo por vez, hasta 3 veces) y lo anota. Si no alcanza, responde que no hay datos suficientes. **Nunca puntúa con datos insuficientes y nunca queda colgado.**
- **Salida estructurada validada:** la intención y los filtros vuelven del LLM como JSON validado con pydantic (columnas permitidas, tipos, intervalos coherentes). Si no valida, el sistema lo dice en vez de adivinar.
- **Base de conocimiento:** para quien no sabe qué preguntar. Búsqueda híbrida (BM25 + embeddings multilingües locales, fusionados con Reciprocal Rank Fusion) sobre páginas de la NASA, la documentación de columnas del archivo y [`rareza.md`](data/kb/raw/rareza.md), un documento propio con fuentes. Las respuestas terminan con dos preguntas que el sistema sí puede analizar.
- **Conversaciones persistidas** en SQLite con el checkpointer de LangGraph: se puede preguntar por los resultados del análisis anterior.
- **El lenguaje natural es un atajo, no una dependencia.** Lo que el modelo entendió aparece como filtros editables. Corregirlos corre el mismo tramo del grafo (`query` → `relax` → `score` → `observability`) por `POST /analyze`, sin LLM, y el análisis editado pasa a ser el contexto de las preguntas de seguimiento. `?f=[...]` en la URL abre un análisis por filtros: un link que da siempre lo mismo.
- **Etiquetas con criterio publicado:** si la rareza ya tiene nombre (masa de enana marrón, más de 13 Júpiter; período ultracorto, menos de un día; super-puff), se dice. Son reglas fijas con fuente, no opinión del modelo.
- **Si Gemini falla**, el análisis igual muestra los números con una plantilla.
- **La API devuelve datos, no solo texto:** el turno que analiza trae los 20 resultados con su atribución, los sospechosos y las recomendaciones. La interfaz los muestra como tabla y el texto del modelo queda como lectura de esa tabla.

### La interfaz

Dirección visual "Noche estrellada": la mística del cielo nocturno con un toque de fantasía, pero con los datos de verdad. La portada es la herramienta (el buscador junto a los Acantilados Cósmicos fotografiados por el JWST y, más abajo, una galaxia 3D donde cada punto es un planeta del catálogo y los más raros brillan en rosa); la marca es un astrolabio con un solo planeta fuera de su órbita; las explicaciones viven en una barra lateral. Cada respuesta la firma ORBIT, el asistente, con su avatar; la conversación es una bitácora con el buscador fijo abajo. "La historia" cuenta el producto en seis capítulos con scroll, sobre arte de NASA/JPL y fotos del JWST con su crédito. Reglas en [`frontend/DESIGN.md`](frontend/DESIGN.md).

![Portada: los Acantilados Cósmicos del JWST, el buscador, ejemplos y cifras reales del catálogo](docs/img/inicio.png)

![ORBIT responde una búsqueda: los mejores objetivos para el JWST entre los rocosos, ordenados por TSM, con cuántos cumplen, cuáles ya mira el JWST y la ficha del primero](docs/img/explorar.png)

![Ideas para preguntar: explorar, analizar, entender y repreguntar, con preguntas que se tocan](docs/img/ideas.png)

![La historia: allá afuera hay miles de mundos, sobre la ilustración de TRAPPIST-1f](docs/img/historia.png)

![La historia: el astrolabio con el catálogo real, los raros que nadie pidió mirar en rosa y los que ya tienen JWST en cian](docs/img/historia-telescopio.png)

## Decisiones que vale la pena discutir

Detalle completo en la [bitácora](BITACORA.md). Cada número de esta sección sale de un script del repo y enlaza a su reporte.

**La excentricidad se sacó del modelo.** En el catálogo, la mayoría de las excentricidades son exactamente 0, casi todas sin error y en su mayoría de una tabla de Kepler que asume órbitas circulares: una convención, no una medición. Con esa variable adentro, era la que más empujaba a la mitad del top 20, porque los planetas con excentricidad medida parecían raros frente a una población de ceros asumidos. → [`reports/eccentricity.md`](reports/eccentricity.md)

**Cada planeta se compara solo en lo que se midió.** De los 5736 planetas con datos completos, a 2875 el archivo les calculó la masa con una relación masa-radio y a 1146 el radio; solo 1698 tienen las dos cosas medidas. ¿Esos valores calculados cambian qué planetas *medidos* parecen raros? Se midió con un control: entrenar con un subconjunto al azar del mismo tamaño comparte 17,4 del top 20 con el modelo original (el ruido de semilla es 17,9); entrenar solo con planetas medidos comparte 12,2. El efecto es de la fórmula, no del tamaño. La predicción se escribió antes de correrlo. Ahora hay tres comparaciones (todo medido, sin masa, sin radio), cada una entrenada solo con planetas que tienen esas variables medidas, y el score es el percentil entre comparables. → [`reports/measured_only.md`](reports/measured_only.md), [`reports/lenses.md`](reports/lenses.md)

**La calidad no depende de la pregunta; la rareza sí.** Si "error grande" se mide contra la dispersión de cada pregunta, entre los rocosos (donde el radio varía poco) casi cualquier error parece grande: 599 de 1125 quedaban sospechosos. Medido contra el catálogo completo, 73. Y aun así los datos rotos son lo más raro que hay: por eso van aparte. → [`reports/quality_by_query.md`](reports/quality_by_query.md)

**500 árboles, con un criterio fijado de antemano:** la menor cantidad cuyo peor caso entre 10 semillas comparte al menos 18 del top 20 con una referencia de 5000 árboles. → [`reports/stability.md`](reports/stability.md)

**¿Desde cuántos planetas se puede puntuar?** Con submuestras al azar, el orden general se conserva bien incluso con 20 planetas, pero el *tope* del ranking (lo que el usuario ve) cambia mucho: con 50 planetas, la mediana del top 10% compartido con la referencia es 0.6; con 100, 0.8. El piso empezó en 50 y se subió a 100 por esta medición. → [`reports/min_subset.md`](reports/min_subset.md)

**BM25 solo para identificadores.** El usuario pregunta en español y casi todo el corpus está en inglés: BM25 sobre palabras comunes empeoraba la búsqueda híbrida por debajo de la semántica sola. Se restringió a términos que no dependen del idioma (`pl_orbeccen`, `TRAPPIST-1`) y el resto lo decide el embedding. Cada cambio se midió contra 26 consultas etiquetadas. → [`reports/retrieval.md`](reports/retrieval.md)

**Sin vector store.** Con unos cientos de fragmentos, la búsqueda exhaustiva en numpy es exacta e instantánea.

**El contenido descargado es dato, nunca instrucción.** Una de las páginas fuente trae texto dirigido a sistemas de IA. Los fragmentos entran al prompt delimitados como contenido externo, y hay tests de inyección.

---

## De dónde salen los datos

| dato | fuente | dónde queda |
|---|---|---|
| Catálogo de exoplanetas | [NASA Exoplanet Archive](https://exoplanetarchive.ipac.caltech.edu/), tabla `pscomppars` vía TAP | [`data/catalog/pscomppars.csv`](data/catalog/) + `meta.json` con la fecha y la query exacta |
| Definición de columnas | [`API_PS_columns.html`](https://exoplanetarchive.ipac.caltech.edu/docs/API_PS_columns.html) | `data/kb/raw/columns.html` |
| Texto de divulgación | 7 páginas de [science.nasa.gov/exoplanets](https://science.nasa.gov/exoplanets/) (lista en `PROSE_SOURCES`, [`odd_worlds/kb/build.py`](odd_worlds/kb/build.py)) | `data/kb/raw/` |
| Contexto de dominio | [`rareza.md`](data/kb/raw/rareza.md), escrito para este proyecto, con fuentes citadas | `data/kb/raw/` |

- El catálogo cambia todas las semanas. **El snapshot está versionado en el repo** para que los resultados sean reproducibles; cada reporte dice con qué snapshot y qué commit se generó.
- Solo se descarga desde esa lista blanca, sin seguir links. En ejecución el sistema no sale a internet, salvo para llamar a Gemini.

---

## Correrlo en tu computadora

Requisitos: Python 3.12, Node 20+ con [pnpm](https://pnpm.io/) y, opcional, una API key de [Gemini](https://aistudio.google.com/apikey). Sin la clave funcionan el análisis por filtros ("Empezar sin escribir" en la pantalla de inicio), los tests y los experimentos; la clave hace falta para preguntar en lenguaje natural.

```bash
git clone <este repo> && cd odd-worlds

# 1. entorno de Python
python -m venv .venv
source .venv/Scripts/activate      # Windows (Git Bash); en Linux/macOS: source .venv/bin/activate
pip install -r requirements-dev.txt

# 2. clave de Gemini (el archivo .env está en .gitignore)
echo "GEMINI_API_KEY=tu_clave" > .env

# 3. base de conocimiento: descarga el modelo de embeddings una vez y calcula los vectores
python -m odd_worlds.kb.build

# 4. backend (http://127.0.0.1:8000) y frontend (http://localhost:3000), en dos terminales
python api.py
cd frontend && pnpm install && pnpm dev
```

El catálogo ya viene en el repo. Para bajar uno nuevo del archivo de la NASA:

```bash
python -m odd_worlds.catalog.fetch --force
```

### Verificar

```bash
pytest                         # sin Gemini ni internet: catálogo sintético y LLM simulado
cd frontend && pnpm test       # lógica del chat (runner nativo de Node)
```

### Regenerar los números

Cada experimento escribe `reports/<nombre>.md` y `.json`, con la fecha del catálogo y el commit:

```bash
python -m experiments.catalog_profile   # procedencia, calidad, TSM, JWST
python -m experiments.stability         # cantidad de árboles
python -m experiments.eccentricity      # con y sin excentricidad
python -m experiments.min_subset        # tamaño mínimo del subconjunto (tarda)
python -m experiments.retrieval         # calidad de la búsqueda
python -m experiments.quality_by_query  # sospechosos según la pregunta
python -m experiments.measured_only     # ¿los valores calculados cambian el ranking? (fase 3)
python -m experiments.lenses            # qué devuelve el grafo comparando solo lo medido
```

Evaluación de punta a punta (sí gasta crédito de Gemini, por eso pide `--yes`):

```bash
python -m evals.evaluator --check      # valida el archivo de casos, sin llamar a nada
python -m evals.evaluator --yes        # corre los casos y escribe reports/evals.md
```

---

## Limitaciones conocidas

- **Raro en el catálogo no es raro en el universo.** El catálogo está sesgado por los métodos de detección (planetas grandes y cercanos son más fáciles de ver).
- **Los scores dependen de la consulta.** Son percentiles dentro de cada pregunta: no se comparan entre preguntas.
- **Comparar con menos variables discrimina menos.** Un planeta con la masa calculada se compara en período, radio y temperatura: puede ser raro en masa y el sistema no lo puede saber. Es el precio de no inventar. Y el percentil 99 de un grupo de 4000 y el de uno de 200 no tienen la misma resolución.
- **Mucho del top de todo el catálogo son casi estrellas.** El archivo incluye objetos de hasta 30 masas de Júpiter, y los de más de 13 (régimen de enana marrón) dominan el top de "gigantes" y de "todo". Son extremos reales del catálogo y la etiqueta lo dice, pero para quien busca *planetas* raros conviene filtrar la masa.
- **"msini" se mezcla con masa real** en la comparación sin radio: es una masa mínima. Es una medición, no una fórmula, y alcanza para etiquetar enanas marrones (la real es mayor), pero no es la masa.
- **"Recomendado" todavía no exige un mínimo de TSM.** Hoy se ordena por TSM; el paso siguiente son los umbrales por tamaño de planeta de Kempton+2018.
- **Las órbitas excéntricas genuinas quedan fuera del score.** Modelarlas solo entre planetas con excentricidad medida es el paso siguiente.
- **Evaluación end-to-end pendiente:** el evaluador está listo; faltan los casos. El tono de ORBIT y que no ofrezca lo que no sabe hacer solo se pueden medir ahí: en las pruebas a mano todavía propuso una vez "filtrar los que ya tienen tiempo del JWST", que no es un filtro que exista.
- **"Los más cercanos" no se puede responder:** el catálogo descargado no trae la distancia (`sy_dist`). Agregarla es volver a bajarlo con esa columna.
- **Entre los rocosos raros, ninguno recomendado está listo para proponer:** ninguno tiene la masa medida. Es un resultado, no un error: para ellos el paso siguiente es velocidad radial, no el JWST. Que la herramienta sirva también para elegir objetivos de seguimiento en tierra es una hipótesis a probar.
- **No está validado con usuarios.** Que el hueco exista para quien escribe propuestas es una hipótesis; el paso siguiente es mostrárselo a 3 a 5 personas y mirar qué hacen con la tabla.

### Fuera de alcance, a propósito

Deploy, autenticación y base de datos relacional (es una herramienta local de un usuario); streaming (las respuestas son cortas y el cuello de botella es el cómputo, no la redacción); multiagente (un grafo con control determinista alcanza y se testea); SHAP (la atribución por z-score robusto es explicable sin otra dependencia); reranker cross-encoder (primero hay que agotar lo que dicen las métricas de recuperación).

---

## Estructura

El código se lee en el orden en que viaja una pregunta: los **datos** (el catálogo y la base de conocimiento), el **agente** que decide qué hacer con ellos, la **API** que lo expone y la **interfaz**. Alrededor, lo que lo verifica: tests, evals y los experimentos que producen cada número de los documentos.

| Carpeta | Qué hay | Archivos |
|---|---|---|
| `odd_worlds/catalog/` | Todo lo que toca el catálogo de la NASA. Código determinista, sin modelo de lenguaje. | `fetch.py` descarga el catálogo una vez y guarda una copia fija · `anomaly.py` el modelo de rareza (Isolation Forest), en qué es raro cada planeta, la calidad del dato y las etiquetas · `filters.py` qué columnas se pueden filtrar y cómo se afloja un filtro · `explore.py` ordenar, listar y contar |
| `odd_worlds/kb/` | La base de conocimiento: lo que ORBIT usa para explicar. | `build.py` baja las fuentes de la lista blanca y las corta en fragmentos · `search.py` búsqueda híbrida (BM25 + embeddings, fusionados con RRF) |
| `odd_worlds/agent/` | ORBIT: el grafo de LangGraph. El modelo interpreta y redacta; el código decide el camino. | `graph.py` nodos, ruteo y memoria · `prompts.py` el personaje y un prompt por tarea · `llm.py` la única puerta a Gemini |
| `api.py` | La API (FastAPI) que usa la interfaz. | `POST /chat` una pregunta · `POST /analyze` filtros editados, sin modelo · `GET /population` el catálogo para dibujar |
| `frontend/` | La web (Next.js). | `app/` la página y las rutas que reenvían a la API · `components/` cada pieza de la pantalla · `lib/` lógica pura con sus tests · `public/art/` imágenes de NASA/ESA, con el origen de cada una en `FUENTES.md` · `DESIGN.md` el sistema de diseño |
| `data/` | Lo descargado y lo calculado. No se edita a mano. | `catalog/` la copia del catálogo y su fecha · `kb/raw/` las páginas tal como se bajaron, legibles · `kb/chunks.parquet` y `kb/embeddings.npy` el índice (se regeneran, fuera del repo) · `conversations.db` las conversaciones (fuera del repo) |
| `tests/` | pytest. Nunca llaman a Gemini ni salen a internet. | `conftest.py` un catálogo sintético y un Gemini simulado · un archivo por comportamiento (`test_cycle.py`, `test_explore.py`, `test_memory.py`…) |
| `evals/` | Evaluación contra Gemini real: lo que los tests no pueden probar. | `evaluator.py` corre casos de punta a punta · `cases.example.jsonl` el formato de un caso · `retrieval.jsonl` consultas etiquetadas para medir la búsqueda |
| `experiments/` → `reports/` | De dónde sale cada número de los documentos. | un script por pregunta (el mínimo de 100 planetas, la excentricidad, la estabilidad, la búsqueda…) y su reporte, en Markdown y JSON |
| `docs/` | Capturas y diseño. | `img/` las capturas de este README · `diseno/` las maquetas de las primeras direcciones visuales |

En la raíz, [`BITACORA.md`](BITACORA.md) es el diario de decisiones: qué se probó, qué falló y por qué quedó lo que quedó.

**Stack:** Python 3.12 · LangGraph · Gemini (google-genai) · scikit-learn · sentence-transformers (`paraphrase-multilingual-MiniLM-L12-v2`, local) · rank-bm25 · pandas · FastAPI · Next.js y three.js para la galaxia y los planetas (sin librería de componentes).
