"use client"

import type { Population } from "@/lib/types"
import { fmt } from "@/lib/format.mjs"

// La navegación separa usar de entender. Quien llega quiere probar, no leer:
// "Explorar" es la herramienta; lo demás son páginas a las que se va solo si
// aparece una duda. Por eso las explicaciones no están en la portada.
// "La historia" va segunda: para quien quiere entender de qué se trata antes
// de usarlo, contado con imágenes en vez de con párrafos.
export type View = "explorar" | "historia" | "ideas" | "guia" | "datos"

const ITEMS: { id: View; label: string; icon: React.ReactNode }[] = [
  {
    id: "explorar",
    label: "Explorar",
    icon: (
      <>
        <circle cx="12" cy="12" r="3" />
        <ellipse cx="12" cy="12" rx="10" ry="4" transform="rotate(-25 12 12)" />
      </>
    ),
  },
  {
    id: "historia",
    label: "La historia",
    icon: <path d="M12 2.5l2.2 6.3 6.3 2.2-6.3 2.2L12 19.5l-2.2-6.3L3.5 11l6.3-2.2Z" />,
  },
  {
    id: "ideas",
    label: "Ideas para preguntar",
    icon: <path d="M9 18h6M10 21h4M12 3a6 6 0 0 0-3.5 10.9c.6.5 1 1.2 1 2.1h5c0-.9.4-1.6 1-2.1A6 6 0 0 0 12 3Z" />,
  },
  {
    id: "guia",
    label: "Cómo leer los resultados",
    icon: (
      <>
        <path d="M4 5a2 2 0 0 1 2-2h13v16H6a2 2 0 0 0-2 2Z" />
        <path d="M4 21V5M9 8h6" />
      </>
    ),
  },
  {
    id: "datos",
    label: "Los datos",
    icon: (
      <>
        <ellipse cx="12" cy="5" rx="8" ry="3" />
        <path d="M4 5v6c0 1.7 3.6 3 8 3s8-1.3 8-3V5M4 11v6c0 1.7 3.6 3 8 3s8-1.3 8-3v-6" />
      </>
    ),
  },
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
      <button className="wordmark linkless" onClick={() => onView("explorar")}>
        <span className="mark" aria-hidden="true" />
        Odd Worlds
      </button>
      <div className="nav">
        {ITEMS.map((it) => (
          <button key={it.id} aria-current={view === it.id ? "page" : undefined} onClick={() => onView(it.id)}>
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" aria-hidden="true">
              {it.icon}
            </svg>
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
