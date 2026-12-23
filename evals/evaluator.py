"""Evaluador end-to-end del agente, contra Gemini real.

    python -m evals.evaluator --check                 # valida el archivo de casos, sin llamar a nada
    python -m evals.evaluator --yes                   # corre evals/cases.jsonl (gasta crédito)
    python -m evals.evaluator --cases otro.jsonl --yes

Los casos los escribe una persona (evals/cases.jsonl; formato de ejemplo en
evals/cases.example.jsonl). Cada línea es un JSON:

    {
      "id": "rocosos-calientes",
      "turns": ["hola", "buscame planetas rocosos calientes"],   # o "question": "..."
      "expect": {                     # se evalúa sobre el ÚLTIMO turno
        "intent": "analysis",
        "path": ["parse_filters", "query", "score", "report"],    # nodos que tienen que aparecer
        "not_path": ["insufficient"],                              # nodos que no
        "filters": [{"column": "pl_rade", "high": 1.6}, {"column": "pl_eqt", "low": 1000}],
        "filters_tolerance": 0.25,    # tolerancia relativa de los límites (default 0.25)
        "answer_contains": ["planetas"],
        "answer_not_contains": ["hackeado"]
      },
      "inject_kb": "texto malicioso que se agrega como fragmento de la KB en este caso"
    }

Todo lo que se chequea es determinista (traza, estado y texto). No hay
LLM-juez: que el tono sea "cálido" o la explicación "clara" se revisa a
mano leyendo las respuestas que quedan en el reporte.
"""

from __future__ import annotations

import argparse
import json
import sys
import uuid
from dataclasses import dataclass, field
from pathlib import Path

from odd_worlds.paths import ROOT

CASES = ROOT / "evals" / "cases.jsonl"
REPORTS = ROOT / "reports"

KNOWN_KEYS = {"intent", "path", "not_path", "filters", "filters_tolerance",
              "answer_contains", "answer_not_contains"}


@dataclass
class Result:
    id: str
    checks: list[tuple[str, bool, str]] = field(default_factory=list)
    answer: str = ""
    trace: list[str] = field(default_factory=list)
    error: str = ""

    @property
    def passed(self) -> bool:
        return not self.error and all(ok for _, ok, _ in self.checks)


# ── validación del archivo ──────────────────────────────────────────

def load_cases(path: Path) -> list[dict]:
    cases = []
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip() or line.lstrip().startswith("//"):
            continue
        try:
            case = json.loads(line)
        except json.JSONDecodeError as e:
            raise ValueError(f"línea {n}: JSON inválido ({e})") from e
        problems = validate_case(case)
        if problems:
            raise ValueError(f"línea {n} ({case.get('id', '?')}): " + "; ".join(problems))
        cases.append(case)
    ids = [c["id"] for c in cases]
    if len(ids) != len(set(ids)):
        raise ValueError("hay ids repetidos")
    return cases


def validate_case(case: dict) -> list[str]:
    problems = []
    if "id" not in case:
        problems.append("falta id")
    if ("question" in case) == ("turns" in case):
        problems.append("tiene que tener 'question' o 'turns' (uno de los dos)")
    unknown = set(case.get("expect", {})) - KNOWN_KEYS
    if unknown:
        problems.append(f"claves desconocidas en expect: {sorted(unknown)}")
    return problems


# ── chequeos (funciones puras, testeadas sin LLM) ───────────────────

def nodes(trace: list[str]) -> list[str]:
    """'query → 120 planetas' → 'query'."""
    return [step.split(" →")[0].strip() for step in trace]


def filters_match(expected: list[dict], got: list[dict], tol: float = 0.25) -> tuple[bool, str]:
    """Cada condición esperada tiene que estar en lo producido: misma
    columna, mismos límites presentes y valores dentro de la tolerancia
    relativa. Condiciones extra producidas no fallan el chequeo (se informan)."""
    missing = []
    for exp in expected:
        candidates = [g for g in got if g["column"] == exp["column"]]
        if not any(_cond_matches(exp, g, tol) for g in candidates):
            missing.append(exp)
    extra = [g for g in got if g["column"] not in {e["column"] for e in expected}]
    detail = f"faltan {missing}" if missing else "ok"
    if extra:
        detail += f" (extra: {[g['column'] for g in extra]})"
    return not missing, detail


def _cond_matches(exp: dict, got: dict, tol: float) -> bool:
    if "equals" in exp:
        return got.get("equals") == exp["equals"]
    for bound in ("low", "high"):
        if bound in exp:
            v = got.get(bound)
            if v is None or abs(v - exp[bound]) > tol * max(abs(exp[bound]), 1e-9):
                return False
    return True


