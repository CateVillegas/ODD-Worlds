// Un turno = una pregunta con su propio estado (cargando, respondida, falló).
// Reintentar vuelve a "cargando" solo el turno que falló.
export function retryTurn(turns, id) {
  const turn = turns.find((t) => t.id === id)
  if (!turn || turn.status !== "error") return null
  // Un turno de filtros editados se reintenta con sus filtros, no con el texto.
  const fresh = { id: turn.id, question: turn.question, filters: turn.filters, status: "loading" }
  if (fresh.filters === undefined) delete fresh.filters
  return {
    question: turn.question,
    turn: fresh,
    turns: turns.map((t) => (t.id === id ? fresh : t)),
  }
}
