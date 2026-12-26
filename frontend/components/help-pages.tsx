"use client"

import type { Population } from "@/lib/types"
import { fmt } from "@/lib/format.mjs"
import { ANALYSIS_EXAMPLES } from "@/components/hero"

// Páginas de consulta. Van aparte de la herramienta a propósito: quien llega
// no lee antes de probar; vuelve acá cuando un resultado le genera una duda.
// Cada pregunta de ejemplo es un botón: leer una idea y probarla es un clic.

const KNOWLEDGE_EXAMPLES = [
  "¿Qué es el TSM y por qué importa?",
  "¿Por qué casi no hay planetas de entre 1,5 y 2 radios terrestres?",
  "¿Qué es un júpiter caliente?",
]

const FOLLOWUP_EXAMPLES = ["¿Por qué el primero es raro?", "¿Cuáles apartaste por dato dudoso y por qué?"]

export function IdeasPage({ busy, canFollowUp, onAsk }: { busy: boolean; canFollowUp: boolean; onAsk: (q: string) => void }) {
  const card = (eyebrow: string, title: string, text: string, qs: string[], disabled = false) => (
    <div className="card">
      <span className="eyebrow">{eyebrow}</span>
      <h3>{title}</h3>
      <p>{text}</p>
      <div className="qs">
        {qs.map((q) => (
          <button key={q} className="chip-q" disabled={busy || disabled} onClick={() => onAsk(q)}>
            {q}
          </button>
        ))}
      </div>
    </div>
  )
  return (
    <section>
      <header className="page-head">
        <span className="eyebrow">Ideas para preguntar</span>
        <h1>Tres cosas que podés pedir</h1>
        <p>Tocá cualquier pregunta para probarla.</p>
      </header>
      <div className="cards">
        {card(
          "Analizar",
          "Los más raros de un grupo",
          "Por radio, masa, densidad, período, temperatura, excentricidad o método de descubrimiento. Si quedan menos de 100 planetas, aflojo los filtros y te aviso.",
          ANALYSIS_EXAMPLES,
        )}
        {card(
          "Entender",
          "Qué significa cada cosa",
          "Conceptos y columnas del catálogo, respondidos con páginas de la NASA y la documentación del archivo.",
          KNOWLEDGE_EXAMPLES,
        )}
        {card(
          "Repreguntar",
          "Sobre el último resultado",
          canFollowUp
            ? "Pregunto sobre lo que ya calculé, sin volver a correr el modelo."
            : "Disponible después de un análisis: pregunto sobre lo que ya calculé, sin volver a correr el modelo.",
          FOLLOWUP_EXAMPLES,
          !canFollowUp,
        )}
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
  return (
    <section>
      <header className="page-head">
        <span className="eyebrow">Cómo leer los resultados</span>
        <h1>Qué quiere decir cada número</h1>
      </header>
      <div className="guide">
        {rows.map(([t, body]) => (
          <div className="card" key={t}>
            <h3>{t}</h3>
            <div>{body}</div>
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
    <section>
      <header className="page-head">
        <span className="eyebrow">Los datos</span>
        <h1>De dónde sale todo</h1>
        <p>
          Del catálogo público de la NASA, descargado una vez y guardado. El sistema no sale a internet mientras responde,
          y el modelo de lenguaje no aporta ningún dato: solo interpreta la pregunta y redacta con los números.
        </p>
      </header>
      <div className="facts">
        <div className="fact">
          <span className="eyebrow">Planetas</span>
          <b className="mono">{total != null ? fmt(total, 0) : "—"}</b>
          <span>con período, radio o masa y temperatura para comparar</span>
        </div>
        <div className="fact">
          <span className="eyebrow">Más raros</span>
          <b className="mono" style={{ color: "var(--signal)" }}>{rare != null ? fmt(rare, 0) : "—"}</b>
          <span>el 2% más raro del catálogo entero (los puntos rosas de la portada)</span>
        </div>
        <div className="fact">
          <span className="eyebrow">Sin rareza</span>
          <b className="mono">{doubtful != null ? fmt(doubtful, 0) : "—"}</b>
          <span>con dato dudoso (confirmación discutida o error enorme) o sin lo medido para compararlos</span>
        </div>
      </div>
      <h3 className="section">Fuentes</h3>
      <ul className="sources">
        {SOURCES.map(([label, url]) => (
          <li key={url}>
            <a href={url} target="_blank" rel="noreferrer">
              {label}
            </a>
          </li>
        ))}
      </ul>
      <p className="caption">
        Descarga del catálogo: {population?.catalog.downloaded_utc?.slice(0, 10) ?? "—"}.
      </p>
    </section>
  )
}
