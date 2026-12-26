"use client"

import { useEffect, useRef } from "react"
import { blockedFraction, radiusRatio } from "@/lib/transit.mjs"
import { fmt } from "@/lib/format.mjs"

// El tránsito: el planeta pasa delante de su estrella y tapa una fracción de
// su luz. Así se descubrió la mayoría de los planetas del catálogo y es lo
// que mide el TSM: un tránsito profundo deja ver más atmósfera.
// Escala real (radio del planeta sobre radio de la estrella); el eje del
// brillo está ampliado para que la caída se vea. Sin oscurecimiento al limbo.

function starColor(teff: number | null) {
  if (teff == null) return ["#fff4d6", "#ffb46b"]
  if (teff < 3700) return ["#ffd2a8", "#ff7a45"] // enana roja
  if (teff < 5200) return ["#ffe2b8", "#ffa04d"] // naranja
  if (teff < 6000) return ["#fff6dc", "#ffc96b"] // tipo Sol
  if (teff < 7500) return ["#ffffff", "#e6ecff"]
  return ["#eef4ff", "#9fc0ff"] // caliente, azulada
}

const W = 340
const H = 230

export function Transit({ plRade, stRad, stTeff }: { plRade: number | null; stRad: number | null; stTeff: number | null }) {
  const ref = useRef<HTMLCanvasElement>(null)
  const k = radiusRatio(plRade, stRad)

  useEffect(() => {
    const canvas = ref.current
    if (!canvas || k == null) return
    const kk = k
    const ctx = canvas.getContext("2d")!
    const dpr = Math.min(window.devicePixelRatio || 1, 2)
    canvas.width = W * dpr
    canvas.height = H * dpr
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
    const still = window.matchMedia("(prefers-reduced-motion: reduce)").matches

    const R = 52 // radio de la estrella en pantalla
    const cx = W / 2
    const cy = 64
    const span = 1 + kk + 0.35 // recorrido, en radios de estrella, a cada lado
    const depth = kk * kk
    const [inner, outer] = starColor(stTeff)
    // Curva de luz: x en [-span, span] → y en un panel de abajo.
    const top = 140
    const bot = 210
    const lo = 1 - depth * 1.35
    const hi = 1 + depth * 0.25
    const px = (d: number) => 20 + ((d + span) / (2 * span)) * (W - 40)
    const py = (f: number) => top + ((hi - f) / (hi - lo)) * (bot - top)

    let raf = 0
    const t0 = performance.now()
    function frame(now: number) {
      const phase = still ? 0.5 : ((now - t0) / 6000) % 1
      const d = -span + phase * 2 * span
      ctx.clearRect(0, 0, W, H)

      // Estrella con brillo y corona.
      const halo = ctx.createRadialGradient(cx, cy, R * 0.6, cx, cy, R * 1.9)
      halo.addColorStop(0, outer + "88")
      halo.addColorStop(1, outer + "00")
      ctx.fillStyle = halo
      ctx.fillRect(0, 0, W, 130)
      const disk = ctx.createRadialGradient(cx - R * 0.2, cy - R * 0.2, 0, cx, cy, R)
      disk.addColorStop(0, inner)
      disk.addColorStop(1, outer)
      ctx.fillStyle = disk
      ctx.beginPath()
      ctx.arc(cx, cy, R, 0, Math.PI * 2)
      ctx.fill()

      // Planeta a escala real (al menos 1,5 px para que se vea).
      const pr = Math.max(1.5, kk * R)
      ctx.fillStyle = "#07051c"
      ctx.strokeStyle = "rgba(157,140,255,0.8)"
      ctx.lineWidth = 1
      ctx.beginPath()
      ctx.arc(cx + d * R, cy, pr, 0, Math.PI * 2)
      ctx.fill()
      ctx.stroke()

      // Curva completa tenue y lo recorrido en rosa.
      ctx.strokeStyle = "rgba(157,140,255,0.25)"
      ctx.lineWidth = 1
      ctx.beginPath()
      for (let i = 0; i <= 200; i++) {
        const x = -span + (i / 200) * 2 * span
        const f = 1 - blockedFraction(kk, x)
        if (i) ctx.lineTo(px(x), py(f))
        else ctx.moveTo(px(x), py(f))
      }
      ctx.stroke()
      ctx.strokeStyle = "#f0559a"
      ctx.lineWidth = 2
      ctx.shadowColor = "#f0559a"
      ctx.shadowBlur = 8
      ctx.beginPath()
      const steps = Math.round(phase * 200)
      for (let i = 0; i <= steps; i++) {
        const x = -span + (i / 200) * 2 * span
        const f = 1 - blockedFraction(kk, x)
        if (i) ctx.lineTo(px(x), py(f))
        else ctx.moveTo(px(x), py(f))
      }
      ctx.stroke()
      ctx.shadowBlur = 0
      const f = 1 - blockedFraction(kk, d)
      ctx.fillStyle = "#fff"
      ctx.beginPath()
      ctx.arc(px(d), py(f), 3, 0, Math.PI * 2)
      ctx.fill()

      ctx.fillStyle = "#8f89c4"
      ctx.font = "10px ui-monospace, monospace"
      ctx.fillText("brillo de la estrella", 20, top - 6)
      ctx.fillText("tiempo →", W - 70, H - 4)

      if (!still) raf = requestAnimationFrame(frame)
    }
    raf = requestAnimationFrame(frame)
    return () => cancelAnimationFrame(raf)
  }, [k, stTeff])

  if (k == null) return null
  const pct = k * k * 100
  return (
    <div className="transit">
      <canvas ref={ref} style={{ aspectRatio: `${W} / ${H}` }} aria-hidden="true" />
      <p className="caption">
        Al pasar delante de su estrella tapa el <b className="mono">{fmt(pct, pct < 0.1 ? 3 : 2)}%</b> de su luz.
        Planeta y estrella a escala; el eje del brillo está ampliado.
      </p>
    </div>
  )
}
