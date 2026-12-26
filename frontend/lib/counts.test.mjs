import { test } from "node:test"
import assert from "node:assert/strict"
import { catalogCounts } from "./counts.mjs"

test("cuenta raros, dudosos y los raros que nadie pidió mirar", () => {
  const pop = {
    pl_name: ["a", "b", "c", "d"],
    rarity: [0.99, 0.985, 0.5, null],
    suspect: [false, false, false, true],
    jwst: [true, false, false, false],
  }
  assert.deepEqual(catalogCounts(pop), { n: 4, rare: 2, suspect: 1, seen: 1, target: 1 })
})

test("sin rareza (dato dudoso) no cuenta como raro", () => {
  const pop = { pl_name: ["a"], rarity: [null], suspect: [true], jwst: [true] }
  assert.equal(catalogCounts(pop).rare, 0)
  assert.equal(catalogCounts(pop).target, 0)
})

test("sin población no hay cifras", () => {
  assert.equal(catalogCounts(null), null)
})
