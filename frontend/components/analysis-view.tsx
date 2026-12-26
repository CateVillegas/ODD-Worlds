"use client"

import { useRef, useState } from "react"
import type { Analysis, Condition, Population, Result } from "@/lib/types"
import { QUALITY, VARS, describeCondition, drivers, fmt, methodLabel, toCSV } from "@/lib/format.mjs"
import { AnswerText } from "@/components/answer-text"
import { FilterEditor } from "@/components/filter-editor"
import { splitLead } from "@/lib/lead.mjs"
import { PlanetCard } from "@/components/planet-card"

// Con "valor calculado" se dice cuál: es lo que define en qué se comparó.
const CALC_LABEL: Record<string, string> = { sin_masa: "masa calculada", sin_radio: "radio calculado" }

export function QualityBadge({ status, title, lens }: { status: string; title?: string; lens?: string | null }) {
  const q = QUALITY[status as keyof typeof QUALITY] ?? { label: status, tone: "none" }
  const label = status === "valor calculado" && lens && CALC_LABEL[lens] ? CALC_LABEL[lens] : q.label
  return (
    <span className={`badge q-${q.tone}`} title={title || undefined}>
      {label}
    </span>
  )
}

// Percentil de rareza entre los planetas comparables: "99,6" = más raro que
// el 99,6% de los que se compararon en las mismas variables.
export const rarity = (score: number) => fmt(score * 100, 1)

function Drivers({ row }: { row: Result }) {
  if (row.anomaly_type === "combinación")
    return (
      <>
        <span className="drv" title="Ninguna variable sola es extrema: lo raro es la combinación">
          <b>combinación</b>
        </span>
      </>
    )
  return (
    <>
      {drivers(row).map((d) => (
        <span className="drv" key={d.v}>
          <b>{VARS[d.v].label}</b>
          <span className={`arrow ${d.z > 0 ? "" : "down"}`}>{d.z > 0 ? "↑" : "↓"}</span>
          {fmt(Math.abs(d.z), 1)}σ
        </span>
      ))}
    </>
  )
}

function Comparable({ counts }: { counts: Record<string, number> }) {
  const parts = [
    counts.completo ? `${fmt(counts.completo, 0)} con todo medido` : null,
    counts.sin_masa ? `${fmt(counts.sin_masa, 0)} sin masa medida` : null,
    counts.sin_radio ? `${fmt(counts.sin_radio, 0)} sin radio medido` : null,
  ].filter(Boolean)
  return parts.length ? <> Se compararon: {parts.join(" · ")}.</> : null
}

function download(analysis: Analysis) {
  const blob = new Blob([toCSV(analysis)], { type: "text/csv;charset=utf-8" })
  const url = URL.createObjectURL(blob)
  const a = document.createElement("a")
  a.href = url
  a.download = "odd-worlds-candidatos.csv"
  a.click()
  URL.revokeObjectURL(url)
}

