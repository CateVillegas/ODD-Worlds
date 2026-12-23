import type { Condition } from "@/lib/types"
import { fmt } from "@/lib/format.mjs"

// Las preguntas de ejemplo están elegidas para funcionar: cada análisis deja
// más de 100 planetas (el mínimo para medir rareza) con el catálogo actual.
export const ANALYSIS_EXAMPLES = [
  "¿Qué planetas rocosos son raros y se podrían observar?",
  "Gigantes calientes raros",
  "Planetas rocosos alrededor de enanas rojas",
  "Los más raros entre los descubiertos por velocidad radial",
]

const KNOWLEDGE_EXAMPLES = [
  "¿Qué es el TSM y por qué importa?",
  "¿Por qué casi no hay planetas de entre 1,5 y 2 radios terrestres?",
  "¿Qué es un júpiter caliente?",
]

// Sin escribir: filtros armados, para quien prefiere empezar por los datos
// (y para cuando no hay modelo de lenguaje disponible).
const START_FILTERS: { label: string; filters: Condition[] }[] = [
  { label: "Todo el catálogo", filters: [] },
  { label: "Rocosos (radio ≤ 1,6 R⊕)", filters: [{ column: "pl_rade", low: null, high: 1.6, equals: null }] },
  { label: "Gigantes (radio ≥ 6 R⊕)", filters: [{ column: "pl_rade", low: 6, high: null, equals: null }] },
]

export function Intro({
  complete,
  onAsk,
  onAnalyze,
}: {
  complete?: number
  onAsk: (q: string) => void
  onAnalyze: (filters: Condition[]) => void
}) {
  return (
    <section className="intro">
      <h1>¿Qué planeta vale la pena mirar?</h1>
      <p className="lede">
        Odd Worlds busca entre {complete ? fmt(complete, 0) : "los"} exoplanetas confirmados con datos completos los que son
        estadísticamente raros, dice <em>en qué</em> son raros, separa los que parecen un error de medición y recomienda
        los que se pueden observar y el JWST todavía no tiene en agenda. La rareza la calcula un modelo; el lenguaje
        solo sirve para pedirla y explicarla, y todo se puede hacer también con filtros.
      </p>
      <p className="start">
        <span className="eyebrow">Empezar sin escribir</span>
        {START_FILTERS.map((s) => (
          <button key={s.label} className="btn" onClick={() => onAnalyze(s.filters)}>
            {s.label}
          </button>
        ))}
      </p>

      <div className="caps">
        <div className="cap">
          <span className="eyebrow">Analizar</span>
          <h3>Los más raros de un grupo</h3>
          <p>
            Por radio, masa, densidad, período, temperatura del planeta o de su estrella, excentricidad o método de
            descubrimiento. Hacen falta al menos 100 planetas; si quedan menos, aflojo los filtros y te lo digo.
          </p>
          <ul>
            {ANALYSIS_EXAMPLES.map((q) => (
              <li key={q}>
                <button className="linklike" onClick={() => onAsk(q)}>
                  {q}
                </button>
              </li>
            ))}
          </ul>
        </div>
        <div className="cap">
          <span className="eyebrow">Entender</span>
          <h3>Qué significa cada cosa</h3>
          <p>
            Conceptos y columnas del catálogo, respondidos con páginas de la NASA y la documentación del archivo, con
            las fuentes al final.
          </p>
          <ul>
            {KNOWLEDGE_EXAMPLES.map((q) => (
              <li key={q}>
                <button className="linklike" onClick={() => onAsk(q)}>
                  {q}
                </button>
              </li>
            ))}
          </ul>
        </div>
        <div className="cap">
          <span className="eyebrow">Repreguntar</span>
          <h3>Sobre el resultado</h3>
          <p>
            Después de un análisis podés preguntar por lo que ya calculé, sin volver a correr el modelo: por qué uno es
            raro, cuáles aparté, cómo se comparan dos.
          </p>
          <ul>
            <li className="muted">¿Por qué el primero es raro?</li>
            <li className="muted">¿Cuáles apartaste y por qué?</li>
          </ul>
        </div>
      </div>

      <dl className="howto">
        <dt>Rareza</dt>
        <dd>
          Percentil dentro de la pregunta: 99,5 es más raro que el 99,5% de los planetas comparables. Un planeta puede
          ser común entre todos y raro entre los rocosos. La calcula un Isolation Forest sobre período, radio, masa,
          densidad y temperatura, pero solo con lo que se midió.
        </dd>
        <dt>En qué es raro</dt>
        <dd>
          Cuántas dispersiones (σ) se aleja cada variable de la mediana del grupo, y hacia qué lado:{" "}
          <span className="mono">↑</span> mayor que lo típico, <span className="mono">↓</span> menor.
        </dd>
        <dt>Dato</dt>
        <dd>
          <span className="badge q-ok">medido</span>
          <span className="badge q-calc">masa o radio calculado</span>
          <span className="badge q-noerr">sin error reportado</span>
          <span className="badge q-bad">dato dudoso</span>
          <br />
          A la mitad del catálogo el archivo le completó la masa o el radio con una fórmula. Esos valores no entran al
          modelo: el planeta se compara con los demás solo en lo medido (dice «sin masa medida»). Los dudosos van en una
          lista aparte.
        </dd>
        <dt>Para observar</dt>
        <dd>
          Raros, sin dato dudoso y sin observaciones del JWST aprobadas. Primero los que tienen la masa medida (sin ella
          no se puede interpretar el espectro, Batalha et al. 2019); después, por TSM, la métrica estándar para priorizar
          espectroscopía de transmisión (Kempton et al. 2018).
        </dd>
      </dl>
    </section>
  )
}
