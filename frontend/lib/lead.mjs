// Corta la lectura redactada en una entrada corta y el resto.
//
// Por qué: el informe del modelo llega como un bloque de 4 a 6 oraciones y,
// para quien nunca usó la herramienta, un muro de texto arriba de la tabla
// abruma. Se muestran las dos primeras oraciones (qué se analizó y por qué son
// raros) y el resto queda a un clic. Es código y no un pedido al modelo
// porque así es determinista y se puede testear.

// Fin de oración: un signo de cierre seguido de espacio y de una mayúscula o
// un signo de apertura. Así no corta en "J125601.92" ni en "1.000 K".
const END = /(?<=[.!?])\s+(?=[A-ZÁÉÍÓÚÑ¿¡])/

export function splitLead(text, max = 2) {
  const t = (text ?? "").trim()
  if (!t) return { lead: "", rest: "" }
  // Nunca se cruza de párrafo: la entrada sale solo del primero.
  const [first, ...paras] = t.split(/\n\s*\n/)
  const sentences = first.trim().split(END)
  const lead = sentences.slice(0, max).join(" ")
  const restFirst = sentences.slice(max).join(" ")
  const rest = [restFirst, ...paras.map((p) => p.trim())].filter(Boolean).join("\n\n")
  return { lead, rest }
}
