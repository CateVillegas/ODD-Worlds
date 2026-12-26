"use client"

import { forwardRef, useMemo } from "react"
import type { Condition, Population, Result } from "@/lib/types"
import { LENS, VARS, drivers, fmt, fmtAuto, maskFromConditions, methodLabel } from "@/lib/format.mjs"
import { QualityBadge, rarity } from "@/components/analysis-view"
import { PlanetOrb } from "@/components/planet-orb"
import { Transit } from "@/components/transit"

type Var = keyof typeof VARS
const Z_MAX = 8 // tope visual de las barras; el valor exacto va al lado

export const PlanetCard = forwardRef<
  HTMLElement,
  {
    planet: Result
    results: Result[]
    filters: Condition[]
    population: Population | null
    onSelect: (name: string) => void
  }
>(function PlanetCard({ planet, results, filters, population, onSelect }, ref) {
  // Los ejes son las dos variables que más alejan a este planeta de la
  // mediana: el gráfico muestra justamente en qué es raro.
  const [a, b] = drivers(planet, 2)
  const flag = planet.quality_flag
  const scored = planet.anomaly_score != null

  return (
    <aside className="ficha" ref={ref} aria-label={`Ficha de ${planet.pl_name}`}>
      <div className="ficha-top">
        <div>
          <p className="eyebrow">Ficha</p>
          {/* Hay nombres de catálogo de 25 caracteres: a 36px ocupan tres renglones. */}
          <h3 className={planet.pl_name.length > 14 ? "long" : undefined}>{planet.pl_name}</h3>
          <p className="meta">
            {planet.hostname} · {methodLabel(planet.discoverymethod)} · {planet.disc_year}
          </p>
        </div>
        <PlanetOrb name={planet.pl_name} radius={(planet.pl_rade as number) ?? null} teq={(planet.pl_eqt as number) ?? null} />
      </div>
      <p className="caption">Ilustración: color por temperatura, tamaño por radio. No es una imagen del planeta.</p>
      <div className="flags">
        {planet.quality_status && <QualityBadge status={planet.quality_status} lens={planet.compared_on} />}
        {planet.jwst_obs > 0 ? (
          <span className="badge q-jwst">JWST: {planet.jwst_obs} observaciones aprobadas</span>
        ) : (
          <span className="badge q-none">sin observaciones del JWST</span>
        )}
      </div>
      {flag && <p className="qnote">{flag}</p>}
      {scored ? (
        <p className="rarity-line">
          Más raro que el <b className="mono">{rarity(planet.anomaly_score)}%</b> de los planetas comparables
          {planet.compared_on && LENS[planet.compared_on] ? ` (${LENS[planet.compared_on]})` : ""}.
        </p>
      ) : (
        // En una exploración puede aparecer un planeta al que le faltan
        // medidas: no tiene rareza, y decirlo es mejor que mostrar "—%".
        <p className="rarity-line">Sin rareza calculada: le faltan medidas para compararlo con el resto del catálogo.</p>
      )}
      {planet.tags && planet.tags.length > 0 && (
        <p className="tags">
          {planet.tags.map((t) => (
            <span className="tag" key={t}>
              {t}
            </span>
          ))}
        </p>
      )}

      {scored && (
      <>
      <h4>En qué es raro</h4>
      <div role="table" aria-label="Desvío por variable respecto de la mediana del grupo">
        {(Object.keys(VARS) as Var[]).map((v) => {
          const raw = planet[`z_${v}`]
          // Sin z: el valor lo calculó el archivo y no entró al modelo. Un 0
          // diría "típico", que es otra cosa.
          if (raw == null)
            return (
              <div className="zrow" role="row" key={v}>
                <span role="rowheader">{VARS[v].label}</span>
                <span className="zna" role="cell">
                  calculada por el archivo · no se usa
                </span>
              </div>
            )
          const z = Number(raw)
          const w = (Math.min(Math.abs(z), Z_MAX) / Z_MAX) * 50
          return (
            <div className="zrow" role="row" key={v}>
              <span role="rowheader">{VARS[v].label}</span>
              <span className="ztrack" aria-hidden="true">
                <span className="zmid" />
                <span className={`zbar ${z > 0 ? "pos" : "neg"}`} style={{ left: z > 0 ? "50%" : `${50 - w}%`, width: `${w}%` }} />
                {Math.abs(z) > Z_MAX && <span className="zclip" style={z > 0 ? { right: -2 } : { left: -2 }}>{z > 0 ? "›" : "‹"}</span>}
              </span>
              <span className="zv" role="cell">
                {z >= 0 ? "+" : "−"}
                {fmt(Math.abs(z), 1)}σ
              </span>
            </div>
          )
        })}
        <div className="zaxis" aria-hidden="true">
          <span>↓ menor que lo típico</span>
          <span>mayor ↑</span>
        </div>
      </div>
      </>
      )}

      {a && b && (
        <>
          <h4>
            Dónde cae: {VARS[a.v].label.toLowerCase()} y {VARS[b.v].label.toLowerCase()}
          </h4>
          {population ? (
            <Scatter xv={a.v} yv={b.v} planet={planet} results={results} filters={filters} population={population} onSelect={onSelect} />
          ) : (
            <p className="caption">El gráfico necesita la población del catálogo, que no se pudo cargar.</p>
          )}
        </>
      )}

      {/* El tránsito solo tiene sentido si el planeta transita: o se
          descubrió así, o el archivo le calculó TSM (que lo supone). */}
      {(planet.discoverymethod === "Transit" || planet.pl_tsm != null) && (
        <>
          <h4>Cuando pasa delante de su estrella</h4>
          <Transit plRade={(planet.pl_rade as number) ?? null} stRad={planet.st_rad ?? null} stTeff={planet.st_teff ?? null} />
        </>
      )}

      <dl className="vals">
        {(Object.keys(VARS) as Var[]).map((v) => (
          <div key={v} style={{ display: "contents" }}>
            <dt>{VARS[v].label}</dt>
            <dd>
              {fmtAuto(planet[v] as number)} <small>{VARS[v].unit}</small>
            </dd>
          </div>
        ))}
        <dt>TSM</dt>
        <dd>{fmt(planet.pl_tsm, 1)}</dd>
        <dt>ESM</dt>
        <dd>{fmt(planet.pl_esm ?? null, 1)}</dd>
      </dl>
    </aside>
  )
})

