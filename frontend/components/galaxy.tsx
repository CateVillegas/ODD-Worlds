"use client"

import { useEffect, useRef, useState } from "react"
import * as THREE from "three"
import { OrbitControls } from "three/addons/controls/OrbitControls.js"
import type { Population } from "@/lib/types"
import { fmt } from "@/lib/format.mjs"

// La portada cuenta la historia del producto con los datos de verdad: cada
// punto es un planeta del catálogo, ubicado por su período (ancho), su
// radio (alto) y su temperatura (profundidad). Los que brillan en rosa son
// el 2% más raro según el mismo modelo del análisis (GET /population trae
// esa rareza). Se puede girar con el mouse y pasar por encima para ver cuál es.

const RARE = 0.98

// Posición: cada eje centrado en la mediana y escalado por la dispersión,
// en la misma escala que ve el modelo (log para período y radio).
function axis(values: (number | null)[], log: boolean) {
  const v = values.map((x) => (x == null || x <= 0 ? NaN : log ? Math.log10(x) : x))
  const ok = v.filter((x) => !Number.isNaN(x)).sort((a, b) => a - b)
  const med = ok[Math.floor(ok.length / 2)]
  const mad = ok.map((x) => Math.abs(x - med)).sort((a, b) => a - b)[Math.floor(ok.length / 2)] * 1.4826 || 1
  return v.map((x) => (Number.isNaN(x) ? NaN : Math.max(-4.5, Math.min(4.5, ((x - med) / mad) * 1.1))))
}

const VERT = /* glsl */ `
  attribute float size;
  attribute float rare;
  attribute float phase;
  uniform float time;
  uniform float pixelRatio;
  varying vec3 vColor;
  varying float vRare;
  void main() {
    vColor = color;
    vRare = rare;
    vec4 mv = modelViewMatrix * vec4(position, 1.0);
    float pulse = rare > 0.5 ? 1.0 + 0.3 * sin(time * 2.2 + phase) : 1.0;
    gl_PointSize = size * pulse * pixelRatio * (24.0 / -mv.z);
    gl_Position = projectionMatrix * mv;
  }
`
const FRAG = /* glsl */ `
  varying vec3 vColor;
  varying float vRare;
  void main() {
    float d = length(gl_PointCoord - 0.5);
    float core = smoothstep(0.5, 0.0, d);
    float a = vRare > 0.5 ? pow(core, 1.6) : pow(core, 2.4) * 0.75;
    gl_FragColor = vec4(vColor, a);
  }
`

function glowTexture(inner: string, outer: string) {
  const c = document.createElement("canvas")
  c.width = c.height = 256
  const g = c.getContext("2d")!
  const grad = g.createRadialGradient(128, 128, 0, 128, 128, 128)
  grad.addColorStop(0, inner)
  grad.addColorStop(1, outer)
  g.fillStyle = grad
  g.fillRect(0, 0, 256, 256)
  return new THREE.CanvasTexture(c)
}