export function AnalysisView({
  analysis,
  answer,
  population,
  busy,
  onAnalyze,
}: {
  analysis: Analysis
  answer: string
  population: Population | null
  busy: boolean
  onAnalyze: (filters: Condition[]) => void
}) {
  const [selected, setSelected] = useState(analysis.results[0]?.pl_name ?? null)
  const [editing, setEditing] = useState(false)
  const [fullText, setFullText] = useState(false)
  const cardRef = useRef<HTMLElement>(null)
  const recNames = new Set(analysis.recommendations.map((r) => r.pl_name))
  const total = population?.pl_name.length

  function select(name: string) {
    setSelected(name)
    // En celular la ficha queda debajo de la tabla: llevarla a la vista.
    if (window.matchMedia("(max-width: 960px)").matches)
      cardRef.current?.scrollIntoView({ behavior: "smooth", block: "start" })
  }

  const understood = editing ? (
    <FilterEditor
      initial={analysis.filters}
      busy={busy}
      onCancel={() => setEditing(false)}
      onApply={(f) => {
        setEditing(false)
        onAnalyze(f)
      }}
    />
  ) : (
    <div className="understood">
      <span className="eyebrow">Entendí</span>
      {analysis.filters.length ? (
        analysis.filters.map((c, i) => (
          <span className="chip" key={i}>
            {describeCondition(c)}
          </span>
        ))
      ) : (
        <span className="chip">todo el catálogo</span>
      )}
      <button className="linklike" onClick={() => setEditing(true)} disabled={busy}>
        editar filtros
      </button>
    </div>
  )
  // Las tres cifras que resumen el análisis, antes que cualquier texto: quien
  // llega por primera vez ve de un vistazo cuánto se miró y qué salió.
  const tally = (
    <dl className="tally">
      <div>
        <dd>{fmt(analysis.subset_size, 0)}</dd>
        <dt>analizados{total ? ` de ${fmt(total, 0)}` : ""}</dt>
      </div>
      {analysis.status === "scored" && (
        <>
          <div>
            <dd>{analysis.recommendations.length}</dd>
            <dt>para observar</dt>
          </div>
          <div>
            <dd>{analysis.suspects.length}</dd>
            <dt>apartados por dato dudoso</dt>
          </div>
        </>
      )}
    </dl>
  )
  const { lead, rest } = splitLead(answer)
  // La lectura del modelo: primero dos oraciones, el resto a un clic.
  const reading = answer && (
    <div className="reading">
      <p className="lead">{lead}</p>
      {rest && (
        <>
          {fullText && (
            <div className="prose">
              <AnswerText text={rest} />
            </div>
          )}
          <button className="linkgold more" onClick={() => setFullText(!fullText)} aria-expanded={fullText}>
            {fullText ? "Leer menos" : "Leer la lectura completa"}
          </button>
        </>
      )}
    </div>
  )
  const relaxed = analysis.relaxed.length > 0 && (
    <p className="relaxed">Aflojé filtros para llegar al mínimo: {analysis.relaxed.join(" · ")}</p>
  )

  if (analysis.status === "insufficient") {
    return (
      <>
        {understood}
        {tally}
        {relaxed}
        <div className="prose">
          <AnswerText text={answer} />
        </div>
      </>
    )
  }

  const current = analysis.results.find((r) => r.pl_name === selected) ?? analysis.results[0]

  return (
    <>
      {understood}
      {tally}
      {relaxed}
      <div className="analysis">
        <div className="analysis-main">
          {/* Con filtros editados no hay lectura redactada: no se llamó al modelo. */}
          {reading}

          {/* Cada sección dice en una línea qué es; el método queda plegado
              para quien lo quiera, en vez de un párrafo técnico de entrada. */}
          <h3 className="section">
            <span className="sec-n">I</span>Para observar
          </h3>
          <p className="sub">Raros, con datos confiables y que el JWST todavía no tiene pedido mirar.</p>
          <details className="how">
            <summary>Cómo se ordenan</summary>
            <p>
              Raros, sin dato dudoso, con TSM y sin observaciones del JWST aprobadas. Primero los que tienen la masa
              medida con error menor al 50%: sin eso no se puede interpretar el espectro (Batalha et al. 2019). Después,
              por TSM (Kempton et al. 2018); el percentil es dentro del catálogo.
            </p>
          </details>
          {analysis.recommendations.length ? (
            <ol className="recs">
              {analysis.recommendations.map((r, i) => (
                <li key={r.pl_name} onClick={() => select(r.pl_name)}>
                  <span className="idx">{i + 1}</span>
                  <span className="name">{r.pl_name}</span>
                  <span className="tsm">
                    <span className="eyebrow">TSM</span> {fmt(r.pl_tsm, 1)}
                  </span>
                  <span className="pct">percentil {fmt(r.tsm_percentile, 0)}</span>
                  {r.mass_ready ? (
                    <span className="badge q-ok">listo para proponer</span>
                  ) : (
                    <span className="badge q-calc" title="La masa no está medida o su error supera el 50%">
                      medir la masa antes
                    </span>
                  )}
                </li>
              ))}
            </ol>
          ) : (
            <p className="empty-note">
              Ninguno de los 20 más raros cumple las tres condiciones: o no tienen TSM (no transitan o falta un dato
              para calcularlo) o el JWST ya tiene observaciones aprobadas.
            </p>
          )}

          <h3 className="section">
            <span className="sec-n">II</span>Los {analysis.results.length} más raros
          </h3>
          <p className="sub">Elegí uno para ver su ficha al costado.</p>
          <details className="how">
            <summary>Qué es la rareza</summary>
            <p>
              Percentil entre los planetas de la pregunta comparables en las mismas variables medidas. Si el archivo
              calculó la masa o el radio con una fórmula, ese valor no cuenta.
              {analysis.comparable && <Comparable counts={analysis.comparable} />}
            </p>
          </details>
          <div className="table-wrap">
            <table className="results">
              <thead>
                <tr>
                  <th>#</th>
                  <th>Planeta</th>
                  <th className="r" title="Percentil entre los comparables">
                    Rareza
                  </th>
                  <th>En qué es raro</th>
                  <th>Dato</th>
                  <th className="r">TSM</th>
                  <th>JWST</th>
                </tr>
              </thead>
              <tbody>
                {analysis.results.map((r, i) => (
                  <tr
                    key={r.pl_name}
                    className={r.pl_name === current?.pl_name ? "is-sel" : undefined}
                    onClick={() => select(r.pl_name)}
                    onKeyDown={(e) => (e.key === "Enter" || e.key === " ") && select(r.pl_name)}
                    tabIndex={0}
                    aria-selected={r.pl_name === current?.pl_name}
                  >
                    <td className="idx">{i + 1}</td>
                    <td className="name">
                      {r.pl_name}
                      {recNames.has(r.pl_name) && (
                        <span className="rec-mark" title="Recomendado para observar">
                          ●
                        </span>
                      )}
                      <span className="host">
                        {methodLabel(r.discoverymethod)} · {r.disc_year}
                      </span>
                      {r.tags?.map((t) => (
                        <span className="tag" key={t}>
                          {t}
                        </span>
                      ))}
                    </td>
                    <td className="r">
                      <span className="score">{rarity(r.anomaly_score)}</span>
                    </td>
                    <td>
                      <Drivers row={r} />
                    </td>
                    <td>
                      <QualityBadge status={r.quality_status} title={r.quality_flag} lens={r.compared_on} />
                    </td>
                    <td className="r">{fmt(r.pl_tsm, 1)}</td>
                    <td>{r.jwst_obs > 0 ? <span className="jwst">{r.jwst_obs} aprob.</span> : <span className="muted">—</span>}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="table-foot">
            <span>
              <span className="rec-mark">●</span> recomendado · σ: dispersiones respecto de la mediana del grupo
            </span>
            <button className="btn" onClick={() => download(analysis)}>
              Exportar CSV
            </button>
          </div>

          {analysis.suspects.length > 0 && (
            <section className="suspects">
              <details>
                <summary>
                  {analysis.suspects.length} apartados por dato dudoso{" "}
                  <span className="muted">— muy raros, pero probablemente por un error de medición</span>
                </summary>
                <ul>
                  {analysis.suspects.map((s) => (
                    <li key={s.pl_name}>
                      <span className="name">{s.pl_name}</span>
                      <span className="why">{s.quality_flag}</span>
                      <span className="mono muted">{rarity(s.anomaly_score)}</span>
                    </li>
                  ))}
                </ul>
              </details>
            </section>
          )}
        </div>

        {current && (
          <PlanetCard
            ref={cardRef}
            planet={current}
            results={analysis.results}
            filters={analysis.filters}
            population={population}
            onSelect={select}
          />
        )}
      </div>
    </>
  )
}
