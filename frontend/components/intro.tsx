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

export function Intro({ complete, onAsk }: { complete?: number; onAsk: (q: string) => void }) {
  return (
    <section className="intro">
      <h1>¿Qué planeta vale la pena mirar?</h1>
      <p className="lede">
        Odd Worlds busca entre {complete ? fmt(complete, 0) : "los"} exoplanetas confirmados con datos completos los que son
        estadísticamente raros, dice <em>en qué</em> son raros, separa los que parecen un error de medición y recomienda
        los que se pueden observar y el JWST todavía no tiene en agenda. La rareza la calcula un modelo; el lenguaje
        solo sirve para pedirla y explicarla.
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
          De 0 a 1, dentro de la pregunta: un planeta puede ser común entre todos y raro entre los rocosos. La calcula un
          Isolation Forest sobre período, radio, masa, densidad y temperatura.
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
          Un valor calculado lo completó el archivo con una fórmula: su rareza puede ser de la fórmula y no del planeta.
          Los dudosos van en una lista aparte.
        </dd>
        <dt>Para observar</dt>
        <dd>
          Raros, sin dato dudoso, sin observaciones del JWST aprobadas y ordenados por TSM, la métrica estándar para
          priorizar espectroscopía de transmisión (Kempton et al. 2018).
        </dd>
      </dl>
    </section>
  )
}
