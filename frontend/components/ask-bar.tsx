"use client"

import { useState } from "react"

// El tope coincide con MAX_MESSAGE_CHARS de api.py.
const MAX = 2000

export function AskBar({
  busy,
  hasAnalysis,
  empty,
  onAsk,
}: {
  busy: boolean
  hasAnalysis: boolean
  empty: boolean
  onAsk: (q: string) => void
}) {
  const [value, setValue] = useState("")

  function submit(e: React.FormEvent) {
    e.preventDefault()
    if (!value.trim() || busy) return
    onAsk(value)
    setValue("")
  }

  return (
    <div className="askbar">
      <div className="askbar-inner">
        <form onSubmit={submit}>
          <label htmlFor="ask" className="sr-only">
            Pregunta
          </label>
          <input
            id="ask"
            value={value}
            maxLength={MAX}
            autoComplete="off"
            placeholder={
              empty
                ? "Preguntá por un grupo de planetas, o por un concepto…"
                : hasAnalysis
                  ? "Otro análisis, o una pregunta sobre este resultado…"
                  : "Otra pregunta…"
            }
            onChange={(e) => setValue(e.target.value)}
          />
          <button className="btn btn-solid" disabled={busy || !value.trim()}>
            {busy ? "Trabajando…" : "Preguntar"}
          </button>
        </form>
        {hasAnalysis && !busy && (
          <div className="hints">
            <span>Sobre el último resultado:</span>
            <button className="linklike" onClick={() => onAsk("¿Por qué el primero es raro?")}>
              ¿por qué el primero es raro?
            </button>
            <button className="linklike" onClick={() => onAsk("¿Cuáles apartaste por dato dudoso y por qué?")}>
              ¿cuáles apartaste y por qué?
            </button>
            {value.length > MAX * 0.8 && <span className="count">{value.length}/{MAX}</span>}
          </div>
        )}
      </div>
    </div>
  )
}
