import type { Metadata, Viewport } from "next"
import { IBM_Plex_Mono, IBM_Plex_Sans, Newsreader } from "next/font/google"
import "./globals.css"

// Serif para títulos y nombres de planetas (como en una revista científica),
// sans para la interfaz, mono para números que se comparan en columna.
// next/font las descarga al compilar y las sirve desde el propio servidor:
// en uso no hay pedidos a Google.
const newsreader = Newsreader({ subsets: ["latin"], variable: "--font-newsreader", display: "swap", style: ["normal", "italic"] })
const plexSans = IBM_Plex_Sans({ subsets: ["latin"], variable: "--font-plex-sans", display: "swap" })
const plexMono = IBM_Plex_Mono({ subsets: ["latin"], weight: ["400", "500"], variable: "--font-plex-mono", display: "swap" })

export const metadata: Metadata = {
  title: "Odd Worlds — exoplanetas raros que todavía nadie pidió mirar",
  description:
    "Encuentra los exoplanetas estadísticamente raros del NASA Exoplanet Archive, explica en qué son raros, marca los datos dudosos y recomienda los observables que el JWST no tiene en agenda.",
}

export const viewport: Viewport = { colorScheme: "light", themeColor: "#f5f2ea" }

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="es" className={`${newsreader.variable} ${plexSans.variable} ${plexMono.variable}`}>
      <body>{children}</body>
    </html>
  )
}
