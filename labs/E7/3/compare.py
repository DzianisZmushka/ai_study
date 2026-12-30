"""How to cut? 30 questions, five ways. Is the passage with the answer among the first k? No LLM, 3-4 minutes.

Usage: uv run python E7/3/compare.py
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from parts import QUESTIONS, embed, embed_query, load, public  # noqa: E402

chunk, docs = load(3).chunk, public()
rows = [q for q in QUESTIONS if q["doc"]]
queries = [embed_query(q["question"]) for q in rows]


def every(size: int, overlap: int = 0) -> list[tuple[str, str]]:
    step = size - overlap
    return [(d["name"], d["text"][i:i + size]) for d in docs for i in range(0, max(len(d["text"]) - overlap, 1), step)]


def headings(limit: int) -> list[tuple[str, str]]:
    return [(d["name"], piece) for d in docs for piece in chunk(d["title"], d["text"], limit)]


VARIANTS = {"весь документ": [(d["name"], d["text"]) for d in docs], "каждые 200 знаков": every(200), "каждые 500 знаков": every(500),
            "500, внахлёст 100": every(500, 100), "по заголовкам, до 300": headings(300), "по заголовкам, до 1000": headings(1000),
            "то же без пути": [(n, p.split("\n", 1)[1]) for n, p in headings(1000)]}
for name, pieces in VARIANTS.items():
    matrix = embed([text for _, text in pieces])
    places = []
    for q, query in zip(rows, queries):
        order = np.argsort(-(matrix @ query))
        right = [i for i, (doc, text) in enumerate(pieces) if doc == q["doc"] and q["evidence"] in text]
        places.append(min((int(np.flatnonzero(order == i)[0]) + 1 for i in right), default=0))
    size = sum(len(text) for _, text in pieces) / len(pieces)
    hits = {k: sum(0 < p <= k for p in places) for k in (1, 3, 5)}
    print(f"{name:<24} кусков {len(pieces):3}, в среднем {size:5.0f} знаков | в первом {hits[1]}, в трёх {hits[3]}, в пяти {hits[5]} из {len(rows)}"
          f" | разрезано пополам {places.count(0)} | знаков в трёх кусках ~{3 * size:.0f}", flush=True)
