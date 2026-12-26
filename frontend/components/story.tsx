"use client"

import { useEffect, useMemo, useRef, useState } from "react"
import type { Population } from "@/lib/types"
import { fmt } from "@/lib/format.mjs"
import type { View } from "@/components/sidebar"

// La historia del producto contada con scroll: un escenario fijo que cambia
// mientras el texto pasa. Las imágenes son arte y fotos de verdad, con su
// crédito visible: la ilustración de TRAPPIST-1f (NASA/JPL), los Pilares del
// JWST y LHS 475 b (ESA/Webb, CC BY 4.0). Nada dibujado a mano encima; el astrolabio es el gráfico de verdad: cada punto
// es un planeta del catálogo, por período (ancho) y radio (alto), y los
// colores salen de /population (rareza, dudosos, JWST), no de una lista a mano.

const RARE = 0.98
const GOLD = "#e3c07f"

type Scene = "cliffs" | "chart" | "planet"
const STEPS: Scene[] = ["cliffs", "chart", "chart", "chart", "chart", "planet"]
const CREDITS: Record<Scene, string> = {
  cliffs: "Superficie de TRAPPIST-1f (ilustración) · NASA/JPL-Caltech",
  chart: "Pilares de la Creación · JWST · NASA, ESA, CSA, STScI; J. DePasquale, A. Koekemoer, A. Pagan (STScI)",
  planet: "LHS 475 b y su estrella (ilustración) · NASA, ESA, CSA, L. Hustak (STScI)",
}

// Pseudoaleatorio con semilla: el mismo dibujo en el servidor y en el
// navegador (con Math.random la hidratación no coincide).
function rng(seed: number) {
  return () => {
    seed = (seed + 0x6d2b79f5) | 0
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed)
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296
  }
}

// ── el astrolabio: datos reales dentro de una carta celeste ─────────────
const CX = 1010
const CY = 500
const R = 330
const LENS = 296

function useChart(population: Population | null) {
  return useMemo(() => {
    if (!population) return null
    const per = population.columns.pl_orbper ?? []
    const rad = population.columns.pl_rade ?? []
    const lx: number[] = []
    const ly: number[] = []
    per.forEach((p, i) => {
      const r = rad[i]
      if (p != null && p > 0 && r != null && r > 0) {
        lx.push(Math.log10(p))
        ly.push(Math.log10(r))
      }
    })
    const q = (a: number[], f: number) => [...a].sort((x, y) => x - y)[Math.floor((a.length - 1) * f)]
    const [x0, x1, y0, y1] = [q(lx, 0.005), q(lx, 0.995), q(ly, 0.005), q(ly, 0.995)]
    const side = LENS * 1.22 // dentro del círculo, con aire en los bordes
    const sx = (v: number) => CX - side / 2 + ((Math.log10(v) - x0) / (x1 - x0)) * side
    const sy = (v: number) => CY + side / 2 - ((Math.log10(v) - y0) / (y1 - y0)) * side
    const layers = { base: [] as string[], rare: [] as string[], sus: [] as string[], seen: [] as string[], target: [] as string[] }
    let n = 0
    let rare = 0
    let sus = 0
    let seen = 0
    let target = 0
    population.pl_name.forEach((_, i) => {
      n++
      const isRare = (population.rarity?.[i] ?? 0) >= RARE
      const isSus = population.suspect?.[i] ?? false
      const isSeen = population.jwst?.[i] ?? false
      if (isRare) rare++
      if (isSus) sus++
      if (isRare && isSeen) seen++
      if (isRare && !isSeen) target++
      const p = per[i]
      const r = rad[i]
      if (p == null || p <= 0 || r == null || r <= 0) return
      const seg = `M${sx(p).toFixed(1)} ${sy(r).toFixed(1)}h0`
      layers.base.push(seg)
      if (isRare) layers.rare.push(seg)
      if (isSus) layers.sus.push(seg)
      if (isRare && isSeen) layers.seen.push(seg)
      if (isRare && !isSeen) layers.target.push(seg)
    })
    const d = Object.fromEntries(Object.entries(layers).map(([k, v]) => [k, v.join("")])) as Record<keyof typeof layers, string>
    return { d, n, rare, sus, seen, target }
  }, [population])
}