// ── gráfico ──────────────────────────────────────────────────────────
const W = 360
const H = 270
const M = { l: 44, r: 14, t: 12, b: 36 }

function logTicks(lo: number, hi: number) {
  // Potencias de 10; si el rango es corto, también 2 y 5 de cada década.
  const out: number[] = []
  const mults = hi - lo < 1.5 ? [1, 2, 5] : [1]
  // Con muchas décadas (períodos de horas a millones de días) se etiqueta una
  // de cada dos o tres: si no, los números se pisan.
  const every = Math.max(1, Math.ceil((hi - lo) / 5))
  for (let e = Math.floor(lo); e <= Math.ceil(hi); e += every)
    for (const m of mults) {
      const t = Math.log10(m) + e
      if (t >= lo && t <= hi) out.push(t)
    }
  return out
}
function linTicks(lo: number, hi: number) {
  const step = 10 ** Math.floor(Math.log10((hi - lo) / 4))
  const nice = [1, 2, 5, 10].map((k) => k * step).find((s) => (hi - lo) / s <= 5) ?? step * 10
  const out: number[] = []
  for (let t = Math.ceil(lo / nice) * nice; t <= hi; t += nice) out.push(t)
  return out
}

function Scatter({
  xv,
  yv,
  planet,
  results,
  filters,
  population,
  onSelect,
}: {
  xv: Var
  yv: Var
  planet: Result
  results: Result[]
  filters: Condition[]
  population: Population
  onSelect: (name: string) => void
}) {
  const inQuestion = useMemo(() => maskFromConditions(population, filters), [population, filters])

  // La nube de fondo se recalcula solo si cambian los ejes, no al elegir otro planeta del mismo par.
  const frame = useMemo(() => {
    const xs = population.columns[xv]
    const ys = population.columns[yv]
    const tx = (v: number) => (VARS[xv].log ? Math.log10(v) : v)
    const ty = (v: number) => (VARS[yv].log ? Math.log10(v) : v)
    const ok = (v: number | null, log: boolean): v is number => v != null && (!log || v > 0)
    let [x0, x1, y0, y1] = [Infinity, -Infinity, Infinity, -Infinity]
    xs.forEach((x, i) => {
      const y = ys[i]
      if (!ok(x, VARS[xv].log) || !ok(y, VARS[yv].log)) return
      x0 = Math.min(x0, tx(x)); x1 = Math.max(x1, tx(x))
      y0 = Math.min(y0, ty(y)); y1 = Math.max(y1, ty(y))
    })
    const sx = (v: number) => M.l + ((tx(v) - x0) / (x1 - x0)) * (W - M.l - M.r)
    const sy = (v: number) => H - M.b - ((ty(v) - y0) / (y1 - y0)) * (H - M.t - M.b)
    const rest: string[] = []
    const ours: string[] = []
    xs.forEach((x, i) => {
      const y = ys[i]
      if (!ok(x, VARS[xv].log) || !ok(y, VARS[yv].log)) return
      // Un solo <path> por capa en vez de 5.000 <circle>: mismo dibujo, mucho más liviano.
      const seg = `M${sx(x).toFixed(1)} ${sy(y).toFixed(1)}h0`
      ;(inQuestion[i] ? ours : rest).push(seg)
    })
    const fmtTick = (t: number, log: boolean) => (log ? fmtAuto(10 ** t) : fmt(t, 0))
    const xt = (VARS[xv].log ? logTicks(x0, x1) : linTicks(x0, x1)).map((t) => ({
      p: M.l + ((t - x0) / (x1 - x0)) * (W - M.l - M.r),
      label: fmtTick(t, VARS[xv].log),
    }))
    const yt = (VARS[yv].log ? logTicks(y0, y1) : linTicks(y0, y1)).map((t) => ({
      p: H - M.b - ((t - y0) / (y1 - y0)) * (H - M.t - M.b),
      label: fmtTick(t, VARS[yv].log),
    }))
    return { sx, sy, rest: rest.join(""), ours: ours.join(""), xt, yt }
  }, [population, xv, yv, inQuestion])

  const { sx, sy } = frame
  const px = sx(planet[xv] as number)
  const py = sy(planet[yv] as number)
  const right = px > W - 130

  return (
    <div className="plot">
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`${planet.pl_name} frente a la población: ${VARS[xv].label} contra ${VARS[yv].label}`}>
        {frame.xt.map((t) => (
          <g key={`x${t.p}`}>
            <line className="grid" x1={t.p} x2={t.p} y1={M.t} y2={H - M.b} />
            <text className="tick" x={t.p} y={H - M.b + 14} textAnchor="middle">{t.label}</text>
          </g>
        ))}
        {frame.yt.map((t) => (
          <g key={`y${t.p}`}>
            <line className="grid" x1={M.l} x2={W - M.r} y1={t.p} y2={t.p} />
            <text className="tick" x={M.l - 6} y={t.p + 3} textAnchor="end">{t.label}</text>
          </g>
        ))}
        <path d={frame.rest} className="p-all" style={{ stroke: "var(--ink-3)", strokeWidth: 2.6, strokeLinecap: "round", opacity: 0.16 }} />
        <path d={frame.ours} style={{ stroke: "var(--ink)", strokeWidth: 3.4, strokeLinecap: "round", opacity: 0.32 }} />
        {results
          .filter((r) => r.pl_name !== planet.pl_name)
          .map((r) => (
            <circle key={r.pl_name} className="p-res" cx={sx(r[xv] as number)} cy={sy(r[yv] as number)} r={4} onClick={() => onSelect(r.pl_name)}>
              <title>{r.pl_name}</title>
            </circle>
          ))}
        <circle className="p-sel" cx={px} cy={py} r={6} />
        <text className="lbl" x={px + (right ? -10 : 10)} y={py - 9} textAnchor={right ? "end" : "start"}>
          {planet.pl_name}
        </text>
        <text className="axis" x={(W + M.l) / 2} y={H - 4} textAnchor="middle">
          {VARS[xv].label} ({VARS[xv].unit}){VARS[xv].log ? ", escala log" : ""}
        </text>
        <text className="axis" x={11} y={(H - M.b) / 2} textAnchor="middle" transform={`rotate(-90 11 ${(H - M.b) / 2})`}>
          {VARS[yv].label} ({VARS[yv].unit})
        </text>
      </svg>
      <p className="legend">
        <span><span className="sw sw-q" />tu pregunta</span>
        <span><span className="sw sw-all" />resto del catálogo</span>
        <span><span className="sw sw-res" />los otros {results.length - 1} del top (clic para elegir)</span>
      </p>
    </div>
  )
}
