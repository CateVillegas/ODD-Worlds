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
  anomaly_score: number
  anomaly_type: string
  quality_status: string
  quality_flag: string
  pl_tsm: number | null
  pl_esm?: number | null
  jwst_obs: number
  [column: string]: string | number | null | undefined
}

export type Recommendation = {
  pl_name: string
  pl_tsm: number
  tsm_percentile: number
  quality_status: string
}

export type Analysis = {
  status: "scored" | "insufficient"
  filters: Condition[]
  subset_size: number | null
  relaxed: string[]
  results: Result[]
  suspects: Result[]
  recommendations: Recommendation[]
}

export type ChatResponse = {
  answer: string
  trace: string[]
  thread_id: string
  intent: string | null
  analysis: Analysis | null
}

export type Population = {
  catalog: { downloaded_utc: string | null; rows: number | null }
  pl_name: string[]
  discoverymethod: string[]
  columns: Record<string, (number | null)[]>
}

export type Turn = {
  id: string
  question: string
  status: "loading" | "done" | "error"
  answer?: string
  intent?: string | null
  analysis?: Analysis | null
  error?: string
}
