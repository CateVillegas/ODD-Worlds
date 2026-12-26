"use client"

import type { Population } from "@/lib/types"
import { fmt } from "@/lib/format.mjs"
import { ANALYSIS_EXAMPLES, EXPLORE_EXAMPLES } from "@/components/hero"

// Páginas de consulta. Van aparte de la herramienta a propósito: quien llega
// no lee antes de probar; vuelve acá cuando un resultado le genera una duda.
// Cada pregunta de ejemplo es un botón: leer una idea y probarla es un clic.

// Cabecera de página: arte a todo el ancho con el título encima, como las
// portadas de "La historia". El crédito va siempre visible.
function Banner({ img, pos, credit, eyebrow, title, lede }: { img: string; pos?: string; credit: string; eyebrow: string; title: React.ReactNode; lede?: string }) {
  return (
    <header className="banner">
      <img src={img} alt="" style={{ objectPosition: pos ?? "50% 50%" }} />
      <div className="banner-scrim" />
      <div className="banner-copy">
        <span className="eyebrow gold">{eyebrow}</span>
        <h1>{title}</h1>
        {lede && <p>{lede}</p>}
      </div>
      <p className="credit">{credit}</p>
    </header>
  )
}

const KNOWLEDGE_EXAMPLES = [
  "¿Qué es el TSM y por qué importa?",
  "¿Por qué casi no hay planetas de entre 1,5 y 2 radios terrestres?",
  "¿Qué es un júpiter caliente?",
]

const FOLLOWUP_EXAMPLES = ["¿Por qué el primero es raro?", "¿Cuáles apartaste por dato dudoso y por qué?"]

export function IdeasPage({ busy, canFollowUp, onAsk }: { busy: boolean; canFollowUp: boolean; onAsk: (q: string) => void }) {
  const groups: { n: string; title: string; sub: string; text: string; qs: string[]; off?: boolean }[] = [
    {
      n: "I",
      title: "Explorar",
      sub: "los más o los menos de algo",
      text: "Ordeno, listo o cuento planetas del catálogo entero: por temperatura, tamaño, masa, TSM, brillo de la estrella o año. Te marco cuáles además son raros y cuáles ya mira el JWST.",
      qs: EXPLORE_EXAMPLES,
    },
    {
      n: "II",
      title: "Analizar",
      sub: "los más raros de un grupo",
      text: "Por radio, masa, densidad, período, temperatura, excentricidad o método de descubrimiento. Si quedan menos de 100 planetas, aflojo los filtros y te aviso.",
      qs: ANALYSIS_EXAMPLES,
    },
    {
      n: "III",
      title: "Entender",
      sub: "qué significa cada cosa",
      text: "Conceptos, columnas del catálogo y lo que calculo (rareza, σ, TSM, JWST), respondidos con páginas de la NASA y la documentación del archivo. Si algo de lo que te muestro no se entiende, preguntámelo.",
      qs: KNOWLEDGE_EXAMPLES,
    },
    {
      n: "IV",
      title: "Repreguntar",
      sub: "sobre el último resultado",
      text: canFollowUp
        ? "Pregunto sobre lo que ya calculé, sin volver a correr el modelo."
        : "Después de un análisis o una búsqueda: pregunto sobre lo que ya calculé, sin volver a correr el modelo.",
      qs: FOLLOWUP_EXAMPLES,
      off: !canFollowUp,
    },
  ]
  return (
    <section className="page">
      <Banner
        img="/art/kepler-16b.webp"
        pos="50% 88%"
        credit="Kepler-16b y sus dos soles (ilustración) · NASA/JPL-Caltech"
        eyebrow="Ideas para preguntar"
        title={
          <>
            Cuatro maneras de <em>preguntar</em>
          </>
        }
        lede="Tocá cualquier pregunta para probarla."
      />
      <div className="realms">
        {groups.map((g) => (
          <div className="realm" key={g.n}>
            <span className="realm-n">{g.n}</span>
            <h2>{g.title}</h2>
            <i className="realm-sub">{g.sub}</i>
            <p>{g.text}</p>
            <ol className="examples">
              {g.qs.map((q, k) => (
                <li key={q}>
                  <button disabled={busy || g.off} onClick={() => onAsk(q)}>
                    <span className="ex-n">{String(k + 1).padStart(2, "0")}</span>
                    <span className="ex-q">{q}</span>
                    <span className="ex-go" aria-hidden="true">→</span>
                  </button>
                </li>
              ))}
            </ol>
          </div>
        ))}
      </div>
    </section>
  )
}

