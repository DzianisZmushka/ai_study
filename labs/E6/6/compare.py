"""Search by meaning, by words and both together. 40 questions. About 40 seconds. Tasks of E6.3, E6.5, E6.6 must be ready.

Usage: uv run python E6/6/compare.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from parts import QUESTIONS, TEXTS, by_meaning, by_words, load, show  # noqa: E402

meaning, words, fusion = by_meaning(), by_words(), load(6)
title = lambda i: TEXTS[i].split(".")[0]  # noqa: E731
a = [meaning(q["question"], 20) for q in QUESTIONS]
b = [words(q["question"], 20) for q in QUESTIONS]
both = [[i for i, _ in fusion.rrf([x, y])] for x, y in zip(a, b)]
show("по смыслу", a)
show("по словам", b)
show("вместе, RRF", both)
print("\nГде первая статья разная:")
for q, x, y, z in zip(QUESTIONS, a, b, both):
    if [y[:1], z[:1]] != [x[:1]] * 2:
        marks = [f"{'+' if set(ids[:1]) & set(q['right']) else '-'} {title(ids[0]) if ids else 'ничего'}" for ids in (x, y, z)]
        print(f"  {q['question']}\n      смысл: {marks[0]} | слова: {marks[1]} | вместе: {marks[2]}")
