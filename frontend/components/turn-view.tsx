import { forwardRef } from "react"
import type { Condition, Population, Turn } from "@/lib/types"
import { splitSuggestions } from "@/lib/suggest.mjs"
import { AnswerText } from "@/components/answer-text"
import { AnalysisView } from "@/components/analysis-view"
import { ExplorationView } from "@/components/exploration-view"
import { OrbitAvatar } from "@/components/orbit-avatar"

// Cada turno es una entrada de bitácora: un nodo numerado en una línea de
// tiempo, la pregunta tal como se escribió (en tamaño de lectura, no como
// título: es texto del usuario, con sus errores de tipeo) y la respuesta con
// su clase dicha. Así se ve de un vistazo qué fue un análisis y qué no.
const KIND: Record<string, string> = {
  analysis: "Análisis",
  explore: "Búsqueda en el catálogo",
  knowledge: "Respuesta",
  followup: "Sobre el resultado",
}

function kindOf(turn: Turn) {
  if (turn.filters) return "Análisis con filtros"
  if (turn.analysis) return "Análisis"
  if (turn.exploration) return "Búsqueda en el catálogo"
  return (turn.intent && KIND[turn.intent]) || "Respuesta"
}

export const TurnView = forwardRef<
  HTMLElement,
  {
    turn: Turn
    index: number
    population: Population | null
    busy: boolean
    onRetry: () => void
    onAsk: (q: string) => void
    onAnalyze: (filters: Condition[]) => void
  }
>(function TurnView({ turn, index, population, busy, onRetry, onAsk, onAnalyze }, ref) {
  const isAnalysis = Boolean(turn.analysis || turn.filters)
  const { body, suggestions } = splitSuggestions(turn.answer ?? "")
  return (
    <article className={`turn ${isAnalysis ? "is-analysis" : ""}`} ref={ref} aria-busy={turn.status === "loading"}>
      <span className="turn-node" aria-hidden="true">
        {String(index + 1).padStart(2, "0")}
      </span>
      <header className="turn-head">
        <span className="turn-label">{turn.filters ? "Tus filtros" : "Tu pregunta"}</span>
        <h2 className="turn-q">{turn.question}</h2>
      </header>

      {turn.status === "loading" && (
        <p className="working" role="status">
          <OrbitAvatar size={36} thinking />
          {turn.filters
            ? "ORBIT está analizando con tus filtros: filtra el catálogo y entrena el modelo."
            : "ORBIT está pensando. Un análisis tarda unos segundos: filtra el catálogo, entrena el modelo y redacta."}
        </p>
      )}

      {turn.status === "error" && (
        <div className="error" role="alert">
          <p>{turn.error}</p>
          <button className="btn" onClick={onRetry}>
            Reintentar
          </button>
        </div>
      )}

      {turn.status === "done" && (
        <div className="turn-body">
          {/* Quien responde tiene cara: ORBIT, con la clase de respuesta al lado. */}
          <div className="orbit-sign">
            <OrbitAvatar size={36} />
            <span className="turn-label gold">ORBIT · {kindOf(turn)}</span>
          </div>
          {turn.analysis ? (
            <AnalysisView analysis={turn.analysis} answer={turn.answer ?? ""} population={population} busy={busy} onAnalyze={onAnalyze} />
          ) : turn.exploration ? (
            <ExplorationView exploration={turn.exploration} answer={turn.answer ?? ""} population={population} busy={busy} onAnalyze={onAnalyze} />
          ) : (
            <div className={suggestions.length ? "reply-grid" : undefined}>
              <div className="prose reply">
                <AnswerText text={body} />
              </div>
              {suggestions.length > 0 && (
                <aside className="next">
                  <span className="turn-label">Para seguir</span>
                  <ol className="examples">
                    {suggestions.map((q, i) => (
                      <li key={q}>
                        <button disabled={busy} onClick={() => onAsk(q)}>
                          <span className="ex-n">{String(i + 1).padStart(2, "0")}</span>
                          <span className="ex-q">{q}</span>
                          <span className="ex-go" aria-hidden="true">→</span>
                        </button>
                      </li>
                    ))}
                  </ol>
                </aside>
              )}
            </div>
          )}
        </div>
      )}
    </article>
  )
})
