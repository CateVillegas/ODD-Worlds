// Lógica pura de "Reintentar", separada del hook para poder testearla.
//
// Bug que corrige: antes se buscaba el ÚLTIMO mensaje del asistente y se
// recortaba desde ahí. Cuando la pregunta nueva falla, ese mensaje es la
// respuesta del turno ANTERIOR (que estaba bien), así que reintentar la
// borraba. Lo que falló es la última pregunta del usuario, que todavía no
// tiene respuesta: se saca del historial y se reenvía.

/**
 * @param {{id: string, role: "user" | "assistant", content: string}[]} messages
 * @returns {{history: typeof messages, text: string} | null}
 */
export function retryFrom(messages) {
  const idx = messages.findLastIndex((m) => m.role === "user")
  if (idx < 0) return null
  return { history: messages.slice(0, idx), text: messages[idx].content }
}
