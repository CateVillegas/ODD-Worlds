# Odd Worlds — exoplanetas raros que todavía nadie pidió mirar

Una herramienta que responde **en español y en lenguaje natural** cuáles de los exoplanetas confirmados son **estadísticamente anómalos**, **en qué** son anómalos y **cuáles de esos conviene observar**.

![Análisis de planetas rocosos: lectura, recomendados, tabla de los 20 más raros y ficha del planeta elegido con su gráfico frente a la población](docs/img/analisis.png)

*"¿Qué planetas rocosos son raros y se podrían observar?": lo que entendió, una lectura corta, los recomendados para observar, los 20 más raros con en qué lo son y si el dato es confiable, y la ficha del elegido frente a la población. Captura de la app con datos reales.*

**Para quién:** quien arma una propuesta de observación de atmósferas de exoplanetas. El tiempo de telescopio es el recurso escaso: en el ciclo 5 del JWST se aprobaron 254 de 2855 propuestas ([STScI](https://www.stsci.edu/contents/newsletters/2026-volume-43-issue-01/jwst-cycle-5-proposal-selection)). Hoy elegir objetivos raros se hace bajando un CSV y abriendo un notebook.

**Qué tiene de distinto:** las herramientas de priorización publicadas ordenan por TSM dentro de cada tipo de planeta: responden "¿cuál es el mejor objetivo de un tipo conocido?". Esta responde **"¿cuál es raro, y por lo tanto tiene una pregunta científica propia, y todavía nadie lo pidió?"**, y dice cuánto confiar en esa rareza.

**Lo que no es:** un chatbot de astronomía. **El modelo de lenguaje no aporta ni un dato.** Interpreta la pregunta y redacta; los números salen del catálogo de la NASA y de código determinista. La interfaz es una mesa de trabajo: se pide en lenguaje natural, y el resultado es una tabla que se puede ordenar, comparar y exportar.

---

## Cuatro reglas de producto

1. **"Raro" se calcula, no se opina.** Isolation Forest sobre período, radio, masa, densidad y temperatura de equilibrio.
2. **Se dice en qué es raro.** Atribución por variable (z-score robusto en la misma escala que ve el modelo).
3. **Raro no alcanza.** Se ordena por TSM, la métrica de espectroscopía de [Kempton et al. 2018](https://arxiv.org/abs/1805.03671) que ya trae el catálogo, y se descartan los planetas con observaciones del JWST ya aprobadas.
4. **Anomalía real ≠ mala medición.** Cada planeta lleva un estado de calidad: `sospechoso`, `valor calculado`, `sin error reportado` u `ok`. Los sospechosos van en una lista aparte, visible y con su motivo: no se descartan en silencio, pero tampoco ocupan el lugar de los planetas interesantes.

---

## Cómo funciona

Un grafo de LangGraph. **El LLM clasifica, extrae filtros y redacta; qué paso sigue lo decide siempre código Python testeable.**

```mermaid
flowchart TD
    Q([pregunta]) --> route
    route -->|conocimiento| kb_search --> explain --> E([respuesta])
    route -->|análisis| parse_filters
    route -->|seguimiento| followup --> E
    route -->|saludo| greeting --> E
    route -->|confianza baja| ask_user --> E
    parse_filters -->|no se pudo interpretar| cant_filter --> E
    parse_filters --> query
    query -->|≥ 100 planetas| score --> observability --> report --> E
    query -->|< 100 y quedan intentos| relax --> query
    query -->|< 100 y nada que aflojar| insufficient --> E
```

- **El ciclo:** si los filtros dejan menos de 100 planetas, `relax` afloja la condición que más limita (10 percentiles del catálogo por vez, hasta 3 veces) y lo anota. Si no alcanza, responde que no hay datos suficientes. **Nunca puntúa con datos insuficientes y nunca queda colgado.**
- **Salida estructurada validada:** la intención y los filtros vuelven del LLM como JSON validado con pydantic (columnas permitidas, tipos, intervalos coherentes). Si no valida, el sistema lo dice en vez de adivinar.
- **Base de conocimiento:** para quien no sabe qué preguntar. Búsqueda híbrida (BM25 + embeddings multilingües locales, fusionados con Reciprocal Rank Fusion) sobre páginas de la NASA, la documentación de columnas del archivo y [`rareza.md`](data/kb/raw/rareza.md), un documento propio con fuentes. Las respuestas terminan con dos preguntas que el sistema sí puede analizar.
- **Conversaciones persistidas** en SQLite con el checkpointer de LangGraph: se puede preguntar por los resultados del análisis anterior.
- **Si Gemini falla**, el análisis igual muestra los números con una plantilla.
- **La API devuelve datos, no solo texto:** el turno que analiza trae los 20 resultados con su atribución, los sospechosos y las recomendaciones. La interfaz los muestra como tabla y el texto del modelo queda como lectura de esa tabla.

### La interfaz

Dirección visual "Catálogo": la página de datos de una revista científica, porque el usuario lee papers todos los días y porque casi toda interfaz de astronomía es oscura con estrellas. Hay tres maquetas comparadas con los mismos datos reales en [`docs/diseno/`](docs/diseno/README.md) y las reglas del sistema de diseño en [`frontend/DESIGN.md`](frontend/DESIGN.md).

![Pantalla de inicio: qué hace, qué se puede pedir y cómo leer los resultados](docs/img/inicio.png)

---

## Decisiones que vale la pena discutir

Detalle completo en la [bitácora](BITACORA.md). Cada número de esta sección sale de un script del repo y enlaza a su reporte.

**La excentricidad se sacó del modelo.** En el catálogo, la mayoría de las excentricidades son exactamente 0, casi todas sin error y en su mayoría de una tabla de Kepler que asume órbitas circulares: una convención, no una medición. Con esa variable adentro, era la que más empujaba a la mitad del top 20, porque los planetas con excentricidad medida parecían raros frente a una población de ceros asumidos. → [`reports/eccentricity.md`](reports/eccentricity.md)

**Gran parte de las masas y radios del catálogo no son mediciones.** El archivo completa valores faltantes con una relación masa-radio, y entre los planetas que usa el modelo es la mayoría. Una "rareza" en el plano masa-radio puede ser de la fórmula y no del planeta. Por eso `valor calculado` es un estado de calidad propio. → [`reports/catalog_profile.md`](reports/catalog_profile.md)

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

Requisitos: Python 3.12, Node 20+ con [pnpm](https://pnpm.io/) y una API key de [Gemini](https://aistudio.google.com/apikey) (solo para la conversación; tests y experimentos no la usan).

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
```

Evaluación de punta a punta (sí gasta crédito de Gemini, por eso pide `--yes`):

```bash
python -m evals.evaluator --check      # valida el archivo de casos, sin llamar a nada
python -m evals.evaluator --yes        # corre los casos y escribe reports/evals.md
```

---

## Limitaciones conocidas

- **Raro en el catálogo no es raro en el universo.** El catálogo está sesgado por los métodos de detección (planetas grandes y cercanos son más fáciles de ver).
- **Los scores dependen de la consulta.** Se normalizan dentro de cada subconjunto, así que no se comparan entre preguntas.
- **"Recomendado" todavía no exige un mínimo de TSM.** Hoy se ordena por TSM; el paso siguiente son los umbrales por tamaño de planeta de Kempton+2018.
- **Las órbitas excéntricas genuinas quedan fuera del score.** Modelarlas solo entre planetas con excentricidad medida es el paso siguiente.
- **Evaluación end-to-end pendiente:** el evaluador está listo; faltan los casos.
- **Mucha rareza es de masas calculadas.** Entre los rocosos, la mayoría de los más raros lo son por la relación masa-radio, y casi todos esos tienen la masa calculada con una fórmula. La interfaz lo marca; el experimento pendiente compara el ranking con y sin esos planetas.
- **No está validado con usuarios.** Que el hueco exista para quien escribe propuestas es una hipótesis; el paso siguiente es mostrárselo a 3 a 5 personas y mirar qué hacen con la tabla.

### Fuera de alcance, a propósito

Deploy, autenticación y base de datos relacional (es una herramienta local de un usuario); streaming (las respuestas son cortas y el cuello de botella es el cómputo, no la redacción); multiagente (un grafo con control determinista alcanza y se testea); SHAP (la atribución por z-score robusto es explicable sin otra dependencia); reranker cross-encoder (primero hay que agotar lo que dicen las métricas de recuperación).

---

## Estructura

```
odd_worlds/
  catalog/   fetch.py (descarga y snapshot) · anomaly.py (modelo, atribución, calidad) · filters.py
  kb/        build.py (descarga y chunking) · search.py (búsqueda híbrida)
  agent/     graph.py (grafo) · prompts.py · llm.py (Gemini)
api.py       FastAPI: POST /chat, GET /population
frontend/    Next.js (DESIGN.md: sistema de diseño)
docs/        maquetas de diseño y capturas
experiments/ scripts que generan reports/
evals/       evaluador end-to-end y consultas etiquetadas de recuperación
tests/       pytest
```

**Stack:** Python 3.12 · LangGraph · Gemini (google-genai) · scikit-learn · sentence-transformers (`paraphrase-multilingual-MiniLM-L12-v2`, local) · rank-bm25 · pandas · FastAPI · Next.js (sin librería de componentes).
