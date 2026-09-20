import { type NextRequest, NextResponse } from "next/server"

const BACKEND = process.env.BACKEND_URL ?? "http://127.0.0.1:8000"

export async function POST(req: NextRequest) {
  const body = await req.json()
  const { message, thread_id } = body as {
    message: string
    thread_id?: string
  }

  try {
    const res = await fetch(`${BACKEND}/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message, thread_id: thread_id ?? "" }),
    })

    if (!res.ok) {
      return NextResponse.json(
        { error: "Error conectando con el agente" },
        { status: 502 },
      )
    }

    return NextResponse.json(await res.json())
  } catch {
    return NextResponse.json(
      { error: "No se pudo conectar con el backend" },
      { status: 503 },
    )
  }
}
