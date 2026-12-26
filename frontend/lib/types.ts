// Lo que devuelve la API (api.py). Si cambia allá, cambia acá.

export type Condition = {
  column: string
  low: number | null
  high: number | null
  equals: string | null
}

export type Result = {
  pl_name: string
  hostname?: string | null
  discoverymethod?: string | null
  disc_year?: number | null
  // percentil de rareza entre comparables, 0 a 1; null en una exploración si
  // al planeta le faltan medidas para compararlo con el resto
  anomaly_score: number | null
  compared_on?: "completo" | "sin_masa" | "sin_radio" | null
  anomaly_type: string
  tags?: string[]
  mass_source?: string | null
  mass_rel_err?: number | null
  quality_status: string
  quality_flag: string
  pl_tsm: number | null
  pl_esm?: number | null
  jwst_obs: number
  st_rad?: number | null // radio de la estrella (R☉): escala del tránsito
  st_teff?: number | null // temperatura de la estrella (K): color del disco
  [column: string]: string | string[] | number | null | undefined
}

export type Recommendation = {
  pl_name: string
  pl_tsm: number
  tsm_percentile: number
  quality_status: string
  mass_ready: boolean // masa medida con error < 50% (Batalha et al. 2019)
  mass_rel_err?: number | null
}

export type Analysis = {
  status: "scored" | "insufficient"
  filters: Condition[]
  subset_size: number | null
  relaxed: string[]
  results: Result[]
  suspects: Result[]
  suspects_total?: number // todos los apartados; suspects trae los más raros
  recommendations: Recommendation[]
  comparable?: Record<string, number>
}

// Una búsqueda en el catálogo ("los más fríos"): filtros, orden y la lista.
// Las filas tienen la forma de un resultado, con la rareza frente al catálogo.
export type Exploration = {
  filters: Condition[]
  sort_by: string | null
  descending: boolean
  total: number
  rows: Result[]
}

export type ChatResponse = {
  answer: string
  trace: string[]
  thread_id: string
  intent: string | null
  analysis: Analysis | null
  exploration?: Exploration | null
}

export type Population = {
  catalog: { downloaded_utc: string | null; rows: number | null }
  pl_name: string[]
  discoverymethod: string[]
  columns: Record<string, (number | null)[]>
  rarity?: (number | null)[] // percentil en el catálogo entero; null = dato dudoso
  suspect?: boolean[] // confirmación discutida o incertidumbre enorme
  jwst?: boolean[] // ya tiene observaciones del JWST aprobadas
}

export type Turn = {
  id: string
  question: string
  filters?: Condition[] // si está, el turno son filtros editados (sin LLM)
  status: "loading" | "done" | "error"
  answer?: string
  intent?: string | null
  analysis?: Analysis | null
  exploration?: Exploration | null
  error?: string
}
