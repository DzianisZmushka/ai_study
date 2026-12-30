"""A real reranker after the hybrid search. The first run downloads the model, 0.6 GB. About 3 minutes.

Usage: uv run --with fastembed python E6/7/compare.py
"""
import sys
import time
from pathlib import Path

from fastembed.rerank.cross_encoder import TextCrossEncoder

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from parts import QUESTIONS, TEXTS, by_meaning, by_words, load, show  # noqa: E402

model = TextCrossEncoder("BAAI/bge-reranker-v2-m3-int8")
searches, fusion, task = [by_meaning(), by_words()], load(6), load(7)


def score(query: str, texts: list[str]) -> list[float]:
    return list(model.rerank(query, texts))


started = time.perf_counter()
fast = [fusion.hybrid(q["question"], searches, k=20) for q in QUESTIONS]
show("гибридный", fast, (time.perf_counter() - started) / len(QUESTIONS) * 1000)
for top in (5, 10, 20):
    started = time.perf_counter()
    slow = [task.rerank(q["question"], ids, TEXTS, score, top=top) for q, ids in zip(QUESTIONS, fast)]
    show(f"+ реранкер, top {top}", slow, (time.perf_counter() - started) / len(QUESTIONS) * 1000)
print("\nЧто реранкер изменил на первом месте (top 20):")
for q, old, new in zip(QUESTIONS, fast, slow):
    if old[0] != new[0]:
        marks = [f"{'+' if i in q['right'] else '-'} {TEXTS[i].split('.')[0]}" for i in (old[0], new[0])]
        print(f"  {q['question']}: {marks[0]} → {marks[1]}")
print("\nОценка лучшей статьи: у вопросов из базы и у вопросов, на которые ответа в базе нет")
known = sorted(max(score(q["question"], [TEXTS[i] for i in ids[:10]])) for q, ids in zip(QUESTIONS, fast))
print("  есть ответ:", [round(x, 1) for x in known])
for question in ("какая сейчас погода в Москве", "ремонтируете ли вы холодильники", "сколько стоит Nero 900", "есть ли скидка пенсионерам"):
    ids = fusion.hybrid(question, searches, k=10)
    best = max(zip(score(question, [TEXTS[i] for i in ids]), ids))
    print(f"  нет ответа: {best[0]:.1f}  {question} → {TEXTS[best[1]].split('.')[0]}")
