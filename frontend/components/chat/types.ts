export type Message = {
  id: string
  role: "user" | "assistant"
  content: string
}

export type Conversation = {
  id: string
  title: string
  messages: Message[]
  createdAt: number
  threadId: string
}

export function deriveTitle(messages: Message[]): string | null {
  const firstUser = messages.find((m) => m.role === "user")
  if (!firstUser) return null
  const text = firstUser.content
  if (!text) return null
  return text.length > 42 ? text.slice(0, 42).trimEnd() + "…" : text
}
