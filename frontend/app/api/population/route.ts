import { NextResponse } from "next/server"

const BACKEND = process.env.BACKEND_URL ?? "http://127.0.0.1:8000"

// La población no cambia mientras corre el backend: el navegador puede
// guardarla una hora en vez de pedir 270 KB en cada recarga.
export async function GET() {
  try {
    const res = await fetch(`${BACKEND}/population`, { cache: "no-store" })
    if (!res.ok) return NextResponse.json({ error: "backend" }, { status: 502 })
    return NextResponse.json(await res.json(), {
      headers: { "Cache-Control": "private, max-age=3600" },
    })
  } catch {
    return NextResponse.json({ error: "sin conexión con el backend" }, { status: 503 })
  }
}
