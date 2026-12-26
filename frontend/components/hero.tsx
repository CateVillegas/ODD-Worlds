"use client"

import type { Condition, Population } from "@/lib/types"
import { Galaxy } from "@/components/galaxy"
import { SearchBox } from "@/components/search-box"

// Las preguntas de ejemplo están elegidas para funcionar: cada análisis deja
// más de 100 planetas (el mínimo para medir rareza) con el catálogo actual.
export const ANALYSIS_EXAMPLES = [
  "¿Qué planetas rocosos son raros y se podrían observar?",
  "Gigantes calientes raros",
  "Planetas rocosos alrededor de enanas rojas",
  "Los más raros entre los descubiertos por velocidad radial",
]

// Sin escribir: filtros armados, para quien prefiere empezar por los datos
// (y para cuando no hay modelo de lenguaje disponible).
export const START_FILTERS: { label: string; filters: Condition[] }[] = [
  { label: "Todo el catálogo", filters: [] },
  { label: "Rocosos", filters: [{ column: "pl_rade", low: null, high: 1.6, equals: null }] },
  { label: "Gigantes", filters: [{ column: "pl_rade", low: 6, high: null, equals: null }] },
]

// La portada es la herramienta, no un folleto: una frase, el buscador y
// ejemplos para hacer clic. La galaxia de atrás son los datos reales, así
// que antes de escribir nada ya se ve qué busca el producto (los puntos rosas).
export function Hero({
  population,
  busy,
  onAsk,
  onAnalyze,
}: {
  population: Population | null
  busy: boolean
  onAsk: (q: string) => void
  onAnalyze: (filters: Condition[]) => void
}) {
  return (
    <section className="hero">
      {/* El horizonte: los acantilados de Carina del JWST, el mismo cielo que
          abre "La historia". Es fondo, no dato; por eso va tenue y con su crédito. */}
      <div className="hero-bg" aria-hidden="true">
        <img src="/art/acantilados-carina.webp" alt="" />
      </div>
      <div className="hero-copy">
        <span className="eyebrow">Exoplanetas confirmados · NASA</span>
        <h1>
          Encontrá los mundos <b>más raros</b> que nadie miró todavía
        </h1>
        <p className="lede">Preguntá por un grupo de planetas: te digo cuáles son raros, en qué, y cuál conviene observar.</p>
        <SearchBox big busy={busy} placeholder="Ej.: planetas rocosos raros que se puedan observar" onAsk={onAsk} />
        <div className="hints">
          {ANALYSIS_EXAMPLES.slice(0, 3).map((q) => (
            <button key={q} className="chip-q" disabled={busy} onClick={() => onAsk(q)}>
              {q}
            </button>
          ))}
        </div>
        <div className="hints">
          <span className="muted">o explorá sin escribir:</span>
          {START_FILTERS.map((s) => (
            <button key={s.label} className="chip-q ghost" disabled={busy} onClick={() => onAnalyze(s.filters)}>
              {s.label}
            </button>
          ))}
        </div>
        <div className="steps" aria-label="Cómo funciona">
          <span>
            <i>1</i>Elegís un grupo
          </span>
          <span>
            <i>2</i>Un modelo mide qué tan raro es cada uno
          </span>
          <span>
            <i>3</i>Te muestro cuáles se pueden observar
          </span>
        </div>
      </div>
      <Galaxy population={population} />
      <p className="credit">Fondo: acantilados cósmicos de Carina · JWST · NASA, ESA, CSA, and STScI</p>
    </section>
  )
}