export function GuidePage() {
  const rows: [string, React.ReactNode][] = [
    [
      "Rareza",
      <>
        <p>
          Un percentil: <b className="mono">99,5</b> quiere decir más raro que el 99,5% de los planetas comparables. Es
          relativo a tu pregunta: un planeta puede ser común entre todos y raro entre los rocosos.
        </p>
        <p className="muted">
          La calcula un Isolation Forest sobre período, radio, masa, densidad y temperatura, solo con lo que se midió.
        </p>
      </>,
    ],
    [
      "En qué es raro",
      <p>
        Cuántas dispersiones (σ) se aleja cada variable de la mediana del grupo:{" "}
        <span className="mono" style={{ color: "var(--signal)" }}>↑</span> mayor que lo típico,{" "}
        <span className="mono" style={{ color: "var(--cool)" }}>↓</span> menor.
      </p>,
    ],
    [
      "Calidad del dato",
      <>
        <div className="badges">
          <span className="badge q-ok">medido</span>
          <span className="badge q-calc">masa o radio calculado</span>
          <span className="badge q-noerr">sin error reportado</span>
          <span className="badge q-bad">dato dudoso</span>
        </div>
        <p>
          A buena parte del catálogo el archivo le completó la masa o el radio con una fórmula. Esos valores no entran al
          modelo: el planeta se compara solo en lo medido. Los dudosos van en una lista aparte, no se esconden.
        </p>
      </>,
    ],
    [
      "Para observar",
      <p>
        Raros, sin dato dudoso y sin observaciones del JWST aprobadas. Primero los que tienen la masa medida (sin ella no
        se interpreta el espectro, Batalha et al. 2019); después, por TSM, la métrica estándar para priorizar
        espectroscopía de transmisión (Kempton et al. 2018).
      </p>,
    ],
    [
      "Las ilustraciones",
      <p>
        El planeta 3D y el tránsito son dibujos hechos con los números: color por temperatura, tamaño por radio,
        tránsito a escala real. No son imágenes del planeta: nadie tiene una foto de casi ninguno.
      </p>,
    ],
  ]
  const roman = ["I", "II", "III", "IV", "V"]
  return (
    <section className="page">
      <Banner
        img="/art/pilares.webp"
        pos="50% 35%"
        credit="Pilares de la Creación · JWST · NASA, ESA, CSA, STScI; J. DePasquale, A. Koekemoer, A. Pagan (STScI)"
        eyebrow="Cómo leer los resultados"
        title={
          <>
            Qué quiere decir <em>cada número</em>
          </>
        }
      />
      <div className="guide">
        {rows.map(([t, body], i) => (
          <div className="guide-row" key={t}>
            <span className="realm-n">{roman[i]}</span>
            <h2>{t}</h2>
            <div className="guide-body">{body}</div>
          </div>
        ))}
      </div>
    </section>
  )
}

const SOURCES: [string, string][] = [
  ["Tabla Planetary Systems (NASA Exoplanet Archive)", "https://exoplanetarchive.ipac.caltech.edu/"],
  ["Documentación de columnas del archivo", "https://exoplanetarchive.ipac.caltech.edu/docs/API_PS_columns.html"],
  ["NASA: tipos de planetas", "https://science.nasa.gov/exoplanets/planet-types/"],
  ["NASA: mundos extraños", "https://science.nasa.gov/exoplanets/immersive/strange-new-worlds/"],
  ["NASA: ¿es la Tierra rara?", "https://science.nasa.gov/universe/exoplanets/is-earth-an-oddball/"],
]

export function DataPage({ population }: { population: Population | null }) {
  // Los números salen de /population, no están escritos a mano.
  const total = population?.pl_name.length
  const rare = population?.rarity?.filter((r) => r != null && r >= 0.98).length
  const doubtful = population?.rarity?.filter((r) => r == null).length
  return (
    <section className="page">
      <Banner
        img="/art/trappist-1-planetas.webp"
        pos="30% 50%"
        credit="Los siete planetas de TRAPPIST-1 (ilustración) · NASA/JPL-Caltech"
        eyebrow="Los datos"
        title={
          <>
            De dónde <em>sale todo</em>
          </>
        }
        lede="Del catálogo público de la NASA, descargado una vez y guardado. El modelo de lenguaje no aporta ningún dato: interpreta la pregunta y redacta con los números."
      />
      <dl className="facts">
        <div>
          <dd>{total != null ? fmt(total, 0) : "—"}</dd>
          <dt>planetas con período, tamaño y temperatura para comparar</dt>
        </div>
        <div>
          <dd className="pink">{rare != null ? fmt(rare, 0) : "—"}</dd>
          <dt>el 2% más raro del catálogo entero</dt>
        </div>
        <div>
          <dd>{doubtful != null ? fmt(doubtful, 0) : "—"}</dd>
          <dt>sin rareza: dato dudoso o sin lo medido para compararlos</dt>
        </div>
      </dl>
      <div className="sources-wrap">
        <span className="eyebrow gold">Fuentes</span>
        <ol className="sources">
          {SOURCES.map(([label, url], i) => (
            <li key={url}>
              <span className="ex-n">{String(i + 1).padStart(2, "0")}</span>
              <a href={url} target="_blank" rel="noreferrer">
                {label}
              </a>
            </li>
          ))}
        </ol>
        <p className="caption">
          Descarga del catálogo: {population?.catalog.downloaded_utc?.slice(0, 10) ?? "—"}. Las imágenes son de NASA/JPL y
          ESA/Webb, con su crédito junto a cada una.
        </p>
      </div>
    </section>
  )
}
