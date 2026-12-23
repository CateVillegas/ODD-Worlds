"use client"

import { useState } from "react"
import type { Condition } from "@/lib/types"
import { FILTERABLE, METHODS, conditionError, parseNum } from "@/lib/format.mjs"

// Lo que el modelo de lenguaje entendió es un punto de partida, no una caja
// negra: si interpretó mal "rocoso" o el límite no es el que querías, se
// corrige acá y se vuelve a analizar sin pasar por el modelo.

type Draft = { column: string; low: string; high: string; equals: string }

const COLUMNS: [string, string][] = [
  ...Object.entries(FILTERABLE).map(([k, v]) => [k, v.unit ? `${v.label} (${v.unit})` : v.label] as [string, string]),
  ["discoverymethod", "Método de descubrimiento"],
]

const toDraft = (c: Condition): Draft => ({
  column: c.column,
  low: c.low == null ? "" : String(c.low).replace(".", ","),
  high: c.high == null ? "" : String(c.high).replace(".", ","),
  equals: c.equals ?? "",
})

const toCondition = (d: Draft): Condition =>
  d.column === "discoverymethod"
    ? { column: d.column, low: null, high: null, equals: d.equals || null }
    : { column: d.column, low: parseNum(d.low), high: parseNum(d.high), equals: null }

export function FilterEditor({
  initial,
  busy,
  onApply,
  onCancel,
}: {
  initial: Condition[]
  busy: boolean
  onApply: (filters: Condition[]) => void
  onCancel: () => void
}) {
  const [rows, setRows] = useState<Draft[]>(initial.map(toDraft))
  const conditions = rows.map(toCondition)
  const errors = conditions.map(conditionError)
  const invalid = errors.some(Boolean)

  const set = (i: number, patch: Partial<Draft>) => setRows((r) => r.map((d, j) => (j === i ? { ...d, ...patch } : d)))

  return (
    <form
      className="fedit"
      onSubmit={(e) => {
        e.preventDefault()
        if (!invalid && !busy) onApply(conditions)
      }}
    >
      <p className="eyebrow">Filtros</p>
      {rows.length === 0 && <p className="muted">Sin condiciones: se analiza todo el catálogo.</p>}
      {rows.map((d, i) => (
        <div className="frow" key={i}>
          <select
            aria-label="Variable"
            value={d.column}
            onChange={(e) => set(i, { column: e.target.value, low: "", high: "", equals: "" })}
          >
            {COLUMNS.map(([k, label]) => (
              <option key={k} value={k}>
                {label}
              </option>
            ))}
          </select>
          {d.column === "discoverymethod" ? (
            <select aria-label="Método" value={d.equals} onChange={(e) => set(i, { equals: e.target.value })}>
              <option value="">elegí…</option>
              {Object.entries(METHODS).map(([k, label]) => (
                <option key={k} value={k}>
                  {label}
                </option>
              ))}
            </select>
          ) : (
            <>
              <input aria-label="Mínimo" inputMode="decimal" placeholder="mín." value={d.low} onChange={(e) => set(i, { low: e.target.value })} />
              <span className="muted">a</span>
              <input aria-label="Máximo" inputMode="decimal" placeholder="máx." value={d.high} onChange={(e) => set(i, { high: e.target.value })} />
            </>
          )}
          <button type="button" className="linklike" aria-label="Quitar condición" onClick={() => setRows((r) => r.filter((_, j) => j !== i))}>
            quitar
          </button>
          {errors[i] && (
            <span className="ferr" role="alert">
              {errors[i]}
            </span>
          )}
        </div>
      ))}
      <div className="factions">
        <button
          type="button"
          className="btn"
          onClick={() => setRows((r) => [...r, { column: "pl_rade", low: "", high: "", equals: "" }])}
          disabled={rows.length >= 12}
        >
          + condición
        </button>
        <span className="grow" />
        <button type="button" className="linklike" onClick={onCancel}>
          cancelar
        </button>
        <button type="submit" className="btn btn-solid" disabled={invalid || busy}>
          Analizar con estos filtros
        </button>
      </div>
      <p className="fnote">Corre el mismo análisis sin pasar por el modelo de lenguaje.</p>
    </form>
  )
}
