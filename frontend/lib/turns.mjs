// Un turno = una pregunta con su propio estado (cargando, respondida, falló).
// Reintentar vuelve a "cargando" solo el turno que falló.
export function retryTurn(turns, id) {
  const turn = turns.find((t) => t.id === id)
  if (!turn || turn.status !== "error") return null
  return {
    question: turn.question,
    turns: turns.map((t) => (t.id === id ? { id: t.id, question: t.question, status: "loading" } : t)),
  }
}