export function Galaxy({ population }: { population: Population | null }) {
  const box = useRef<HTMLDivElement>(null)
  const [tip, setTip] = useState<{ x: number; y: number; name: string; rarity: number | null } | null>(null)

  useEffect(() => {
    const el = box.current
    if (!el || !population) return
    const still = window.matchMedia("(prefers-reduced-motion: reduce)").matches

    const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true })
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2))
    el.prepend(renderer.domElement)
    const scene = new THREE.Scene()
    const camera = new THREE.PerspectiveCamera(50, 1, 0.1, 100)
    camera.position.set(7.5, 3.2, 8.5)

    // Planetas
    const X = axis(population.columns.pl_orbper, true)
    const Y = axis(population.columns.pl_rade, true)
    const Z = axis(population.columns.pl_eqt, false)
    const idx: number[] = []
    for (let i = 0; i < X.length; i++) if (!Number.isNaN(X[i]) && !Number.isNaN(Y[i]) && !Number.isNaN(Z[i])) idx.push(i)
    const pos = new Float32Array(idx.length * 3)
    const col = new Float32Array(idx.length * 3)
    const size = new Float32Array(idx.length)
    const rare = new Float32Array(idx.length)
    const phase = new Float32Array(idx.length)
    const cold = new THREE.Color("#8fb4ff")
    const warm = new THREE.Color("#f4ead2")
    const pink = new THREE.Color("#f0559a")
    const tmp = new THREE.Color()
    idx.forEach((i, k) => {
      pos.set([X[i], Y[i], Z[i]], k * 3)
      const r = population.rarity?.[i] ?? null
      const isRare = r != null && r >= RARE
      // Los comunes, del azul frío al lavanda según la temperatura.
      tmp.copy(cold).lerp(warm, Math.min(1, Math.max(0, (Z[i] + 3) / 6)))
      if (isRare) tmp.copy(pink)
      col.set([tmp.r, tmp.g, tmp.b], k * 3)
      size[k] = isRare ? 5.5 : 2.2
      rare[k] = isRare ? 1 : 0
      phase[k] = Math.random() * 6.28
    })
    const geo = new THREE.BufferGeometry()
    geo.setAttribute("position", new THREE.BufferAttribute(pos, 3))
    geo.setAttribute("color", new THREE.BufferAttribute(col, 3))
    geo.setAttribute("size", new THREE.BufferAttribute(size, 1))
    geo.setAttribute("rare", new THREE.BufferAttribute(rare, 1))
    geo.setAttribute("phase", new THREE.BufferAttribute(phase, 1))
    const mat = new THREE.ShaderMaterial({
      vertexShader: VERT,
      fragmentShader: FRAG,
      uniforms: { time: { value: 0 }, pixelRatio: { value: renderer.getPixelRatio() } },
      vertexColors: true,
      transparent: true,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
    })
    const points = new THREE.Points(geo, mat)
    const group = new THREE.Group()
    group.add(points)

    // Nebulosa detrás de la nube y dos órbitas: decorado.
    const neb = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTexture("rgba(120,140,255,0.12)", "rgba(120,140,255,0)"), blending: THREE.AdditiveBlending, depthWrite: false }))
    neb.scale.set(14, 14, 1)
    const neb2 = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTexture("rgba(240,85,154,0.08)", "rgba(240,85,154,0)"), blending: THREE.AdditiveBlending, depthWrite: false }))
    neb2.scale.set(8, 8, 1)
    neb2.position.set(2, 1.5, -1)
    group.add(neb, neb2)
    for (const [rx, rz, tilt, color] of [[6.2, 3.4, 0.35, "#e3c07f"], [7.4, 4.6, -0.2, "#e3c07f"]] as const) {
      const curve = new THREE.EllipseCurve(0, 0, rx, rz, 0, Math.PI * 2)
      const g = new THREE.BufferGeometry().setFromPoints(curve.getPoints(160).map((p) => new THREE.Vector3(p.x, 0, p.y)))
      const line = new THREE.LineLoop(g, new THREE.LineBasicMaterial({ color, transparent: true, opacity: 0.22 }))
      line.rotation.z = tilt
      group.add(line)
    }
    scene.add(group)

    const controls = new OrbitControls(camera, renderer.domElement)
    controls.enableZoom = false // la rueda es para bajar la página, no para el zoom
    controls.enablePan = false
    controls.enableDamping = true
    controls.autoRotate = !still
    controls.autoRotateSpeed = 0.55

    function resize() {
      const w = el!.clientWidth
      const h = el!.clientHeight
      renderer.setSize(w, h, false)
      camera.aspect = w / h
      camera.updateProjectionMatrix()
    }
    const ro = new ResizeObserver(resize)
    ro.observe(el)
    resize()

    // Pasar el mouse por encima: el planeta más cercano al rayo.
    const ray = new THREE.Raycaster()
    ray.params.Points = { threshold: 0.12 }
    const ndc = new THREE.Vector2()
    function onMove(e: PointerEvent) {
      const r = renderer.domElement.getBoundingClientRect()
      ndc.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1)
      ray.setFromCamera(ndc, camera)
      const hits = ray.intersectObject(points)
      if (!hits.length) return setTip(null)
      const best = hits.reduce((a, b) => ((a.distanceToRay ?? 9) < (b.distanceToRay ?? 9) ? a : b))
      const i = idx[best.index!]
      setTip({ x: e.clientX - r.left, y: e.clientY - r.top, name: population!.pl_name[i], rarity: population!.rarity?.[i] ?? null })
    }
    renderer.domElement.addEventListener("pointermove", onMove)
    renderer.domElement.addEventListener("pointerleave", () => setTip(null))

    let raf = 0
    const clock = new THREE.Clock()
    function loop() {
      mat.uniforms.time.value = clock.getElapsedTime()
      controls.update()
      renderer.render(scene, camera)
      raf = requestAnimationFrame(loop)
    }
    loop()

    return () => {
      cancelAnimationFrame(raf)
      ro.disconnect()
      controls.dispose()
      geo.dispose()
      mat.dispose()
      renderer.dispose()
      renderer.domElement.remove()
    }
  }, [population])

  const rareCount = population?.rarity?.filter((r) => r != null && r >= RARE).length
  return (
    <div className="galaxy" ref={box}>
      {!population && <p className="galaxy-wait">Cargando el catálogo…</p>}
      {tip && (
        <div className="galaxy-tip" style={{ left: tip.x, top: tip.y }}>
          <b>{tip.name}</b>
          {tip.rarity != null ? `más raro que el ${fmt(tip.rarity * 100, 1)}% del catálogo` : "dato dudoso: sin rareza"}
        </div>
      )}
      {population && (
        <p className="galaxy-legend">
          <span>
            <span className="dot" style={{ background: "#f0559a", boxShadow: "0 0 8px #f0559a" }} />
            los {rareCount ? fmt(rareCount, 0) : ""} más raros
          </span>
          <span>
            <span className="dot" style={{ background: "#f4ead2" }} />
            cada punto es un planeta real
          </span>
          <span>ancho: período · alto: radio · fondo: temperatura · arrastrá para girar</span>
        </p>
      )}
    </div>
  )
}
