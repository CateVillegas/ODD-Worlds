import type { Metadata, Viewport } from "next"
import { Cormorant_Garamond, IBM_Plex_Mono, IBM_Plex_Sans, Urbanist } from "next/font/google"
import "./globals.css"

// Urbanist (geométrica, fina en grande) para títulos y nombres de planetas:
// el tono de ciencia ficción sin perder legibilidad. Plex Sans para la
// interfaz y Plex Mono para números que se comparan en columna.
// next/font las descarga al compilar y las sirve desde el propio servidor:
// en uso no hay pedidos a Google.
// Cormorant (serif de alto contraste) solo para los títulos grandes: el
// tono de relato que tienen las referencias de fantasía, sin usarla en
// datos, donde una serif fina se lee peor.
const cormorant = Cormorant_Garamond({ subsets: ["latin"], weight: ["300", "400", "500"], style: ["normal", "italic"], variable: "--font-cormorant", display: "swap" })
const urbanist = Urbanist({ subsets: ["latin"], variable: "--font-urbanist", display: "swap" })
const plexSans = IBM_Plex_Sans({ subsets: ["latin"], variable: "--font-plex-sans", display: "swap" })
const plexMono = IBM_Plex_Mono({ subsets: ["latin"], weight: ["400", "500"], variable: "--font-plex-mono", display: "swap" })

export const metadata: Metadata = {
  title: "Odd Worlds — exoplanetas raros que todavía nadie pidió mirar",
  description:
    "Encuentra los exoplanetas estadísticamente raros del NASA Exoplanet Archive, explica en qué son raros, marca los datos dudosos y recomienda los observables que el JWST no tiene en agenda.",
}

export const viewport: Viewport = { colorScheme: "dark", themeColor: "#05041a" }

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="es" className={`${cormorant.variable} ${urbanist.variable} ${plexSans.variable} ${plexMono.variable}`}>
      <body>{children}</body>
    </html>
  )
}
