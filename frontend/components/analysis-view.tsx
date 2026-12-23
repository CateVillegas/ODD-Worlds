"use client"

import { useRef, useState } from "react"
import type { Analysis, Population, Result } from "@/lib/types"
import { QUALITY, VARS, describeCondition, drivers, fmt, methodLabel, toCSV } from "@/lib/format.mjs"
import { AnswerText } from "@/components/answer-text"
import { PlanetCard } from "@/components/planet-card"

export function QualityBadge({ status, title }: { status: string; title?: string }) {
  const q = QUALITY[status as keyof typeof QUALITY] ?? { label: status, tone: "none" }
  return (
    <span className={`badge q-${q.tone}`} title={title || undefined}>
      {q.label}
    </span>
  )
}

function Drivers({ row }: { row: Result }) {
  if (row.anomaly_type === "combinación")
    return (
      <span className="drv" title="Ninguna variable sola es extrema: lo raro es la combinación">
        <b>combinación</b>
      </span>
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
}: {
  analysis: Analysis
  answer: string
  population: Population | null
}) {
  const [selected, setSelected] = useState(analysis.results[0]?.pl_name ?? null)
  const cardRef = useRef<HTMLElement>(null)
  const recNames = new Set(analysis.recommendations.map((r) => r.pl_name))
  const total = population?.pl_name.length

  function select(name: string) {
    setSelected(name)
    // En celular la ficha queda debajo de la tabla: llevarla a la vista.
    if (window.matchMedia("(max-width: 960px)").matches)
      cardRef.current?.scrollIntoView({ behavior: "smooth", block: "start" })
  }

  const understood = (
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
      <span className="eyebrow">Analicé</span>
      <span className="num">{fmt(analysis.subset_size, 0)}</span>
      <span className="muted">{total ? `de ${fmt(total, 0)} planetas` : "planetas"}</span>
      {analysis.status === "scored" && (
        <>
          <span className="eyebrow">Apartados</span>
          <span className="num">{analysis.suspects.length}</span>
          <span className="muted">por dato dudoso</span>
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
      {relaxed}
      <div className="analysis">
        <div className="analysis-main">
          <div className="prose">
            <AnswerText text={answer} />
          </div>

          <h3 className="section">Para observar</h3>
          <p className="sub">
            Raros, sin dato dudoso, con TSM y sin observaciones del JWST aprobadas. Ordenados por TSM (Kempton et al.
            2018); el percentil es dentro del catálogo.
          </p>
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
                  <QualityBadge status={r.quality_status} />
                </li>
              ))}
            </ol>
          ) : (
            <p className="empty-note">
              Ninguno de los 20 más raros cumple las tres condiciones: o no tienen TSM (no transitan o falta un dato
              para calcularlo) o el JWST ya tiene observaciones aprobadas.
            </p>
          )}

          <h3 className="section">Los {analysis.results.length} más raros</h3>
          <p className="sub">Elegí uno para ver su ficha. La rareza se mide dentro de la pregunta.</p>
          <div className="table-wrap">
            <table className="results">
              <thead>
                <tr>
                  <th>#</th>
                  <th>Planeta</th>
                  <th className="r">Rareza</th>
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
                    </td>
                    <td className="r">
                      <span className="score">
                        <span className="bar">
                          <span style={{ width: `${r.anomaly_score * 100}%` }} />
                        </span>
                        {fmt(r.anomaly_score, 2)}
                      </span>
                    </td>
                    <td>
                      <Drivers row={r} />
                    </td>
                    <td>
                      <QualityBadge status={r.quality_status} title={r.quality_flag} />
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
                      <span className="mono muted">{fmt(s.anomaly_score, 2)}</span>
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