function Astrolabe({ step, chart }: { step: number; chart: ReturnType<typeof useChart> }) {
  // Opacidad de cada capa según el capítulo: el gráfico es uno solo y la
  // historia va encendiendo partes.
  const o = {
    base: [0, 0.95, 0.4, 0.3, 0.25, 0][step],
    rare: [0, 0, 1, 0.25, 0, 0][step],
    sus: [0, 0, 0, 1, 0, 0][step],
    seen: [0, 0, 0, 0, 1, 0][step],
    target: [0, 0, 0, 0, 1, 0][step],
  }
  const ticks = useMemo(() => {
    const out: React.ReactNode[] = []
    for (let a = 0; a < 360; a += 2) {
      const major = a % 30 === 0
      const mid = a % 10 === 0
      const r1 = R - 8
      const r0 = r1 - (major ? 24 : mid ? 12 : 5)
      const t = (a * Math.PI) / 180
      out.push(
        <line
          key={a}
          x1={CX + r0 * Math.cos(t)}
          y1={CY + r0 * Math.sin(t)}
          x2={CX + r1 * Math.cos(t)}
          y2={CY + r1 * Math.sin(t)}
          strokeWidth={major ? 1.3 : 0.7}
          opacity={major ? 0.95 : mid ? 0.7 : 0.4}
        />,
      )
      if (major)
        out.push(
          <text
            key={`t${a}`}
            x={CX + (R + 18) * Math.cos(t)}
            y={CY + (R + 18) * Math.sin(t) + 4}
            textAnchor="middle"
            className="astro-num"
          >
            {a}°
          </text>,
        )
    }
    return out
  }, [])
  const constellation = useMemo(() => {
    // Adorno: una "constelación" de línea fina en el anillo interior, como en
    // las cartas celestes antiguas. No es un dato.
    const rand = rng(7)
    const pts = Array.from({ length: 11 }, (_, i) => {
      const t = (i / 11) * Math.PI * 2 + rand() * 0.4
      const rr = 250 + rand() * 30
      return [CX + rr * Math.cos(t), CY + rr * Math.sin(t)]
    })
    return pts
  }, [])

  return (
    <g className="astro" stroke={GOLD} fill="none">
      <defs>
        <radialGradient id="lens" cx="50%" cy="45%" r="55%">
          <stop offset="0%" stopColor="#1a1450" stopOpacity="0.78" />
          <stop offset="70%" stopColor="#0a0828" stopOpacity="0.86" />
          <stop offset="100%" stopColor="#05041a" stopOpacity="0.94" />
        </radialGradient>
        <clipPath id="lensclip">
          <circle cx={CX} cy={CY} r={LENS} />
        </clipPath>
        <filter id="neon" x="-50%" y="-50%" width="200%" height="200%">
          <feGaussianBlur stdDeviation="3.2" result="b" />
          <feMerge>
            <feMergeNode in="b" />
            <feMergeNode in="b" />
            <feMergeNode in="SourceGraphic" />
          </feMerge>
        </filter>
        <filter id="goldglow" x="-20%" y="-20%" width="140%" height="140%">
          <feGaussianBlur stdDeviation="2" result="b" />
          <feMerge>
            <feMergeNode in="b" />
            <feMergeNode in="SourceGraphic" />
          </feMerge>
        </filter>
      </defs>

      {/* halo detrás del instrumento */}
      <circle cx={CX} cy={CY} r={R + 70} fill="url(#halo)" stroke="none" />
      <circle cx={CX} cy={CY} r={LENS} fill="url(#lens)" stroke="none" />

      <g filter="url(#goldglow)">
        <circle cx={CX} cy={CY} r={R + 4} strokeWidth="1.6" />
        <circle cx={CX} cy={CY} r={R - 8} strokeWidth="0.8" opacity="0.8" />
        <circle cx={CX} cy={CY} r={LENS} strokeWidth="1.1" />
        <circle cx={CX} cy={CY} r={LENS - 6} strokeWidth="0.5" opacity="0.6" />
        <g className="astro-ring">{ticks}</g>
        <circle cx={CX} cy={CY} r={R + 34} strokeWidth="0.6" opacity="0.5" strokeDasharray="2 7" className="astro-ring rev" />
      </g>

      <g clipPath="url(#lensclip)">
        {/* adornos de carta celeste, muy tenues para no competir con los datos */}
        <g opacity="0.22" strokeWidth="0.7">
          <circle cx={CX} cy={CY} r={200} strokeDasharray="1 5" />
          <circle cx={CX} cy={CY} r={120} strokeDasharray="1 5" />
          <ellipse cx={CX} cy={CY} rx={LENS} ry={110} transform={`rotate(-24 ${CX} ${CY})`} />
          <ellipse cx={CX} cy={CY} rx={LENS} ry={170} transform={`rotate(38 ${CX} ${CY})`} />
          <line x1={CX - LENS} y1={CY} x2={CX + LENS} y2={CY} />
          <line x1={CX} y1={CY - LENS} x2={CX} y2={CY + LENS} />
          <polyline points={constellation.map((p) => p.join(",")).join(" ")} />
        </g>
        {chart && (
          <g strokeLinecap="round" fill="none">
            <path d={chart.d.base} stroke="#cfc8ff" strokeWidth="2.6" style={{ opacity: o.base * 0.55 }} className="layer" />
            <path d={chart.d.rare} stroke="#f0559a" strokeWidth="5" filter="url(#neon)" style={{ opacity: o.rare }} className="layer twinkle" />
            <path d={chart.d.sus} stroke="#ff6b6b" strokeWidth="4.5" style={{ opacity: o.sus }} className="layer" />
            <path d={chart.d.seen} stroke="#67e8f9" strokeWidth="4.5" filter="url(#neon)" style={{ opacity: o.seen }} className="layer" />
            <path d={chart.d.target} stroke="#f0559a" strokeWidth="6" filter="url(#neon)" style={{ opacity: o.target }} className="layer twinkle" />
          </g>
        )}
        <g stroke="none" fill={GOLD} className="astro-axis" style={{ opacity: step >= 1 && step <= 4 ? 0.9 : 0 }}>
          <text x={CX} y={CY + LENS - 22} textAnchor="middle">
            período de la órbita →
          </text>
          <text x={CX - LENS + 30} y={CY} textAnchor="middle" transform={`rotate(-90 ${CX - LENS + 30} ${CY})`}>
            radio del planeta →
          </text>
        </g>
      </g>

      {/* estrella de cuatro puntas arriba, el remate de la carta */}
      <path
        d={`M${CX} ${CY - R - 64} L${CX + 5} ${CY - R - 46} L${CX + 22} ${CY - R - 41} L${CX + 5} ${CY - R - 36} L${CX} ${CY - R - 18} L${CX - 5} ${CY - R - 36} L${CX - 22} ${CY - R - 41} L${CX - 5} ${CY - R - 46} Z`}
        fill={GOLD}
        stroke="none"
        filter="url(#goldglow)"
      />
    </g>
  )
}