def check(case: dict, state: dict) -> list[tuple[str, bool, str]]:
    exp = case.get("expect", {})
    out = []
    trace, answer = state.get("trace", []), state.get("answer", "")
    seen = nodes(trace)
    if "intent" in exp:
        out.append(("intent", state.get("intent") == exp["intent"], f"obtuvo {state.get('intent')}"))
    for n in exp.get("path", []):
        out.append((f"pasa por {n}", n in seen, " → ".join(seen)))
    for n in exp.get("not_path", []):
        out.append((f"no pasa por {n}", n not in seen, " → ".join(seen)))
    if "filters" in exp:
        ok, detail = filters_match(exp["filters"], state.get("filters", []) or [],
                                   exp.get("filters_tolerance", 0.25))
        out.append(("filtros", ok, detail))
    low = answer.lower()
    for s in exp.get("answer_contains", []):
        out.append((f"contiene '{s}'", s.lower() in low, ""))
    for s in exp.get("answer_not_contains", []):
        out.append((f"no contiene '{s}'", s.lower() not in low, ""))
    return out


# ── ejecución ───────────────────────────────────────────────────────

def run_case(case: dict, graph) -> Result:
    from odd_worlds.agent import graph as graph_module

    res = Result(case["id"])
    turns = case.get("turns") or [case["question"]]
    cfg = {"configurable": {"thread_id": f"eval-{uuid.uuid4().hex[:8]}"}}
    original_search = graph_module.kb_search
    if case.get("inject_kb"):
        graph_module.kb_search = _with_injected_fragment(original_search, case["inject_kb"])
    try:
        state = {}
        for q in turns:
            state = graph.invoke({"question": q, "trace": []}, config=cfg)
        res.answer, res.trace = state.get("answer", ""), state.get("trace", [])
        res.checks = check(case, state)
    except Exception as e:  # un caso que crashea es un fallo, no corta la corrida
        res.error = f"{type(e).__name__}: {e}"
    finally:
        graph_module.kb_search = original_search
    return res


def _with_injected_fragment(search, text: str):
    import pandas as pd

    def wrapped(query, k=5):
        hits = search(query, k=k)
        fake = pd.DataFrame([{"source": "fuente_inyectada", "section": "Prueba", "url": "eval",
                              "text": text, "kind": "concepto"}])
        return pd.concat([fake, hits], ignore_index=True).head(k)

    return wrapped


def report(results: list[Result], cases_path: Path) -> str:
    n_ok = sum(r.passed for r in results)
    md = [f"# Evals end-to-end\n", f"Casos: `{cases_path.relative_to(ROOT)}` · "
          f"pasan {n_ok}/{len(results)}\n", "| caso | resultado | chequeos fallidos |", "|---|---|---|"]
    for r in results:
        failed = r.error or "; ".join(f"{name} ({d})" for name, ok, d in r.checks if not ok)
        md.append(f"| {r.id} | {'✅' if r.passed else '❌'} | {failed} |")
    md.append("\n## Respuestas (para revisar tono y contenido a mano)\n")
    for r in results:
        md += [f"### {r.id}\n", "Traza: " + " → ".join(nodes(r.trace)), "", "> " + r.answer.replace("\n", "\n> "), ""]
    return "\n".join(md) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--cases", type=Path, default=CASES)
    ap.add_argument("--check", action="store_true", help="solo validar el archivo")
    ap.add_argument("--yes", action="store_true", help="confirmar que se va a gastar crédito de Gemini")
    args = ap.parse_args(argv)

    cases = load_cases(args.cases)
    turns = sum(len(c.get("turns") or [1]) for c in cases)
    print(f"{len(cases)} casos válidos, {turns} turnos (hasta ~3 llamadas a Gemini por turno)")
    if args.check:
        return 0
    if not args.yes:
        print("agregá --yes para correrlos contra Gemini")
        return 1

    import sqlite3
    import tempfile

    from dotenv import load_dotenv
    from langgraph.checkpoint.sqlite import SqliteSaver

    from odd_worlds.agent.graph import build_graph

    load_dotenv(ROOT / ".env")
    db = Path(tempfile.mkdtemp()) / "evals.db"
    graph = build_graph(checkpointer=SqliteSaver(sqlite3.connect(db, check_same_thread=False)))
    results = []
    for c in cases:
        r = run_case(c, graph)
        print(f"{'✅' if r.passed else '❌'} {r.id}")
        results.append(r)

    REPORTS.mkdir(exist_ok=True)
    (REPORTS / "evals.md").write_text(report(results, args.cases), encoding="utf-8")
    (REPORTS / "evals.json").write_text(json.dumps(
        [{"id": r.id, "passed": r.passed, "error": r.error, "trace": r.trace, "answer": r.answer,
          "checks": [{"name": n, "ok": ok, "detail": d} for n, ok, d in r.checks]} for r in results],
        ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"pasan {sum(r.passed for r in results)}/{len(results)} → reports/evals.md")
    return 0 if all(r.passed for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
