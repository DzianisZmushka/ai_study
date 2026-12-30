"""Naive RAG on the documents of the company. Your task.py is used.

Usage: uv run python E7/1/rag.py "сколько стоит Nero 400"     one question, 10-20 seconds and the load of the documents
       uv run python E7/1/rag.py all                          38 questions, about 8 minutes, leave it in the background
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from parts import QUERY, QUESTIONS, ask, documents, embed, is_right, load  # noqa: E402

docs = {d["name"]: d["text"] for d in documents()}      # naive: everything, old and internal too


def embed_any(texts):
    return embed([QUERY + texts[0]] if len(texts) == 1 else texts)


rag = load(1).Rag(docs, embed_any, ask)
print("кусков:", len(rag.pieces))
if sys.argv[1:] != ["all"]:
    question = " ".join(sys.argv[1:]) or "сколько сейчас стоит Nero 400"
    for f in rag.find(question):
        print(f"  {f['score']:.2f} {f['doc']}: {f['text'][:90]!r}")
    print(rag.answer(question))
    raise SystemExit
good, started = {}, time.perf_counter()
for row in QUESTIONS:
    r = rag.answer(row["question"])
    ok = is_right(row, r["answer"])
    good.setdefault(row["kind"], []).append(ok)
    print(f"{'+' if ok else '-'} {row['question']} → {r['answer'][:160]!r} {r['sources']}", flush=True)
print({kind: f"{sum(v)}/{len(v)}" for kind, v in good.items()}, f"{(time.perf_counter() - started) / len(QUESTIONS):.1f} с на вопрос")
