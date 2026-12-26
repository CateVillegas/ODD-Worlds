"use client"

import type { Population } from "@/lib/types"
import { fmt } from "@/lib/format.mjs"
import { Logo } from "@/components/logo"

// La navegación separa usar de entender. Quien llega quiere probar, no leer:
// "Explorar" es la herramienta; lo demás son páginas a las que se va solo si
// aparece una duda. Por eso las explicaciones no están en la portada.
// "La historia" va segunda: para quien quiere entender de qué se trata antes
// de usarlo, contado con imágenes en vez de con párrafos.
export type View = "explorar" | "historia" | "ideas" | "guia" | "datos"

// Numeradas y sin íconos genéricos: se lee como el índice de una publicación.
const ITEMS: { id: View; label: string }[] = [
  { id: "explorar", label: "Explorar" },
  { id: "historia", label: "La historia" },
  { id: "ideas", label: "Ideas para preguntar" },
  { id: "guia", label: "Cómo leer los resultados" },
  { id: "datos", label: "Los datos" },
]

export function Sidebar({
  view,
  onView,
  population,
  canReset,
  busy,
  onReset,
}: {
  view: View
  onView: (v: View) => void
  population: Population | null
  canReset: boolean
  busy: boolean
  onReset: () => void
}) {
  return (
    <nav className="side" aria-label="Secciones">
      <button className="brand-btn" onClick={() => onView("explorar")} aria-label="Odd Worlds, ir al inicio">
        <Logo />
      </button>
      <div className="nav">
        {ITEMS.map((it, i) => (
          <button key={it.id} aria-current={view === it.id ? "page" : undefined} onClick={() => onView(it.id)}>
            <span className="nav-n">{String(i + 1).padStart(2, "0")}</span>
            {it.label}
          </button>
        ))}
      </div>
      <div className="side-foot">
        {canReset && (
          <button className="btn" onClick={onReset} disabled={busy}>
            Nueva sesión
          </button>
        )}
        <span className="stamp">
          NASA Exoplanet Archive
          {population?.catalog.downloaded_utc && (
            <>
              <br />
              descargado {population.catalog.downloaded_utc.slice(0, 10)}
            </>
          )}
          {population && (
            <>
              <br />
              {fmt(population.pl_name.length, 0)} planetas con datos completos
            </>
          )}
        </span>
      </div>
    </nav>
  )
}
