// Lógica pura de presentación: sin React, para poder testearla con el
// runner nativo de Node (pnpm test) sin levantar el navegador.

// Variables del modelo. "log" dice cómo las ve el modelo, y por lo tanto
// cómo se grafican: en escala logarítmica, la cola larga no aplasta al resto.
export const VARS = {
  pl_orbper: { label: "Período", unit: "d", up: "largo", down: "corto", log: true },
  pl_rade: { label: "Radio", unit: "R⊕", up: "grande", down: "chico", log: true },
  pl_bmasse: { label: "Masa", unit: "M⊕", up: "alta", down: "baja", log: true },
  pl_dens: { label: "Densidad", unit: "g/cm³", up: "alta", down: "baja", log: true },
  pl_eqt: { label: "Temperatura", unit: "K", up: "alta", down: "baja", log: false },
}

// Lo que el usuario puede filtrar (debe coincidir con odd_worlds/catalog/filters.py).
const FILTERABLE = {
  ...VARS,
  pl_orbeccen: { label: "Excentricidad", unit: "" },
  st_teff: { label: "Temperatura de la estrella", unit: "K" },
}

const METHODS = {
  Transit: "tránsito",
  "Radial Velocity": "velocidad radial",
  Microlensing: "microlente",
  Imaging: "imagen directa",
  "Transit Timing Variations": "variaciones en el tiempo de tránsito",
  "Eclipse Timing Variations": "variaciones en el tiempo de eclipse",
  "Orbital Brightness Modulation": "modulación de brillo orbital",
  "Pulsar Timing": "cronometraje de púlsar",
  Astrometry: "astrometría",
  "Pulsation Timing Variations": "variaciones de pulsación",
  "Disk Kinematics": "cinemática de disco",
}
export const methodLabel = (m) => METHODS[m] ?? m

// Cuatro estados de calidad (odd_worlds/catalog/anomaly.py: flag_quality).
// La forma del marcador cambia con el estado, así no depende solo del color.
export const QUALITY = {
  ok: { label: "medido", tone: "ok" },
  "valor calculado": { label: "masa o radio calculado", tone: "calc" },
  "sin error reportado": { label: "sin error reportado", tone: "noerr" },
  sospechoso: { label: "dato dudoso", tone: "bad" },
}

const formatters = new Map()
export function fmt(v, digits = 1) {
  if (v == null || Number.isNaN(v)) return "—"
  if (!formatters.has(digits)) {
    formatters.set(
      digits,
      new Intl.NumberFormat("es-AR", { minimumFractionDigits: digits, maximumFractionDigits: digits }),
    )
  }
  return formatters.get(digits).format(v)
}

// Cifras según el tamaño: 0,04 M⊕ y 938 K se leen bien con distinta precisión.
export const fmtAuto = (v) => (v == null ? "—" : fmt(v, Math.abs(v) < 1 ? 2 : Math.abs(v) < 100 ? 1 : 0))

export function describeCondition(c) {
  if (c.column === "discoverymethod") return `Descubiertos por ${methodLabel(c.equals)}`
  const meta = FILTERABLE[c.column] ?? { label: c.column, unit: "" }
  const u = meta.unit ? ` ${meta.unit}` : ""
  if (c.low != null && c.high != null) return `${meta.label} entre ${fmtAuto(c.low)} y ${fmtAuto(c.high)}${u}`
  if (c.low != null) return `${meta.label} ≥ ${fmtAuto(c.low)}${u}`
  return `${meta.label} ≤ ${fmtAuto(c.high)}${u}`
}

// Las n variables que más alejan al planeta de la mediana, por magnitud.
/** @returns {{ v: keyof typeof VARS, z: number }[]} */
export function drivers(row, n = 2) {
  return /** @type {(keyof typeof VARS)[]} */ (Object.keys(VARS))
    .filter((v) => row[`z_${v}`] != null)
    .map((v) => ({ v, z: row[`z_${v}`] }))
    .sort((a, b) => Math.abs(b.z) - Math.abs(a.z))
    .slice(0, n)
}

// Qué planetas de la población entran en la pregunta. Replica apply_filters
// del backend: un vacío no cumple ninguna condición.
export function maskFromConditions(pop, conditions) {
  return pop.pl_name.map((_, i) =>
    conditions.every((c) => {
      if (c.column === "discoverymethod") return pop.discoverymethod?.[i] === c.equals
      const v = pop.columns[c.column]?.[i]
      if (v == null) return false
      return (c.low == null || v >= c.low) && (c.high == null || v <= c.high)
    }),
  )
}

const csvCell = (v) => {
  if (v == null) return ""
  const s = String(v)
  return /[",\n]/.test(s) ? `"${s.replaceAll('"', '""')}"` : s
}

// La lista que el usuario se lleva a su propuesta. Números crudos (punto
// decimal) para que la abra cualquier planilla o pandas.
export function toCSV(analysis) {
  const recs = new Set(analysis.recommendations.map((r) => r.pl_name))
  const vars = Object.keys(VARS)
  const header = [
    "rango", "planeta", "rareza", "variables_principales", "calidad", "nota_calidad", "recomendado",
    "tsm", "observaciones_jwst", ...vars, ...vars.map((v) => `z_${v}`),
  ]
  const rows = analysis.results.map((r, i) => [
    i + 1, r.pl_name, r.anomaly_score,
    drivers(r).map((d) => `${d.v} ${d.z > 0 ? "+" : ""}${d.z.toFixed(1)}`).join("; "),
    r.quality_status, r.quality_flag, recs.has(r.pl_name) ? "si" : "no",
    r.pl_tsm, r.jwst_obs, ...vars.map((v) => r[v]), ...vars.map((v) => r[`z_${v}`]),
  ])
  return [header, ...rows].map((row) => row.map(csvCell).join(",")).join("\n") + "\n"
}
