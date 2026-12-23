import { forwardRef } from "react"
import type { Condition, Population, Turn } from "@/lib/types"
import { AnswerText } from "@/components/answer-text"
import { AnalysisView } from "@/components/analysis-view"

export const TurnView = forwardRef<
  HTMLElement,
  {
    turn: Turn
    population: Population | null
    busy: boolean
    onRetry: () => void
    onAsk: (q: string) => void
    onAnalyze: (filters: Condition[]) => void
  }
>(function TurnView({ turn, population, busy, onRetry, onAnalyze }, ref) {
  return (
    <article className="turn" ref={ref} aria-busy={turn.status === "loading"}>
      <h2 className="turn-q">{turn.question}</h2>

      {turn.status === "loading" && (
        <p className="working" role="status">
          <span className="orbit" aria-hidden="true" />
          {turn.filters
            ? "Analizando con tus filtros: filtra el catálogo y entrena el modelo."
            : "Trabajando. Un análisis tarda unos segundos: filtra el catálogo, entrena el modelo y redacta."}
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

      {turn.status === "done" &&
        (turn.analysis ? (
          <AnalysisView
            analysis={turn.analysis}
            answer={turn.answer ?? ""}
            population={population}
            busy={busy}
            onAnalyze={onAnalyze}
          />
        ) : (
          <div className="prose">
            <AnswerText text={turn.answer ?? ""} />
          </div>
        ))}
    </article>
  )
})
