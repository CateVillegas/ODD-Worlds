"use client"

import { useState } from "react"
import { splitLead } from "@/lib/lead.mjs"
import { AnswerText } from "@/components/answer-text"

// La lectura de ORBIT arriba de una tabla: las dos primeras oraciones, y el
// resto a un clic. Un bloque largo arriba de los datos abruma a quien llega
// por primera vez; el corte lo hace código (lib/lead.mjs), no el modelo.
export function Reading({ text }: { text: string }) {
  const [full, setFull] = useState(false)
  if (!text) return null
  const { lead, rest } = splitLead(text)
  return (
    <div className="reading">
      <p className="lead">{lead}</p>
      {rest && (
        <>
          {full && (
            <div className="prose">
              <AnswerText text={rest} />
            </div>
          )}
          <button className="linkgold more" onClick={() => setFull(!full)} aria-expanded={full}>
            {full ? "Leer menos" : "Leer la lectura completa"}
          </button>
        </>
      )}
    </div>
  )
}
