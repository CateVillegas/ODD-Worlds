import { test } from "node:test"
import assert from "node:assert/strict"
import { describeCondition, drivers, fmt, maskFromConditions, toCSV } from "./format.mjs"

test("los números van en formato argentino", () => {
  assert.equal(fmt(1125, 0), "1.125")
  assert.equal(fmt(1.6, 1), "1,6")
  assert.equal(fmt(null), "—")
})

test("los filtros se muestran en castellano y con unidades", () => {
  assert.equal(describeCondition({ column: "pl_rade", low: null, high: 1.6, equals: null }), "Radio ≤ 1,6 R⊕")
  assert.equal(
    describeCondition({ column: "pl_eqt", low: 200, high: 400, equals: null }),
    "Temperatura entre 200 y 400 K",
  )
  assert.equal(
    describeCondition({ column: "discoverymethod", low: null, high: null, equals: "Radial Velocity" }),
    "Descubiertos por velocidad radial",
  )
})

test("las variables que más empujan se eligen por magnitud y conservan el signo", () => {
  const row = { z_pl_orbper: 1, z_pl_rade: -5.3, z_pl_bmasse: -9, z_pl_dens: 2, z_pl_eqt: 0 }
  const d = drivers(row, 2)
  assert.deepEqual(d.map((x) => x.v), ["pl_bmasse", "pl_rade"])
  assert.equal(d[0].z, -9)
})

test("la máscara de la pregunta aplica intervalos e igualdades, y deja afuera los vacíos", () => {
  const pop = {
    pl_name: ["a", "b", "c", "d"],
    discoverymethod: ["Transit", "Transit", "Radial Velocity", "Transit"],
    columns: { pl_rade: [1, 2, 1, null] },
  }
  const mask = maskFromConditions(pop, [
    { column: "pl_rade", low: null, high: 1.6, equals: null },
    { column: "discoverymethod", low: null, high: null, equals: "Transit" },
  ])
  assert.deepEqual(mask, [true, false, false, false])
})

test("el CSV escapa comas y comillas y marca los recomendados", () => {
  const analysis = {
    results: [
      { pl_name: 'X "b", c', anomaly_score: 0.5, anomaly_type: "pl_dens", quality_status: "ok", quality_flag: "",
        pl_tsm: 10, jwst_obs: 0, z_pl_dens: 4, pl_orbper: 1, pl_rade: 1, pl_bmasse: 1, pl_dens: 5, pl_eqt: 900 },
    ],
    recommendations: [{ pl_name: 'X "b", c' }],
  }
  const [header, row] = toCSV(analysis).trim().split("\n")
  assert.ok(header.startsWith("rango,planeta,rareza_percentil"))
  assert.ok(row.startsWith('1,"X ""b"", c",0.5'))
  assert.ok(row.includes(",si,"))
})

test("los números se escriben como en Argentina o como en inglés", async () => {
  const { parseNum } = await import("./format.mjs")
  assert.equal(parseNum("1,5"), 1.5)
  assert.equal(parseNum(" 2000 "), 2000)
  assert.equal(parseNum("1.5"), 1.5)
  assert.equal(parseNum(""), null)
  assert.ok(Number.isNaN(parseNum("mucho")))
})

test("una condición editada tiene que poder aplicarse", async () => {
  const { conditionError } = await import("./format.mjs")
  const c = (o) => ({ column: "pl_rade", low: null, high: null, equals: null, ...o })
  assert.equal(conditionError(c({ high: 1.6 })), null)
  assert.match(conditionError(c({})), /límite/)
  assert.match(conditionError(c({ low: 3, high: 1 })), /menor/)
  assert.match(conditionError(c({ low: NaN })), /número/)
  assert.equal(conditionError({ column: "discoverymethod", low: null, high: null, equals: "Transit" }), null)
})

test("el CSV dice en qué se comparó cada planeta y si está listo para proponer", () => {
  const analysis = {
    results: [{ pl_name: "Y b", anomaly_score: 0.99, compared_on: "sin_masa", tags: ["período ultracorto (< 1 día)"],
                quality_status: "valor calculado", quality_flag: "", pl_tsm: 10, jwst_obs: 0 }],
    recommendations: [{ pl_name: "Y b", mass_ready: false }],
  }
  const [header, row] = toCSV(analysis).trim().split("\n")
  assert.ok(header.includes("comparado_en") && header.includes("etiquetas") && header.includes("masa_lista"))
  assert.ok(row.includes("sin masa medida") && row.includes("período ultracorto"))
  assert.ok(row.includes(",no,"))
})

test("una búsqueda se describe en castellano: el orden y cada valor con su unidad", async () => {
  const { orderText, fmtCol, FILTERABLE } = await import("./format.mjs")
  assert.equal(orderText({ sort_by: "pl_eqt", descending: false }), "temperatura, de menor a mayor")
  assert.equal(orderText({ sort_by: null, descending: true }), "sin orden")
  // Las siglas no se pasan a minúscula: "TSM", no "tsm".
  assert.equal(orderText({ sort_by: "pl_tsm", descending: true }), "TSM, de mayor a menor")
  // El año no lleva separador de miles: 2017, no 2.017.
  assert.equal(fmtCol("disc_year", 2017), "2017")
  assert.equal(fmtCol("pl_eqt", 40.4), "40 K")
  assert.equal(fmtCol("pl_tsm", null), "—")
  // Lo que se puede filtrar y ordenar coincide con el backend (filters.NUMERIC).
  for (const c of ["pl_tsm", "pl_esm", "sy_kmag", "disc_year"]) assert.ok(FILTERABLE[c], c)
})
