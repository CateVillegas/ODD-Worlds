import { test } from "node:test"
import assert from "node:assert/strict"
import { retryTurn } from "./turns.mjs"

// Antes, "Reintentar" recortaba la conversación desde el último mensaje del
// asistente y borraba la respuesta válida del turno anterior. Con turnos,
// reintentar toca solo el turno que falló.
test("reintentar deja intactos los turnos anteriores", () => {
  const turns = [
    { id: "1", question: "rocosos raros", status: "done", answer: "informe" },
    { id: "2", question: "¿y el primero?", status: "error", error: "500" },
  ]
  const { turns: next, question } = retryTurn(turns, "2")
  assert.equal(question, "¿y el primero?")
  assert.deepEqual(next[0], turns[0])
  assert.equal(next[1].status, "loading")
  assert.equal(next[1].error, undefined)
})

test("no se reintenta un turno que no falló", () => {
  const turns = [{ id: "1", question: "x", status: "done", answer: "y" }]
  assert.equal(retryTurn(turns, "1"), null)
})

test("reintentar un análisis con filtros editados conserva los filtros", () => {
  const filters = [{ column: "pl_rade", low: 2, high: null, equals: null }]
  const turns = [{ id: "1", question: "Filtros: radio ≥ 2", filters, status: "error", error: "500" }]
  const { turns: next, turn } = retryTurn(turns, "1")
  assert.deepEqual(next[0].filters, filters)
  assert.deepEqual(turn.filters, filters)
})