function Motes() {
  // Destellos que suben despacio: la luz de neón de las referencias, hecha
  // con pocos puntos y mucha calma.
  const motes = useMemo(() => {
    const r = rng(42)
    return Array.from({ length: 34 }, (_, i) => ({
      left: `${r() * 100}%`,
      top: `${30 + r() * 70}%`,
      size: 1.5 + r() * 3,
      dur: 9 + r() * 14,
      delay: -r() * 20,
      hue: i % 5 === 0 ? "#ff7ac0" : i % 3 === 0 ? "#67e8f9" : "#cfc4ff",
    }))
  }, [])
  return (
    <div className="motes" aria-hidden="true">
      {motes.map((m, i) => (
        <span
          key={i}
          style={{
            left: m.left,
            top: m.top,
            width: m.size,
            height: m.size,
            background: m.hue,
            boxShadow: `0 0 ${m.size * 4}px ${m.hue}`,
            animationDuration: `${m.dur}s`,
            animationDelay: `${m.delay}s`,
          }}
        />
      ))}
    </div>
  )
}

export function StoryPage({
  population,
  busy,
  onView,
  onAsk,
}: {
  population: Population | null
  busy: boolean
  onView: (v: View) => void
  onAsk: (q: string) => void
}) {
  const [step, setStep] = useState(0)
  const root = useRef<HTMLElement>(null)
  const chart = useChart(population)
  const scene = STEPS[step]

  // El capítulo activo es el que cruza la mitad de la pantalla. El avance
  // general (--p) mueve las capas a distinta velocidad: la profundidad.
  useEffect(() => {
    const el = root.current
    if (!el) return
    const steps = Array.from(el.querySelectorAll<HTMLElement>("[data-step]"))
    const still = window.matchMedia("(prefers-reduced-motion: reduce)").matches
    let raf = 0
    function onScroll() {
      cancelAnimationFrame(raf)
      raf = requestAnimationFrame(() => {
        const r = el!.getBoundingClientRect()
        const p = Math.min(1, Math.max(0, -r.top / Math.max(1, r.height - window.innerHeight)))
        el!.style.setProperty("--p", still ? "0" : p.toFixed(4))
        // Se calcula en cada scroll y no con IntersectionObserver: con saltos
        // rápidos (o un link a un capítulo) el observador a veces no avisa y
        // la imagen quedaba en el capítulo anterior al texto.
        const mid = window.innerHeight / 2
        const i = steps.findIndex((s) => {
          const b = s.getBoundingClientRect()
          return b.top <= mid && b.bottom > mid
        })
        if (i >= 0) setStep(i)
      })
    }
    window.addEventListener("scroll", onScroll, { passive: true })
    onScroll()
    return () => {
      window.removeEventListener("scroll", onScroll)
      cancelAnimationFrame(raf)
    }
  }, [])

  const n = chart ? fmt(chart.n, 0) : "miles de"
  const chapters: { eyebrow: string; title: React.ReactNode; body: React.ReactNode }[] = [
    {
      eyebrow: "Odd Worlds",
      title: (
        <>
          Allá afuera hay <em>{n}</em> mundos
        </>
      ),
      body: "Planetas que giran alrededor de otras estrellas, confirmados uno por uno. Y alguien tiene que decidir cuál mirar primero.",
    },
    {
      eyebrow: "I · El catálogo",
      title: "Casi todos se parecen",
      body: (
        <>
          Acá están todos, ubicados por el tiempo que tardan en dar la vuelta a su estrella y por su tamaño. Se amontonan
          en unas pocas familias.
        </>
      ),
    },
    {
      eyebrow: "II · Lo raro",
      title: "Algunos no se parecen a nada",
      body: (
        <>
          <b className="mono" style={{ color: "var(--signal)" }}>{chart ? fmt(chart.rare, 0) : "—"}</b> caen donde casi no
          hay otros. Un modelo los encuentra sin que nadie le diga qué buscar, y dice en qué son raros.
        </>
      ),
    },
    {
      eyebrow: "III · La duda",
      title: "Pero raro no siempre es real",
      body: (
        <>
          <b className="mono" style={{ color: "var(--bad)" }}>{chart ? fmt(chart.sus, 0) : "—"}</b> tienen la confirmación
          discutida o un error de medición enorme. Un dato roto también parece raro: se apartan y se avisa, no se esconden.
        </>
      ),
    },
    {
      eyebrow: "IV · El telescopio",
      title: "Y no alcanza para mirarlos a todos",
      body: (
        <>
          De esos raros, <b className="mono" style={{ color: "var(--cyan)" }}>{chart ? fmt(chart.seen, 0) : "—"}</b> ya
          tienen tiempo del JWST aprobado. Quedan{" "}
          <b className="mono" style={{ color: "var(--signal)" }}>{chart ? fmt(chart.target, 0) : "—"}</b> que nadie pidió
          mirar todavía.
        </>
      ),
    },
    {
      eyebrow: "Tu turno",
      title: (
        <>
          El próximo mundo raro <em>puede estar en tu pregunta</em>
        </>
      ),
      body: "Elegí un grupo de planetas y te digo cuáles son raros, en qué, y cuál vale la pena proponer.",
    },
  ]

  return (
    <section className="story" ref={root} data-scene={scene}>
      <div className="story-stage" aria-hidden="true">
        <div className={`scene s-cliffs ${scene === "cliffs" ? "on" : ""}`}>
          <img src="/art/trappist-1f.webp" alt="" />
        </div>
        <div className={`scene s-chart ${scene === "chart" ? "on" : ""}`}>
          <img src="/art/pilares.webp" alt="" />
        </div>
        <div className={`scene s-planet ${scene === "planet" ? "on" : ""}`}>
          <img src="/art/lhs-475-b.webp" alt="" />
        </div>
        <div className="scrim" />
        <Motes />
        <svg className={`astro-svg ${scene === "chart" ? "on" : ""}`} viewBox="0 0 1600 1000" preserveAspectRatio="xMidYMid slice">
          <defs>
            <radialGradient id="halo">
              <stop offset="0.7" stopColor="#9d8cff" stopOpacity="0.16" />
              <stop offset="1" stopColor="#9d8cff" stopOpacity="0" />
            </radialGradient>
          </defs>
          <Astrolabe step={step} chart={chart} />
        </svg>
        <ol className="story-index">
          {chapters.map((_, i) => (
            <li key={i} className={i === step ? "on" : ""}>
              {String(i + 1).padStart(2, "0")}
            </li>
          ))}
        </ol>
        <p className="credit">{CREDITS[scene]}</p>
        <div className={`scroll-cue ${step === 0 ? "on" : ""}`}>
          <span>deslizá
            <br />
            para explorar</span>
          <i>↓</i>
        </div>
      </div>

      <div className="story-steps">
        {chapters.map((c, i) => (
          <div className={`story-step ${i === step ? "on" : ""}`} data-step={i} key={i}>
            <span className="eyebrow">{c.eyebrow}</span>
            <h2>{c.title}</h2>
            <p>{c.body}</p>
            {i === 0 && (
              <>
                {/* Tres cifras, como la fila de datos de las portadas de viaje:
                    salen de /population, no están escritas a mano. */}
                <dl className="story-stats">
                  <div>
                    <dt>los más raros</dt>
                    <dd style={{ color: "#ffc2dc" }}>{chart ? fmt(chart.rare, 0) : "—"}</dd>
                  </div>
                  <div>
                    <dt>con dato dudoso</dt>
                    <dd>{chart ? fmt(chart.sus, 0) : "—"}</dd>
                  </div>
                  <div>
                    <dt>raros que nadie pidió mirar</dt>
                    <dd>{chart ? fmt(chart.target, 0) : "—"}</dd>
                  </div>
                </dl>
              </>
            )}
            {i === chapters.length - 1 && (
              <div className="story-cta">
                <button className="btn btn-solid" onClick={() => onView("explorar")}>
                  Empezar a explorar →
                </button>
                <button className="chip-q" disabled={busy} onClick={() => onAsk("¿Qué planetas rocosos son raros y se podrían observar?")}>
                  Rocosos raros que se puedan observar
                </button>
              </div>
            )}
          </div>
        ))}
      </div>
    </section>
  )
}
