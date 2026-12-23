import { Fragment, type ReactNode } from "react"

// Formato mínimo para lo que redacta el modelo: párrafos, listas, **negrita**,
// `código` y links. Sin librería de markdown: el texto es corto y predecible,
// y no se interpreta HTML (lo que redacta el modelo nunca se inyecta crudo).
function inline(text: string): ReactNode[] {
  const nodes: ReactNode[] = []
  const re = /(\*\*[^*]+\*\*|`[^`]+`|https?:\/\/[^\s)]+)/g
  let last = 0
  let k = 0
  for (const m of text.matchAll(re)) {
    const i = m.index ?? 0
    if (i > last) nodes.push(<Fragment key={k++}>{text.slice(last, i)}</Fragment>)
    const t = m[0]
    if (t.startsWith("**")) nodes.push(<strong key={k++}>{t.slice(2, -2)}</strong>)
    else if (t.startsWith("`")) nodes.push(<code key={k++}>{t.slice(1, -1)}</code>)
    else
      nodes.push(
        <a key={k++} href={t} target="_blank" rel="noreferrer">
          {t.replace(/^https?:\/\//, "")}
        </a>,
      )
    last = i + t.length
  }
  if (last < text.length) nodes.push(<Fragment key={k++}>{text.slice(last)}</Fragment>)
  return nodes
}

export function AnswerText({ text }: { text: string }) {
  const blocks: ReactNode[] = []
  let list: { ordered: boolean; items: string[] } | null = null
  let k = 0
  const flush = () => {
    if (!list) return
    const items = list.items.map((it, i) => <li key={i}>{inline(it)}</li>)
    blocks.push(list.ordered ? <ol key={k++}>{items}</ol> : <ul key={k++}>{items}</ul>)
    list = null
  }
  for (const raw of text.split("\n")) {
    const line = raw.trimEnd()
    const bullet = line.match(/^\s*[-*•]\s+(.*)$/)
    const numbered = line.match(/^\s*\d+[.)]\s+(.*)$/)
    if (bullet || numbered) {
      const ordered = Boolean(numbered)
      if (list && list.ordered !== ordered) flush()
      list = list ?? { ordered, items: [] }
      list.items.push((bullet ?? numbered)![1])
    } else {
      flush()
      if (line.trim()) blocks.push(<p key={k++}>{inline(line)}</p>)
    }
  }
  flush()
  return <>{blocks}</>
}
