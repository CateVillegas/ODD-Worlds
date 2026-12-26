"use client"

import { useCallback, useEffect, useRef, useState } from "react"
import type { ChatResponse, Condition, Population, Turn } from "@/lib/types"
import { describeCondition } from "@/lib/format.mjs"
import { retryTurn } from "@/lib/turns.mjs"
import { TurnView } from "@/components/turn-view"
import { SearchBox } from "@/components/search-box"
import { Sidebar, type View } from "@/components/sidebar"
import { Hero } from "@/components/hero"
import { DataPage, GuidePage, IdeasPage } from "@/components/help-pages"
import { Sky } from "@/components/sky"
import { StoryPage } from "@/components/story"

// Una sesión es una lista de turnos (pregunta + lo que devolvió el sistema),
// como un cuaderno de observación: se agrega hacia abajo y lo anterior queda.
// El thread_id une los turnos en el backend para las preguntas de seguimiento.
export function Workspace() {
  const [turns, setTurns] = useState<Turn[]>([])
  const [threadId, setThreadId] = useState("")
  const [population, setPopulation] = useState<Population | null>(null)
  const [view, setView] = useState<View>("explorar")
  const lastTurnRef = useRef<HTMLElement | null>(null)
  const busy = turns.some((t) => t.status === "loading")
  const hasAnalysis = turns.some((t) => t.analysis?.status === "scored")
  const analyses = turns.filter((t) => t.analysis || t.filters).length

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
              ? { ...t, status: "done", answer: data.answer, intent: data.intent, analysis: data.analysis, exploration: data.exploration }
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
    setView("explorar")
    setTurns((prev) => [...prev, { id, question: q, status: "loading" }])
    run(id, { question: q })
  }

  function analyze(filters: Condition[]) {
    if (busy) return
    const id = crypto.randomUUID()
    const question = filters.length
      ? "Filtros: " + filters.map((c) => describeCondition(c)).join(" · ")
      : "Todo el catálogo"
    setView("explorar")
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
    setView("explorar")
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
    // ?v=historia abre esa sección: un link puede llevar directo al relato.
    const v = params.get("v")
    if (v === "historia" || v === "ideas" || v === "guia" || v === "datos") setView(v)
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

  function go(v: View) {
    setView(v)
    window.scrollTo({ top: 0 })
  }

  // Explorar es la herramienta: sin turnos, la portada con el buscador
  // grande; con turnos, el buscador queda fijo arriba de los resultados (abajo
  // pasaba desapercibido) y debajo se acumulan las respuestas.
  let body: React.ReactNode
  if (view === "historia") body = <StoryPage population={population} busy={busy} onView={go} onAsk={ask} />
  else if (view === "ideas") body = <IdeasPage busy={busy} canFollowUp={hasAnalysis || turns.some((t) => t.exploration)} onAsk={ask} />
  else if (view === "guia") body = <GuidePage />
  else if (view === "datos") body = <DataPage population={population} />
  else if (turns.length === 0) body = <Hero population={population} busy={busy} onAsk={ask} onAnalyze={analyze} onView={go} />
  else
    body = (
      <div className="session">
        {/* Cabecera de la sesión: el mismo cielo de la portada, tenue, para
            que seguir preguntando no se sienta como cambiar de sitio. */}
        <header className="session-head">
          <img src="/art/acantilados-carina.webp" alt="" />
          <div className="session-copy">
            <span className="eyebrow gold">Bitácora de observación</span>
            <h1>
              Tu <em>bitácora</em>
            </h1>
            <p className="session-meta">
              {turns.length} {turns.length === 1 ? "entrada" : "entradas"}
              {analyses > 0 && <> · {analyses} {analyses === 1 ? "análisis" : "análisis"} del catálogo</>}
            </p>
          </div>
          <p className="credit">Acantilados Cósmicos, nebulosa de Carina (foto del JWST) · NASA, ESA, CSA, STScI</p>
        </header>
        <div className="log">
          {turns.map((t, i) => (
            <TurnView
              key={t.id}
              ref={i === turns.length - 1 ? lastTurnRef : undefined}
              turn={t}
              index={i}
              population={population}
              busy={busy}
              onRetry={() => retry(t.id)}
              onAsk={ask}
              onAnalyze={analyze}
            />
          ))}
        </div>
        {/* El buscador va fijo abajo, como en cualquier conversación: se escribe
            donde termina lo último que se leyó. Las sugerencias van encima,
            pegadas al resultado del que hablan. */}
        <div className="composer">
          {hasAnalysis && !busy && (
            <div className="hints">
              <span className="muted">Sobre el último resultado:</span>
              <button className="linkgold" onClick={() => ask("¿Por qué el primero es raro?")}>
                ¿por qué el primero es raro?
              </button>
              <button className="linkgold" onClick={() => ask("¿Cuáles apartaste por dato dudoso y por qué?")}>
                ¿cuáles apartaste y por qué?
              </button>
            </div>
          )}
          <SearchBox
            busy={busy}
            placeholder={hasAnalysis ? "Preguntale a ORBIT sobre este resultado, o pedile otra cosa…" : "Preguntale a ORBIT…"}
            onAsk={ask}
          />
        </div>
      </div>
    )

  return (
    <>
      <Sky />
      <div className="shell">
        <Sidebar
          view={view}
          onView={go}
          population={population}
          canReset={turns.length > 0}
          busy={busy}
          onReset={reset}
        />
        <main className="content">{body}</main>
      </div>
    </>
  )
}
