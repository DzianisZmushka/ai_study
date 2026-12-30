"""Your metrics on three searches. 40 questions. About 40 seconds. Tasks of E6.3, E6.5, E6.6, E6.8 must be ready.

Usage: uv run python E6/8/measure.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from parts import QUESTIONS, by_meaning, by_words, load  # noqa: E402

meaning, words, fusion, task = by_meaning(), by_words(), load(6), load(8)
searches = {"по смыслу": meaning, "по словам": words,
            "вместе": lambda query, n: fusion.hybrid(query, [meaning, words], n)}
for name, search in searches.items():
    rows = [{"kind": q["kind"], "found": search(q["question"], 10), "right": set(q["right"])} for q in QUESTIONS]
    recalls = {k: task.report(rows, k) for k in (1, 3, 5, 10)}
    print(f"{name:<10} " + "  ".join(f"recall@{k} {r['всего']:.2f}" for k, r in recalls.items()),
          f" MRR {task.mrr([(r['found'], r['right']) for r in rows]):.2f}",
          "  recall@3 по видам:", {kind: round(v, 2) for kind, v in recalls[3].items() if kind != "всего"})
