// El prompt de "explicar" termina con dos preguntas que el sistema sí puede
// analizar. En la interfaz son botones: leer una sugerencia y probarla tiene
// que ser un clic, no copiar y pegar.
// Solo cuentan los ítems de lista del final que son preguntas: una pregunta
// suelta ("¿Qué te gustaría saber?") le habla al usuario, no es algo para correr.

const MAX = 3

export function splitSuggestions(text) {
  const lines = text.split("\n")
  const found = []
  let cut = lines.length
  for (let i = lines.length - 1; i >= 0; i--) {
    const line = lines[i].trim()
    if (!line) continue
    const item = line.match(/^(?:[-*•]|\d+[.)])\s+(.*)$/)
    const q = item ? item[1].replace(/\*\*/g, "").trim() : null
    if (!q || !q.startsWith("¿") || !q.endsWith("?")) break
    found.unshift(q)
    cut = i
  }
  if (!found.length) return { body: text, suggestions: [] }
  // La línea que las presenta ("Podés probar:") se va con ellas: la interfaz
  // les pone su propio título y, sola en el texto, quedaría colgada.
  const rest = lines.slice(0, cut)
  while (rest.length && !rest[rest.length - 1].trim()) rest.pop()
  if (rest.length && rest[rest.length - 1].trim().endsWith(":")) rest.pop()
  return { body: rest.join("\n").trimEnd(), suggestions: found.slice(0, MAX) }
}
