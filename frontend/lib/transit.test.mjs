import { test } from "node:test"
import assert from "node:assert/strict"
import { blockedFraction, radiusRatio } from "./transit.mjs"

// El dibujo del tránsito es ilustrativo, pero la curva de luz no: cuánta luz
// tapa el planeta es geometría (dos círculos que se superponen) y se testea.

test("con el planeta entero delante de la estrella tapa k² de la luz", () => {
  assert.ok(Math.abs(blockedFraction(0.1, 0) - 0.01) < 1e-12)
  assert.ok(Math.abs(blockedFraction(0.1, 0.5) - 0.01) < 1e-12)
})

test("fuera del disco no tapa nada, y a medio entrar tapa entre 0 y k²", () => {
  assert.equal(blockedFraction(0.1, 1.2), 0)
  const mid = blockedFraction(0.1, 1.0)
  assert.ok(mid > 0 && mid < 0.01)
})

test("el cociente de radios usa radios terrestres para el planeta y solares para la estrella", () => {
  // La Tierra frente al Sol: ~1/109.
  assert.ok(Math.abs(radiusRatio(1, 1) - 1 / 109.08) < 1e-9)
  assert.equal(radiusRatio(1, null), null)
})
