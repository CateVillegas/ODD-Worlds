"use client"

import { useEffect, useRef } from "react"

// Cielo de fondo: estrellas que titilan, se desplazan un poco con el mouse
// (tres capas de profundidad: las cercanas se mueven más) y, cada tanto,
// una estrella fugaz. Es decorado: no codifica ningún dato.
// Con "reducir movimiento" se dibuja una sola vez, quieto.

type Star = { x: number; y: number; r: number; depth: number; phase: number; speed: number; hue: number }

const TINTS = ["255,255,255", "200,190,255", "170,220,255", "255,200,235"]

export function Sky() {
  const ref = useRef<HTMLCanvasElement>(null)

  useEffect(() => {
    const canvas = ref.current
    if (!canvas) return
    const ctx = canvas.getContext("2d")
    if (!ctx) return
    const still = window.matchMedia("(prefers-reduced-motion: reduce)").matches
    let w = 0
    let h = 0
    let stars: Star[] = []
    const mouse = { x: 0, y: 0, tx: 0, ty: 0 }
    let shooting: { x: number; y: number; vx: number; vy: number; life: number } | null = null
    let nextShot = performance.now() + 4000
    let raf = 0

    function resize() {
      const dpr = Math.min(window.devicePixelRatio || 1, 2)
      w = window.innerWidth
      h = window.innerHeight
      canvas!.width = w * dpr
      canvas!.height = h * dpr
      ctx!.setTransform(dpr, 0, 0, dpr, 0, 0)
      // Densidad fija por área: en pantallas grandes, más estrellas.
      const n = Math.round((w * h) / 2600)
      stars = Array.from({ length: n }, () => {
        const depth = Math.random() < 0.7 ? 0.25 : Math.random() < 0.7 ? 0.6 : 1
        return {
          x: Math.random() * w,
          y: Math.random() * h,
          r: (Math.random() * 0.9 + 0.25) * (0.6 + depth * 0.8),
          depth,
          phase: Math.random() * Math.PI * 2,
          speed: 0.6 + Math.random() * 1.8,
          hue: Math.floor(Math.random() * TINTS.length),
        }
      })
    }

    function draw(t: number) {
      ctx!.clearRect(0, 0, w, h)
      mouse.x += (mouse.tx - mouse.x) * 0.04
      mouse.y += (mouse.ty - mouse.y) * 0.04
      for (const s of stars) {
        const tw = still ? 0.8 : 0.55 + 0.45 * Math.sin(t * 0.001 * s.speed + s.phase)
        const x = s.x - mouse.x * 18 * s.depth
        const y = s.y - mouse.y * 18 * s.depth
        ctx!.fillStyle = `rgba(${TINTS[s.hue]},${0.25 + 0.75 * tw * s.depth})`
        ctx!.beginPath()
        ctx!.arc(x, y, s.r, 0, Math.PI * 2)
        ctx!.fill()
        // Las más brillantes, con un destello en cruz como en las fotos.
        if (s.depth === 1 && s.r > 1.2) {
          ctx!.strokeStyle = `rgba(${TINTS[s.hue]},${0.18 * tw})`
          ctx!.lineWidth = 0.6
          ctx!.beginPath()
          ctx!.moveTo(x - s.r * 5, y)
          ctx!.lineTo(x + s.r * 5, y)
          ctx!.moveTo(x, y - s.r * 5)
          ctx!.lineTo(x, y + s.r * 5)
          ctx!.stroke()
        }
      }
      if (!still) {
        if (!shooting && t > nextShot) {
          shooting = { x: Math.random() * w * 0.7 + w * 0.2, y: Math.random() * h * 0.35, vx: -7, vy: 3.2, life: 1 }
        }
        if (shooting) {
          const s = shooting
          const g = ctx!.createLinearGradient(s.x, s.y, s.x - s.vx * 14, s.y - s.vy * 14)
          g.addColorStop(0, `rgba(255,255,255,${s.life})`)
          g.addColorStop(1, "rgba(157,140,255,0)")
          ctx!.strokeStyle = g
          ctx!.lineWidth = 1.6
          ctx!.beginPath()
          ctx!.moveTo(s.x, s.y)
          ctx!.lineTo(s.x - s.vx * 14, s.y - s.vy * 14)
          ctx!.stroke()
          s.x += s.vx
          s.y += s.vy
          s.life -= 0.012
          if (s.life <= 0) {
            shooting = null
            nextShot = t + 7000 + Math.random() * 9000
          }
        }
        raf = requestAnimationFrame(draw)
      }
    }

    function onMove(e: PointerEvent) {
      mouse.tx = e.clientX / w - 0.5
      mouse.ty = e.clientY / h - 0.5
    }

    resize()
    window.addEventListener("resize", resize)
    window.addEventListener("pointermove", onMove)
    raf = requestAnimationFrame(draw)
    return () => {
      cancelAnimationFrame(raf)
      window.removeEventListener("resize", resize)
      window.removeEventListener("pointermove", onMove)
    }
  }, [])

  return <canvas ref={ref} className="sky" aria-hidden="true" />
}
