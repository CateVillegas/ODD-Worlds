// Cifras del catálogo para la portada y "La historia". Salen de lo que manda
// /population (la rareza del modelo, el dato dudoso y el JWST), nunca de
// números escritos a mano en la interfaz.

export const RARE = 0.98 // el 2% más raro del catálogo entero

export function catalogCounts(pop) {
  if (!pop) return null
  const n = pop.pl_name.length
  let rare = 0
  let suspect = 0
  let seen = 0
  for (let i = 0; i < n; i++) {
    const isRare = (pop.rarity?.[i] ?? 0) >= RARE
    if (pop.suspect?.[i]) suspect++
    if (isRare) {
      rare++
      if (pop.jwst?.[i]) seen++
    }
  }
  return { n, rare, suspect, seen, target: rare - seen }
}
