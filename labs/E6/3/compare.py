"""Which embedding model finds the right article? 60 articles, 40 questions. Your task.py is used. About 2 minutes.

Usage: uv run python E6/3/compare.py
"""
import importlib.util
import json
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from common.llm import embed  # noqa: E402

spec = importlib.util.spec_from_file_location("task", HERE / "task.py")
task = importlib.util.module_from_spec(spec)
spec.loader.exec_module(task)
docs = json.loads((HERE.parent / "docs.json").read_text(encoding="utf-8"))
questions = json.loads((HERE.parent / "questions.json").read_text(encoding="utf-8"))
texts = [f"{d['title']}. {d['text']}" for d in docs]
VARIANTS = [
    ("embed, без префикса", "embed", "", ""),
    ("embed, с префиксом", "embed", "Instruct: Given a question of a customer, find the article that answers it\nQuery:", ""),
    ("embed_small, без префикса", "embed_small", "", ""),
    ("embed_small, с префиксом", "embed_small", "task: search result | query: ", "title: none | text: "),
]
for title, model, query_prefix, doc_prefix in VARIANTS:
    embed(["привет"], model)  # load the model
    embedder = task.Embedder(lambda part: embed(part, model), query_prefix, doc_prefix)
    started = time.perf_counter()
    matrix = embedder.docs(texts)
    build = time.perf_counter() - started
    started, found = time.perf_counter(), []
    for q in questions:
        order = np.argsort(-(matrix @ embedder.query(q["question"])))
        best = [docs[i]["id"] for i in order[:3]]
        found.append((q["kind"], best[0] in q["right"], bool(set(best) & set(q["right"]))))
    seconds = (time.perf_counter() - started) / len(questions)
    kinds = "  ".join(f"{k}: {sum(f for kk, f, _ in found if kk == k)}/{sum(kk == k for kk, *_ in found)}" for k in ("смысл", "код", "точно"))
    print(f"{title:<27} чисел {matrix.shape[1]}, статьи {build:.1f} с, вопрос {seconds * 1000:.0f} мс | "
          f"первая верна {sum(f for _, f, _ in found)} из 40 ({kinds}), в первых трёх {sum(t for *_, t in found)}")
