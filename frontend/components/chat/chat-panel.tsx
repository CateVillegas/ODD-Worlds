"use client"

import { useCallback, useEffect, useRef, useState } from "react"
import { ArrowUp, Orbit, RefreshCw, Sparkles, TriangleAlert } from "lucide-react"
import { Button } from "@/components/ui/button"
import { MessageContent } from "@/components/chat/message-content"
import type { Conversation, Message } from "@/components/chat/types"

const suggestions = [
  "Que exoplanetas estan en la zona habitable?",
  "Como funciona el metodo de transito?",
  "Buscame los mundos mas raros",
  "Que tipos de planetas existen?",
]

function useOrbitChat(
  conversationId: string,
  threadId: string,
  initialMessages: Message[],
  onThreadId: (id: string, tid: string) => void,
) {
  const [messages, setMessages] = useState<Message[]>(initialMessages)
  const [status, setStatus] = useState<"idle" | "submitted" | "error">("idle")
  const [error, setError] = useState<Error | null>(null)
  const tid = useRef(threadId)

  const sendMessage = useCallback(
    async (text: string) => {
      const userMsg: Message = {
        id: crypto.randomUUID(),
        role: "user",
        content: text,
      }
      setMessages((prev) => [...prev, userMsg])
      setStatus("submitted")
      setError(null)

      try {
        const res = await fetch("/api/chat", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ message: text, thread_id: tid.current }),
        })

        if (!res.ok) throw new Error(`Error ${res.status}`)

        const data = await res.json()
        tid.current = data.thread_id ?? tid.current
        onThreadId(conversationId, tid.current)

        const assistantMsg: Message = {
          id: crypto.randomUUID(),
          role: "assistant",
          content: data.answer,
        }
        setMessages((prev) => [...prev, assistantMsg])
        setStatus("idle")
      } catch (e) {
        setError(e instanceof Error ? e : new Error("Error desconocido"))
        setStatus("error")
      }
    },
    [conversationId, onThreadId],
  )

  const regenerate = useCallback(() => {
    const lastUser = [...messages].reverse().find((m) => m.role === "user")
    if (!lastUser) return
    setMessages((prev) => {
      const idx = prev.lastIndexOf(prev.findLast((m) => m.role === "assistant")!)
      return idx >= 0 ? prev.slice(0, idx) : prev
    })
    sendMessage(lastUser.content)
  }, [messages, sendMessage])

  return { messages, sendMessage, status, error, regenerate }
}

