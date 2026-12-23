"""¿La búsqueda de la KB encuentra lo que tiene que encontrar?

    python -m experiments.retrieval            # KB actual → reports/retrieval.*
    python -m experiments.retrieval --tag v1   # → reports/retrieval_v1.*

Corre las consultas etiquetadas de evals/retrieval.jsonl contra la KB y
mide, sobre los 5 fragmentos que recibe el LLM:
  - hit@5: ¿apareció al menos un fragmento relevante?
  - recall@5: ¿qué fracción de los relevantes apareció?
  - MRR@5: 1/posición del primer relevante (0 si no aparece).

Además reporta cuántos fragmentos superan el largo máximo del modelo de
embeddings (lo que excede se trunca y no entra en el vector).

Las etiquetas son (fuente, sección). Para columnas se compara el nombre sin
la marca "†" que trae la tabla del archivo.
"""

from __future__ import annotations

import json
import sys
from collections import defaultdict

import numpy as np

from experiments._io import write
from odd_worlds.kb import search as kb
from odd_worlds.paths import ROOT

CASES = ROOT / "evals" / "retrieval.jsonl"
K = 5


def _key(source: str, section: str) -> tuple[str, str]:
    return source, section.replace("†", "").strip()


def main(tag: str | None):
    cases = [json.loads(line) for line in CASES.read_text(encoding="utf-8").splitlines() if line.strip()]
    chunks, _, _, model = kb.load()

    rows = []
    for c in cases:
        hits = kb.search(c["query"], k=K)
        got = [_key(s, sec) for s, sec in zip(hits["source"], hits["section"])]
        relevant = {_key(r["source"], r["section"]) for r in c["relevant"]}
        ranks = [i for i, g in enumerate(got, 1) if g in relevant]
        rows.append({
            "query": c["query"], "kind": c["kind"],
            "hit": bool(ranks),
            "recall": len(relevant & set(got)) / len(relevant),
            "rr": 1 / ranks[0] if ranks else 0.0,
            "top": [f"{s} — {sec}" for s, sec in got],
        })

    tok = model.tokenizer
    n_tokens = [len(tok(t)["input_ids"]) for t in chunks["text"]]
    truncated = int(sum(n > model.max_seq_length for n in n_tokens))

    def agg(rs):
        return {"n": len(rs),
                "hit@5": round(float(np.mean([r["hit"] for r in rs])), 2),
                "recall@5": round(float(np.mean([r["recall"] for r in rs])), 2),
                "mrr@5": round(float(np.mean([r["rr"] for r in rs])), 2)}

    by_kind = defaultdict(list)
    for r in rows:
        by_kind[r["kind"]].append(r)
    summary = {"total": agg(rows), **{k: agg(v) for k, v in sorted(by_kind.items())}}
    kb_info = {"chunks": len(chunks), "by_kind": chunks["kind"].value_counts().to_dict(),
               "max_seq_length": model.max_seq_length, "truncated_chunks": truncated}
    print(json.dumps({"kb": kb_info, "summary": summary}, ensure_ascii=False, indent=1))

    md = [f"# Búsqueda en la KB{' (' + tag + ')' if tag else ''}\n",
          f"{len(rows)} consultas etiquetadas (evals/retrieval.jsonl) · top {K} · "
          f"{kb_info['chunks']} fragmentos ({', '.join(f'{k}: {v}' for k, v in kb_info['by_kind'].items())}) · "
          f"fragmentos más largos que el modelo de embeddings ({kb_info['max_seq_length']} tokens): "
          f"{kb_info['truncated_chunks']}\n",
          "| grupo | consultas | hit@5 | recall@5 | MRR@5 |", "|---|---|---|---|---|"]
    for k, v in summary.items():
        md.append(f"| {k} | {v['n']} | {v['hit@5']} | {v['recall@5']} | {v['mrr@5']} |")
    md += ["\n## Consultas sin ningún relevante en el top 5\n"]
    misses = [r for r in rows if not r["hit"]]
    md += [f"- **{r['query']}** → recibió: {'; '.join(r['top'][:3])}…" for r in misses] or ["(ninguna)"]

    name = f"retrieval_{tag}" if tag else "retrieval"
    command = "python -m experiments.retrieval" + (f" --tag {tag}" if tag else "")
    write(name, {"k": K, "kb": kb_info, "summary": summary, "rows": rows}, "\n".join(md) + "\n", command)


if __name__ == "__main__":
    tag = sys.argv[sys.argv.index("--tag") + 1] if "--tag" in sys.argv else None
    main(tag)
