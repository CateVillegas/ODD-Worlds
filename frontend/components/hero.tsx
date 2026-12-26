"use client"

import type { Condition, Population } from "@/lib/types"
import { fmt } from "@/lib/format.mjs"
import { catalogCounts } from "@/lib/counts.mjs"
import { Galaxy } from "@/components/galaxy"
import { SearchBox } from "@/components/search-box"
import type { View } from "@/components/sidebar"

// Las preguntas de ejemplo están elegidas para funcionar: cada análisis deja
// más de 100 planetas (el mínimo para medir rareza) con el catálogo actual.
export const ANALYSIS_EXAMPLES = [
  "¿Qué planetas rocosos son raros y se podrían observar?",
  "Gigantes calientes raros",
  "Planetas rocosos alrededor de enanas rojas",
  "Los más raros entre los descubiertos por velocidad radial",
]

// Explorar el catálogo sin hablar de rareza: rankings, listas y conteos.
export const EXPLORE_EXAMPLES = [
  "¿Cuáles son los planetas más fríos?",
  "Los mejores objetivos para el JWST entre los rocosos",
  "¿Cuántos planetas hay alrededor de enanas rojas?",
]

// La portada muestra una de cada clase: buscar, encontrar lo raro, y otra búsqueda.
const HOME_EXAMPLES = [EXPLORE_EXAMPLES[0], ANALYSIS_EXAMPLES[0], EXPLORE_EXAMPLES[1]]

// Sin escribir: filtros armados, para quien prefiere empezar por los datos
// (y para cuando no hay modelo de lenguaje disponible).
export const START_FILTERS: { label: string; filters: Condition[] }[] = [
  { label: "Todo el catálogo", filters: [] },
  { label: "Rocosos", filters: [{ column: "pl_rade", low: null, high: 1.6, equals: null }] },
  { label: "Gigantes", filters: [{ column: "pl_rade", low: 6, high: null, equals: null }] },
]

// Íconos de línea dorada para las tres maneras de preguntar, dibujados para
// esta marca (mismo trazo que el logo), no sacados de un set genérico.
const WAYS: { title: string; sub: string; icon: React.ReactNode }[] = [
  {
    title: "Explorar",
    sub: "los más o los menos de algo",
    icon: (
      <>
        <path d="M16 20h32M16 30h24M16 40h16M16 50h8" />
        <path d="M50 34v14M45.5 43.5 50 48l4.5-4.5" />
      </>
    ),
  },
  {
    title: "Analizar",
    sub: "los más raros de un grupo",
    icon: (
      <>
        <circle cx="32" cy="32" r="14" />
        <circle cx="32" cy="32" r="6" />
        <path d="M32 12v8M32 44v8M12 32h8M44 32h8" />
        <circle cx="43" cy="21" r="2.4" fill="#f0559a" stroke="none" />
      </>
    ),
  },
  {
    title: "Entender",
    sub: "qué significa cada cosa",
    icon: (
      <>
        <path d="M14 20c6-3 12-3 18 1 6-4 12-4 18-1v24c-6-3-12-3-18 1-6-4-12-4-18-1z" />
        <path d="M32 21v24" />
        <path d="M23 14l.9 2.6 2.6.9-2.6.9-.9 2.6-.9-2.6-2.6-.9 2.6-.9z" fill="#e3c07f" stroke="none" />
      </>
    ),
  },
  {
    title: "Repreguntar",
    sub: "sobre el último resultado",
    icon: (
      <>
        <ellipse cx="32" cy="32" rx="18" ry="8" transform="rotate(-20 32 32)" />
        <path d="M46 20l3 4-4.6 1.4" />
        <circle cx="32" cy="32" r="3" fill="#f4ead2" stroke="none" />
      </>
    ),
  },
]

export function Hero({
  population,
  busy,
  onAsk,
  onAnalyze,
  onView,
}: {
  population: Population | null
  busy: boolean
  onAsk: (q: string) => void
  onAnalyze: (filters: Condition[]) => void
  onView: (v: View) => void
}) {
  const c = catalogCounts(population)
  return (
    <div className="home">
      {/* I. La portada es la herramienta: arte a pantalla completa, una frase
          y el buscador. Nada que leer antes de probar. */}
      <section className="home-hero">
        {/* El arte es un panel a la derecha que se funde con la noche, no un
            fondo con texto encima: así nada se pisa, mida lo que mida la
            pantalla. */}
        <div className="home-art" aria-hidden="true">
          <img src="/art/acantilados-carina.webp" alt="" />
        </div>
        <div className="home-copy">
          <span className="eyebrow gold">Exoplanetas confirmados · NASA</span>
          <h1>
            Encontrá los mundos <em>más raros</em> que nadie miró todavía
          </h1>
          <SearchBox big busy={busy} placeholder="Preguntá por un grupo de planetas…" onAsk={onAsk} />
          <ol className="examples">
            {HOME_EXAMPLES.map((q, i) => (
              <li key={q}>
                <button disabled={busy} onClick={() => onAsk(q)}>
                  <span className="ex-n">{String(i + 1).padStart(2, "0")}</span>
                  <span className="ex-q">{q}</span>
                  <span className="ex-go" aria-hidden="true">→</span>
                </button>
              </li>
            ))}
          </ol>
          <p className="quick">
            <span>o explorá sin escribir</span>
            {START_FILTERS.map((s) => (
              <button key={s.label} className="linkgold" disabled={busy} onClick={() => onAnalyze(s.filters)}>
                {s.label}
              </button>
            ))}
          </p>
          <dl className="home-stats">
            <div>
              <dd>{c ? fmt(c.n, 0) : "—"}</dd>
              <dt>en el catálogo</dt>
            </div>
            <div>
              <dd className="pink">{c ? fmt(c.rare, 0) : "—"}</dd>
              <dt>los más raros</dt>
            </div>
            <div>
              <dd>{c ? fmt(c.target, 0) : "—"}</dd>
              <dt>sin mirar todavía</dt>
            </div>
          </dl>
        </div>
        <p className="credit">Acantilados Cósmicos, nebulosa de Carina (foto del JWST) · NASA, ESA, CSA, STScI</p>
      </section>

      {/* II. El mapa: los datos de verdad, para ver qué busca el producto. */}
      <section className="home-map">
        <header className="sec-head">
          <span className="eyebrow gold">II · El mapa</span>
          <h2>
            Cada punto es <em>un planeta real</em>
          </h2>
          <p>
            Ubicados por cuánto tardan en dar la vuelta a su estrella, su tamaño y su temperatura. Los rosas son los que un
            modelo encontró lejos de todos los demás. Arrastrá para girarlo.
          </p>
        </header>
        <div className="map-frame">
          <span className="corner tl" />
          <span className="corner tr" />
          <span className="corner bl" />
          <span className="corner br" />
          <Galaxy population={population} />
        </div>
      </section>

      {/* III. Las maneras de preguntar, como los "reinos" de un mapa. */}
      <section className="home-ways">
        <header className="sec-head center">
          <span className="eyebrow gold">III · Qué podés pedir</span>
          <h2>Cuatro maneras de preguntar</h2>
        </header>
        <div className="ways">
          {WAYS.map((w) => (
            <button key={w.title} className="way" onClick={() => onView("ideas")}>
              <span className="arch">
                <svg viewBox="0 0 64 64" fill="none" stroke="#e3c07f" strokeWidth="1.3" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                  {w.icon}
                </svg>
              </span>
              <b>{w.title}</b>
              <i>{w.sub}</i>
            </button>
          ))}
        </div>
      </section>
    </div>
  )
}
