"use client"

import { useState } from "react"

// El tope coincide con MAX_MESSAGE_CHARS de api.py.
const MAX = 2000

// Un solo buscador con dos lugares: grande en la portada (es la acción
// principal, tiene que ser lo primero que se ve) y fijo arriba de los
// resultados, donde se sigue preguntando sin bajar hasta el final.
export function SearchBox({
  big,
  busy,
  placeholder,
  onAsk,
  autoFocus,
}: {
  big?: boolean
  busy: boolean
  placeholder: string
  onAsk: (q: string) => void
  autoFocus?: boolean
}) {
  const [value, setValue] = useState("")

  function submit(e: React.FormEvent) {
    e.preventDefault()
    if (!value.trim() || busy) return
    onAsk(value)
    setValue("")
  }

  return (
    <form className={big ? "search big" : "search"} onSubmit={submit} role="search">
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
        <circle cx="11" cy="11" r="7" />
        <path d="m20 20-3.5-3.5" />
      </svg>
      <label htmlFor={big ? "ask-big" : "ask"} className="sr-only">
        Pregunta
      </label>
      <input
        id={big ? "ask-big" : "ask"}
        value={value}
        maxLength={MAX}
        autoComplete="off"
        autoFocus={autoFocus}
        placeholder={placeholder}
        onChange={(e) => setValue(e.target.value)}
      />
      {value.length > MAX * 0.8 && <span className="stamp">{value.length}/{MAX}</span>}
      <button className="btn btn-solid" disabled={busy || !value.trim()}>
        {busy ? "Buscando…" : "Buscar"}
      </button>
    </form>
  )
}
