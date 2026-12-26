"use client"

import { useRef, useState } from "react"
import type { Condition, Exploration, Population } from "@/lib/types"
import { FILTERABLE, VARS, describeCondition, fmt, fmtCol, methodLabel, orderText } from "@/lib/format.mjs"
import { RARE } from "@/lib/counts.mjs"
import { QualityBadge } from "@/components/analysis-view"
import { PlanetCard } from "@/components/planet-card"
import { Reading } from "@/components/reading"

// Columnas de contexto de cada fila: tamaño, masa y temperatura. La columna
// por la que se ordenó va primero y resaltada; si es una de estas, no se repite.
const CONTEXT = ["pl_rade", "pl_bmasse", "pl_eqt"] as const

// Una búsqueda en el catálogo ("los más fríos", "cuántos hay alrededor de
// enanas rojas"). Misma gramática que un análisis (qué entendí, tres cifras,
// la lectura de ORBIT, la tabla y la ficha al costado) para que pasar de una
// cosa a la otra no obligue a aprender otra pantalla.
export function ExplorationView({
  exploration,
  answer,
  population,
  busy,
  onAnalyze,
}: {
  exploration: Exploration
  answer: string
  population: Population | null
  busy: boolean
  onAnalyze: (filters: Condition[]) => void
}) {
  const { rows, filters, sort_by, total } = exploration
  const [selected, setSelected] = useState(rows[0]?.pl_name ?? null)
  const cardRef = useRef<HTMLElement>(null)
  const current = rows.find((r) => r.pl_name === selected) ?? rows[0]
  const isRare = (r: (typeof rows)[number]) =>
    r.anomaly_score != null && r.anomaly_score >= RARE && r.quality_status !== "sospechoso"
  const context = CONTEXT.filter((c) => c !== sort_by)

  function select(name: string) {
    setSelected(name)
    if (window.matchMedia("(max-width: 960px)").matches)
      cardRef.current?.scrollIntoView({ behavior: "smooth", block: "start" })
  }

  return (
    <>
      <div className="understood">
        <span className="eyebrow">Busqué</span>
        {filters.length ? (
          filters.map((c, i) => (
            <span className="chip" key={i}>
              {describeCondition(c)}
            </span>
          ))
        ) : (
          <span className="chip">todo el catálogo</span>
        )}
        {sort_by && <span className="muted">ordenado por {orderText(exploration)}</span>}
      </div>

      <dl className="tally">
        <div>
          <dd>{fmt(total, 0)}</dd>
          <dt>cumplen la búsqueda</dt>
        </div>
        <div>
          <dd>{rows.filter(isRare).length}</dd>
          <dt>de la lista son raros</dt>
        </div>
        <div>
          <dd>{rows.filter((r) => r.jwst_obs > 0).length}</dd>
          <dt>ya los mira el JWST</dt>
        </div>
      </dl>

      <div className="analysis">
        <div className="analysis-main">
          <Reading text={answer} />

          <h3 className="section">
            <span className="sec-n">I</span>
            {sort_by ? `Los ${rows.length} primeros` : `${rows.length} de ${fmt(total, 0)}`}
          </h3>
          <p className="sub">
            {sort_by ? `Por ${orderText(exploration)}. ` : ""}Elegí uno para ver su ficha al costado.
          </p>
          <div className="table-wrap">
            <table className="results explore">
              <thead>
                <tr>
                  <th>#</th>
                  <th>Planeta</th>
                  {sort_by && <th className="r sorted">{FILTERABLE[sort_by as keyof typeof FILTERABLE]?.label ?? sort_by}</th>}
                  {context.map((c) => (
                    <th className="r" key={c}>
                      {VARS[c].label}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {rows.map((r, i) => (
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
                      <span className="host">
                        {methodLabel(r.discoverymethod)} · {r.disc_year}
                      </span>
                      {/* Las tres marcas del producto, con forma y palabra:
                          no dependen solo del color. Van bajo el nombre, como
                          las etiquetas en la tabla del análisis. */}
                      {(isRare(r) || r.quality_status === "sospechoso" || r.jwst_obs > 0) && (
                        <span className="marks-in">
                          {isRare(r) && <span className="mark-rare">◆ raro</span>}
                          {r.quality_status === "sospechoso" && <QualityBadge status="sospechoso" title={r.quality_flag} />}
                          {r.jwst_obs > 0 && <span className="jwst">JWST {r.jwst_obs} aprob.</span>}
                        </span>
                      )}
                    </td>
                    {sort_by && <td className="r sorted">{fmtCol(sort_by, r[sort_by] as number | null)}</td>}
                    {context.map((c) => (
                      <td className="r" key={c}>
                        {fmtCol(c, r[c] as number | null)}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="table-foot">
            <span className="muted">◆ raro: entre el 2% más raro del catálogo entero</span>
            {/* El paso natural después de explorar: dentro de este grupo, cuáles son raros. */}
            <button className="btn" disabled={busy} onClick={() => onAnalyze(filters)}>
              Buscar los raros de este grupo
            </button>
          </div>
        </div>

        {current && (
          <PlanetCard
            ref={cardRef}
            planet={current}
            results={rows}
            filters={filters}
            population={population}
            onSelect={select}
          />
        )}
      </div>
    </>
  )
}