export function ChatPanel({
  conversation,
  onMessagesChange,
  onThreadId,
}: {
  conversation: Conversation
  onMessagesChange: (id: string, messages: Message[]) => void
  onThreadId: (id: string, threadId: string) => void
}) {
  const { messages, sendMessage, status, error, regenerate } = useOrbitChat(
    conversation.id,
    conversation.threadId,
    conversation.messages,
    onThreadId,
  )
  const [input, setInput] = useState("")
  const scrollRef = useRef<HTMLDivElement>(null)
  const busy = status === "submitted"

  useEffect(() => {
    onMessagesChange(conversation.id, messages)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [messages])

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" })
  }, [messages, status])

  function submit(text: string) {
    const value = text.trim()
    if (!value || busy) return
    sendMessage(value)
    setInput("")
  }

  const empty = messages.length === 0

  return (
    <div className="flex h-full flex-col">
      <div ref={scrollRef} className="scroll-slim flex-1 overflow-y-auto">
        <div className="mx-auto w-full max-w-3xl px-4 py-6 sm:px-6">
          {empty ? (
            <div className="flex flex-col items-center gap-6 py-10 text-center sm:py-16">
              <span className="flex size-16 items-center justify-center rounded-2xl bg-primary/15 ring-1 ring-primary/30">
                <Orbit className="size-8 text-primary" />
              </span>
              <div className="space-y-2">
                <h1 className="text-balance font-display text-2xl font-semibold sm:text-3xl">
                  Hablá con <span className="text-primary text-glow">ORBIT</span>
                </h1>
                <p className="mx-auto max-w-md text-pretty text-sm leading-relaxed text-muted-foreground">
                  Tu especialista en exoplanetas. Preguntá sobre mundos confirmados del archivo de
                  la NASA: composición, descubrimiento, habitabilidad y más.
                </p>
              </div>
              <div className="grid w-full max-w-xl gap-2 sm:grid-cols-2">
                {suggestions.map((s) => (
                  <button
                    key={s}
                    onClick={() => submit(s)}
                    className="group flex items-center gap-2.5 rounded-xl border border-border/70 bg-card/60 px-3.5 py-3 text-left text-sm text-foreground/85 backdrop-blur-sm transition-colors hover:border-primary/40 hover:bg-card"
                  >
                    <Sparkles className="size-4 shrink-0 text-primary/80" />
                    <span className="text-pretty">{s}</span>
                  </button>
                ))}
              </div>
            </div>
          ) : (
            <div className="space-y-6">
              {messages.map((m) => {
                if (m.role === "user") {
                  return (
                    <div key={m.id} className="flex justify-end">
                      <div className="max-w-[85%] rounded-2xl rounded-br-md bg-primary px-4 py-2.5 text-sm leading-relaxed text-primary-foreground">
                        {m.content}
                      </div>
                    </div>
                  )
                }
                return (
                  <div key={m.id} className="flex gap-3">
                    <span className="mt-0.5 flex size-8 shrink-0 items-center justify-center rounded-lg bg-primary/15 ring-1 ring-primary/25">
                      <Orbit className="size-4 text-primary" />
                    </span>
                    <div className="min-w-0 flex-1 pt-0.5">
                      <MessageContent text={m.content} />
                    </div>
                  </div>
                )
              })}
              {status === "submitted" && (
                <div className="flex gap-3">
                  <span className="mt-0.5 flex size-8 shrink-0 items-center justify-center rounded-lg bg-primary/15 ring-1 ring-primary/25">
                    <Orbit className="size-4 animate-pulse text-primary" />
                  </span>
                  <div className="pt-2">
                    <ThinkingDots />
                  </div>
                </div>
              )}
              {status === "error" && (
                <div className="flex items-start gap-3 rounded-xl border border-destructive/30 bg-destructive/10 px-4 py-3">
                  <TriangleAlert className="mt-0.5 size-4 shrink-0 text-destructive" />
                  <div className="flex-1 text-sm text-foreground/90">
                    <p className="font-medium">No pude contactar al agente.</p>
                    <p className="mt-0.5 text-xs text-muted-foreground">
                      {error?.message || "Ocurrió un error de conexión."}
                    </p>
                  </div>
                  <Button size="sm" variant="secondary" onClick={() => regenerate()}>
                    <RefreshCw className="size-3.5" />
                    Reintentar
                  </Button>
                </div>
              )}
            </div>
          )}
        </div>
      </div>

      <div className="border-t border-border/60 bg-background/40 px-4 py-3 backdrop-blur-sm sm:px-6">
        <form
          onSubmit={(e) => {
            e.preventDefault()
            submit(input)
          }}
          className="mx-auto flex w-full max-w-3xl items-end gap-2 rounded-2xl border border-border/70 bg-card/70 p-2 pl-4 backdrop-blur-sm focus-within:border-primary/50"
        >
          <textarea
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => {
              if (
                e.key === "Enter" &&
                !e.shiftKey &&
                !e.nativeEvent.isComposing &&
                e.keyCode !== 229
              ) {
                e.preventDefault()
                submit(input)
              }
            }}
            rows={1}
            placeholder="Preguntá sobre cualquier exoplaneta…"
            className="scroll-slim max-h-40 min-h-[24px] flex-1 resize-none bg-transparent py-1.5 text-sm leading-relaxed text-foreground outline-none placeholder:text-muted-foreground"
          />
          <Button type="submit" size="icon-lg" disabled={!input.trim() || busy} aria-label="Enviar">
            <ArrowUp className="size-4" />
          </Button>
        </form>
        <p className="mx-auto mt-2 max-w-3xl text-center text-[11px] text-muted-foreground">
          ORBIT puede cometer errores. Verificá los datos en la pestaña Dataset.
        </p>
      </div>
    </div>
  )
}

function ThinkingDots() {
  return (
    <div className="flex items-center gap-1" aria-label="ORBIT está pensando">
      {[0, 150, 300].map((d) => (
        <span
          key={d}
          className="size-1.5 animate-bounce rounded-full bg-primary/70"
          style={{ animationDelay: `${d}ms` }}
        />
      ))}
    </div>
  )
}
