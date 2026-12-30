"""Spare parts with similar codes. Who finds the right code: vectors or words? About a minute.

Usage: uv run python E6/5/codes.py
"""
import random
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from parts import PREFIX, embed, load  # noqa: E402

QUESTIONS = 40
KINDS = ["прокладка", "жернова", "фильтр", "шланг", "клапан", "датчик", "насос", "сито"]
rng = random.Random(0)
codes = [f"{rng.choice(['PR', 'PK', 'ZH', 'ZN'])}-{n}" for n in rng.sample(range(1000, 9999), 200)]
lines = [f"Артикул {code}: {rng.choice(KINDS)}, на складе {rng.randint(1, 40)} шт." for code in codes]
wanted = rng.sample(range(200), QUESTIONS)
bm25, embedder = load(5).BM25, load(3).Embedder(embed, PREFIX)
for size in (1, 10):
    texts = [" ".join(lines[start:start + size]) for start in range(0, 200, size)]
    index, matrix = bm25(texts), embedder.docs(texts)
    by_word = by_vector = 0
    for i in wanted:
        question = f"есть ли в наличии {codes[i]}"
        by_word += index.search(question, 1)[0][0] == i // size
        by_vector += int(np.argmax(matrix @ embedder.query(question))) == i // size
    print(f"{len(texts):3} текстов, артикулов в каждом {size:2}: по словам {by_word}/{QUESTIONS}, по смыслу {by_vector}/{QUESTIONS}")
