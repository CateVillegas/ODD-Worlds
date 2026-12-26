"use client"

import { useEffect, useRef } from "react"
import * as THREE from "three"

// Ilustración del planeta, no una imagen: nadie fotografió su superficie.
// Lo que sí sale de los datos: el color (temperatura de equilibrio), el
// tamaño en el recuadro (radio, en escala log) y el tipo de textura
// (bandas si es gaseoso, manchas si es chico). La ficha lo dice al pie.

type Palette = [string, string, string]

function palette(teq: number | null): Palette {
  // [oscuro, claro, brillo]: mucho contraste entre los dos primeros para que
  // la textura se lea (con dos tonos parecidos queda una bola lisa).
  if (teq == null) return ["#2f2a6e", "#a59cf0", "#e6e1ff"]
  if (teq < 250) return ["#3b4ab8", "#d6e6ff", "#ffffff"] // helado
  if (teq < 700) return ["#123a8c", "#3fae8f", "#f2f6ff"] // templado: océano, tierra, nubes
  if (teq < 1500) return ["#6e2a12", "#f0a35e", "#ffe2b8"] // caliente: desierto
  return ["#2a0710", "#ff5a36", "#ffd27a"] // abrasador: roca oscura con lava
}

// Ruido de valor con octavas: suficiente para nubes y bandas, sin librerías.
function makeNoise(seed: number) {
  const rnd = (x: number, y: number) => {
    const s = Math.sin(x * 127.1 + y * 311.7 + seed * 74.7) * 43758.5453
    return s - Math.floor(s)
  }
  const smooth = (t: number) => t * t * (3 - 2 * t)
  const value = (x: number, y: number) => {
    const xi = Math.floor(x)
    const yi = Math.floor(y)
    const xf = smooth(x - xi)
    const yf = smooth(y - yi)
    const a = rnd(xi, yi)
    const b = rnd(xi + 1, yi)
    const c = rnd(xi, yi + 1)
    const d = rnd(xi + 1, yi + 1)
    return a + (b - a) * xf + (c - a) * yf + (a - b - c + d) * xf * yf
  }
  return (x: number, y: number) => {
    let f = 0
    let amp = 0.5
    let fr = 1
    for (let o = 0; o < 5; o++) {
      f += amp * value(x * fr, y * fr)
      amp *= 0.5
      fr *= 2
    }
    return f
  }
}

function texture(radius: number | null, teq: number | null, seed: number) {
  const W = 512
  const H = 256
  const c = document.createElement("canvas")
  c.width = W
  c.height = H
  const g = c.getContext("2d")!
  const img = g.createImageData(W, H)
  const [a, b, hi] = palette(teq).map((h) => new THREE.Color(h))
  const gas = (radius ?? 1) > 4
  const noise = makeNoise(seed)
  const col = new THREE.Color()
  for (let y = 0; y < H; y++)
    for (let x = 0; x < W; x++) {
      const u = x / W
      const v = y / H
      let t: number
      if (gas) {
        // Bandas horizontales deformadas por turbulencia, como un gigante gaseoso.
        t = 0.5 + 0.5 * Math.sin(v * 22 + noise(u * 6, v * 3) * 5)
      } else {
        t = noise(u * 8, v * 4)
      }
      col.copy(a).lerp(b, t)
      if (!gas && t > 0.62) col.lerp(hi, (t - 0.62) * 2.2) // nubes o hielo
      const k = (y * W + x) * 4
      img.data[k] = col.r * 255
      img.data[k + 1] = col.g * 255
      img.data[k + 2] = col.b * 255
      img.data[k + 3] = 255
    }
  g.putImageData(img, 0, 0)
  const tex = new THREE.CanvasTexture(c)
  tex.colorSpace = THREE.SRGBColorSpace
  return tex
}

const ATMO_VERT = /* glsl */ `
  varying vec3 vNormal;
  void main() {
    vNormal = normalize(normalMatrix * normal);
    gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
  }
`
const ATMO_FRAG = /* glsl */ `
  uniform vec3 glow;
  varying vec3 vNormal;
  void main() {
    float i = pow(0.68 - dot(vNormal, vec3(0.0, 0.0, 1.0)), 3.0);
    gl_FragColor = vec4(glow, 1.0) * i * 0.8;
  }
`

export function PlanetOrb({ name, radius, teq }: { name: string; radius: number | null; teq: number | null }) {
  const box = useRef<HTMLDivElement>(null)

  useEffect(() => {
    const el = box.current
    if (!el) return
    const still = window.matchMedia("(prefers-reduced-motion: reduce)").matches
    const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true })
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2))
    renderer.setSize(el.clientWidth, el.clientHeight, false)
    el.prepend(renderer.domElement)
    const scene = new THREE.Scene()
    const camera = new THREE.PerspectiveCamera(35, 1, 0.1, 50)
    camera.position.z = 4.2

    // Tamaño: log del radio, de un planeta tipo Marte a un júpiter inflado.
    const s = Math.max(0.55, Math.min(1.15, 0.72 + 0.3 * Math.log10(radius ?? 1)))
    let seed = 0
    for (const ch of name) seed = (seed * 31 + ch.charCodeAt(0)) % 997
    const map = texture(radius, teq, seed)
    const hot = (teq ?? 0) >= 1500
    const planet = new THREE.Mesh(
      new THREE.SphereGeometry(s, 64, 64),
      new THREE.MeshStandardMaterial({ map, roughness: 0.9, emissive: hot ? new THREE.Color("#ff3d5a") : new THREE.Color(0), emissiveIntensity: hot ? 0.1 : 0 }),
    )
    planet.rotation.z = 0.25
    const glow = new THREE.Color(palette(teq)[1])
    const atmo = new THREE.Mesh(
      new THREE.SphereGeometry(s * 1.12, 64, 64),
      new THREE.ShaderMaterial({ vertexShader: ATMO_VERT, fragmentShader: ATMO_FRAG, uniforms: { glow: { value: glow } }, side: THREE.BackSide, blending: THREE.AdditiveBlending, transparent: true }),
    )
    scene.add(planet, atmo)
    // Luz de su estrella desde la izquierda: medio planeta en sombra, como en las fotos de sondas.
    const sun = new THREE.DirectionalLight("#fff4e8", 4.6)
    sun.position.set(-3, 1.2, 2)
    scene.add(sun, new THREE.AmbientLight("#6b5cff", 0.12))

    let raf = 0
    function loop() {
      planet.rotation.y += 0.004
      renderer.render(scene, camera)
      if (!still) raf = requestAnimationFrame(loop)
    }
    loop()
    return () => {
      cancelAnimationFrame(raf)
      map.dispose()
      renderer.dispose()
      renderer.domElement.remove()
    }
  }, [name, radius, teq])

  return <div className="orb" ref={box} role="img" aria-label={`Ilustración de ${name}`} />
}
