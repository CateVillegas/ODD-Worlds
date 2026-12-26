// Geometría del tránsito, sin dibujo: la usa components/transit.tsx.

// Radios terrestres por radio solar (IAU: R☉ = 695.700 km, R⊕ = 6.378,1 km).
export const EARTH_PER_SUN = 109.08

// Radio del planeta sobre radio de la estrella. El catálogo da el planeta
// en radios terrestres (pl_rade) y la estrella en solares (st_rad).
export function radiusRatio(plRade, stRad) {
  if (plRade == null || stRad == null || stRad <= 0) return null
  return plRade / (stRad * EARTH_PER_SUN)
}

// Fracción de la luz de la estrella que tapa el planeta. Estrella de radio
// 1 con brillo uniforme (sin oscurecimiento al limbo), planeta de radio k,
// centros a distancia d. Es el área de intersección de dos círculos sobre π.
export function blockedFraction(k, d) {
  d = Math.abs(d)
  if (d >= 1 + k) return 0
  if (d <= 1 - k) return k * k
  const k2 = k * k
  const a = k2 * Math.acos((d * d + k2 - 1) / (2 * d * k))
  const b = Math.acos((d * d + 1 - k2) / (2 * d))
  const c = 0.5 * Math.sqrt(Math.max(0, (-d + k + 1) * (d + k - 1) * (d - k + 1) * (d + k + 1)))
  return (a + b - c) / Math.PI
}
