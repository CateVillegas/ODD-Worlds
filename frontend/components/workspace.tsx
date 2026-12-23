"use client"

import { useCallback, useEffect, useRef, useState } from "react"
import type { ChatResponse, Condition, Population, Turn } from "@/lib/types"
import { describeCondition, fmt } from "@/lib/format.mjs"
import { retryTurn } from "@/lib/turns.mjs"
import { Intro } from "@/components/intro"
import { TurnView } from "@/components/turn-view"
import { AskBar } from "@/components/ask-bar"

// Una sesión es una lista de turnos (pregunta + lo que devolvió el sistema),
// como un cuaderno de observación: se agrega hacia abajo y lo anterior queda.
// El thread_id une los turnos en el backend para las preguntas de seguimiento.
export function Workspace() {
  const [turns, setTurns] = useState<Turn[]>([])
  const [threadId, setThreadId] = useState("")
  const [population, setPopulation] = useState<Population | null>(null)
  const lastTurnRef = useRef<HTMLElement | null>(null)
  const busy = turns.some((t) => t.status === "loading")
  const hasAnalysis = turns.some((t) => t.analysis?.status === "scored")

  // La población se pide una vez: alimenta los gráficos y la fecha del catálogo.
  useEffect(() => {
    fetch("/api/population")
      .then((r) => (r.ok ? r.json() : null))
      .then((p) => p && setPopulation(p))
      .catch(() => {})
  }, [])

  // Una pregunta va a /chat (el modelo la interpreta); filtros editados van
  // a /analyze (mismo análisis, sin modelo). Los dos comparten el thread,
  // así un seguimiento habla del último análisis, venga de donde venga.
  const run = useCallback(
    async (id: string, turn: Pick<Turn, "question" | "filters">) => {
      try {
        const res = turn.filters
          ? await fetch("/api/analyze", {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ filters: turn.filters, thread_id: threadId }),
            })
          : await fetch("/api/chat", {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ message: turn.question, thread_id: threadId }),
            })
        if (!res.ok) {
          const msg =
            res.status === 503
              ? "No hay conexión con el servidor de análisis. ¿Está corriendo `python api.py`?"
              : res.status === 422
                ? "Alguno de los filtros no se puede aplicar."
                : "El servidor falló procesando la pregunta."
          throw new Error(msg)
        }
        const data: ChatResponse = await res.json()
        setThreadId(data.thread_id)
        setTurns((prev) =>
          prev.map((t) =>
            t.id === id
              ? { ...t, status: "done", answer: data.answer, intent: data.intent, analysis: data.analysis }
              : t,
          ),
        )
      } catch (e) {
        const error = e instanceof Error ? e.message : "Error desconocido"
        setTurns((prev) => prev.map((t) => (t.id === id ? { ...t, status: "error", error } : t)))
      }
    },
    [threadId],
  )

  function ask(question: string) {
    const q = question.trim()
    if (!q || busy) return
    const id = crypto.randomUUID()
    setTurns((prev) => [...prev, { id, question: q, status: "loading" }])
    run(id, { question: q })
  }

  function analyze(filters: Condition[]) {
    if (busy) return
    const id = crypto.randomUUID()
    const question = filters.length
      ? "Filtros: " + filters.map((c) => describeCondition(c)).join(" · ")
      : "Todo el catálogo"
    setTurns((prev) => [...prev, { id, question, filters, status: "loading" }])
    run(id, { question, filters })
  }

  function retry(id: string) {
    const next = retryTurn(turns, id)
    if (!next) return
    setTurns(next.turns)
    run(id, next.turn)
  }

  function reset() {
    setTurns([])
    setThreadId("")
    window.scrollTo({ top: 0 })
  }

  // ?q=... hace esa pregunta al entrar; ?f=[...] corre esos filtros (JSON),
  // sin modelo: un link a un análisis se puede compartir y da siempre lo
  // mismo. La guarda evita la doble ejecución de efectos en desarrollo.
  const askedFromUrl = useRef(false)
  useEffect(() => {
    if (askedFromUrl.current) return
    const params = new URLSearchParams(window.location.search)
    const q = params.get("q")
    const f = params.get("f")
    if (f) {
      askedFromUrl.current = true
      try {
        const filters = JSON.parse(f)
        if (Array.isArray(filters)) analyze(filters)
      } catch {}
    } else if (q) {
      askedFromUrl.current = true
      ask(q)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  // Al agregar un turno, llevarlo a la vista desde su pregunta.
  useEffect(() => {
    lastTurnRef.current?.scrollIntoView({ behavior: "smooth", block: "start" })
  }, [turns.length])

  const complete = population?.pl_name.length
  return (
    <>
      <div className="page">
        <header className="brand">
          <div className="wordmark">
            <span className="mark" aria-hidden="true" />
            Odd Worlds
          </div>
          <p className="tagline">Exoplanetas raros, observables y que nadie pidió mirar todavía</p>
          <div className="brand-end">
            <span className="stamp">
              NASA Exoplanet Archive
              {population?.catalog.downloaded_utc && ` · ${population.catalog.downloaded_utc.slice(0, 10)}`}
              {complete != null && ` · ${fmt(complete, 0)} planetas`}
            </span>
            {turns.length > 0 && (
              <button className="btn" onClick={reset} disabled={busy}>
                Nueva sesión
              </button>
            )}
          </div>
        </header>

        <main>
          {turns.length === 0 ? (
            <Intro complete={complete} onAsk={ask} onAnalyze={analyze} />
          ) : (
            turns.map((t, i) => (
              <TurnView
                key={t.id}
                ref={i === turns.length - 1 ? lastTurnRef : undefined}
                turn={t}
                population={population}
                busy={busy}
                onRetry={() => retry(t.id)}
                onAsk={ask}
                onAnalyze={analyze}
              />
            ))
          )}
        </main>
      </div>
      <AskBar busy={busy} hasAnalysis={hasAnalysis} empty={turns.length === 0} onAsk={ask} />
    </>
  )
}
