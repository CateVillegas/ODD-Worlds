import { test } from "node:test"
import assert from "node:assert/strict"
import { splitLead } from "./lead.mjs"

test("se queda con las dos primeras oraciones y guarda el resto", () => {
  const t = "Se analizaron 795 planetas. La rareza viene del período. KELT-1 b es denso.\n\nHay 3 para observar."
  const { lead, rest } = splitLead(t)
  assert.equal(lead, "Se analizaron 795 planetas. La rareza viene del período.")
  assert.equal(rest, "KELT-1 b es denso.\n\nHay 3 para observar.")
})

test("no corta en los puntos de un nombre ni de un número", () => {
  const t = "VHS J125601.92-125723.9 b tiene 1.000 K. Es raro. Fin."
  assert.equal(splitLead(t).lead, "VHS J125601.92-125723.9 b tiene 1.000 K. Es raro.")
})

test("un texto corto queda entero y sin resto", () => {
  assert.deepEqual(splitLead("Una sola oración."), { lead: "Una sola oración.", rest: "" })
  assert.deepEqual(splitLead(""), { lead: "", rest: "" })
})

test("si el primer párrafo es corto, el corte cae al final de ese párrafo", () => {
  const t = "Se analizaron 40 planetas.\n\nOtra cosa. Y otra."
  assert.deepEqual(splitLead(t), { lead: "Se analizaron 40 planetas.", rest: "Otra cosa. Y otra." })
})
