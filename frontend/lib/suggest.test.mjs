import { test } from "node:test"
import assert from "node:assert/strict"
import { splitSuggestions } from "./suggest.mjs"

test("las preguntas del final se separan para volverlas botones", () => {
  const text = "Un júpiter caliente es un gigante pegado a su estrella.\n\nPodés probar:\n- ¿Qué gigantes calientes son raros?\n- ¿Cuáles se pueden observar?"
  const { body, suggestions } = splitSuggestions(text)
  assert.deepEqual(suggestions, ["¿Qué gigantes calientes son raros?", "¿Cuáles se pueden observar?"])
  // "Podés probar:" presenta las sugerencias; sin ellas en el texto queda colgado.
  assert.equal(body, "Un júpiter caliente es un gigante pegado a su estrella.")
})

test("acepta listas numeradas y negritas", () => {
  const { suggestions } = splitSuggestions("Texto.\n1. **¿Qué rocosos son raros?**\n2. ¿Y los gigantes?")
  assert.deepEqual(suggestions, ["¿Qué rocosos son raros?", "¿Y los gigantes?"])
})

test("una pregunta retórica en medio del texto no se toca", () => {
  const text = "¿Por qué importa? Porque el tiempo de telescopio es poco.\n\nEso es todo."
  assert.deepEqual(splitSuggestions(text), { body: text, suggestions: [] })
})

test("como mucho tres sugerencias", () => {
  const text = "Hola.\n- ¿Uno?\n- ¿Dos?\n- ¿Tres?\n- ¿Cuatro?"
  assert.equal(splitSuggestions(text).suggestions.length, 3)
})
