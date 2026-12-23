// node --test lib/   (runner nativo de Node: sin dependencias nuevas)
import { test } from "node:test"
import assert from "node:assert/strict"
import { retryFrom } from "./chat-retry.mjs"

const m = (id, role, content) => ({ id, role, content })

test("reintentar conserva las respuestas anteriores y reenvía la última pregunta", () => {
  const msgs = [m("1", "user", "hola"), m("2", "assistant", "¡hola!"), m("3", "user", "buscame raros")]
  const r = retryFrom(msgs)
  assert.deepEqual(r.history, msgs.slice(0, 2)) // la respuesta "¡hola!" sigue ahí
  assert.equal(r.text, "buscame raros")
})

test("sin mensajes del usuario no hay nada que reintentar", () => {
  assert.equal(retryFrom([]), null)
})
