import { type NextRequest, NextResponse } from "next/server"

const BACKEND = process.env.BACKEND_URL ?? "http://127.0.0.1:8000"

// Filtros editados a mano: el backend corre el análisis sin LLM.
export async function POST(req: NextRequest) {
  const { filters, thread_id } = (await req.json()) as { filters: unknown[]; thread_id?: string }
  try {
    const res = await fetch(`${BACKEND}/analyze`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ filters, thread_id: thread_id ?? "" }),
    })
    if (res.status === 422) return NextResponse.json({ error: "Filtros inválidos" }, { status: 422 })
    if (!res.ok) return NextResponse.json({ error: "Error en el análisis" }, { status: 502 })
    return NextResponse.json(await res.json())
  } catch {
    return NextResponse.json({ error: "No se pudo conectar con el backend" }, { status: 503 })
  }
}
