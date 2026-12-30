"""Search and answers of the whole RAG, measured apart. Tasks of E7.3, 4, 6, 7, 8 must be ready.

Usage: uv run python E7/8/evaluate.py [main|strong]          the saved answers are used
       uv run python E7/8/evaluate.py [main|strong] run      ask the model again, 38 questions, 10-15 minutes
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from parts import QUESTIONS, is_right, load  # noqa: E402

role = "strong" if "strong" in sys.argv else "main"
file = HERE / f"answers_{role}.json"
if "run" in sys.argv:
    from pipeline import Rag
    rag, saved = Rag(role), []
    for q in QUESTIONS:
        saved.append({"id": q["id"], **rag.answer(q["question"])})
        print(f"{'+' if is_right(q, saved[-1]['answer']) else '-'} {q['question']} → {saved[-1]['answer'][:150]!r} {saved[-1]['reason']}", flush=True)
    file.write_text(json.dumps(saved, ensure_ascii=False, indent=1), encoding="utf-8")
answers = {a["id"]: a for a in json.loads(file.read_text(encoding="utf-8"))}
rows = [{"question": q["question"], "kind": q["kind"], "evidence": q["evidence"], "found": [f["text"] for f in answers[q["id"]]["found"]],
         "right": is_right(q, answers[q["id"]]["answer"])} for q in QUESTIONS]
task = load(8)
print(f"\n{role}:", {k: round(v, 2) if isinstance(v, float) else v for k, v in task.report(rows).items()})
for q, row in zip(QUESTIONS, rows):
    if not row["right"]:
        a = answers[q["id"]]
        print(f"  найдено: {task.retrieved(row)} | {q['question']} → {a['answer'][:170]!r} | верно: {q['answer']}")
decide = load(7)
print("\nЧто увидит клиент:", {k: None if v is None else round(v, 2) for k, v in decide.rates(
    [{"has_answer": bool(q["doc"]), "shown": answers[q["id"]]["show"], "right": row["right"]} for q, row in zip(QUESTIONS, rows)]).items()})
for q, row in zip(QUESTIONS, rows):
    a = answers[q["id"]]
    if a["show"] and not row["right"]:
        print("  показана ошибка:", q["question"], "→", a["answer"][:150])
    if not a["show"] and row["right"] and q["doc"]:
        print("  зря скрыт верный:", q["question"], "|", a["reason"])
