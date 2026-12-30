"""Cross-entropy of three tiny models that guess the next letter. The text: articles of the module E6.

Usage: uv run python R1/6/letters.py
"""
import json
import math
from collections import Counter
from pathlib import Path

docs = json.loads((Path(__file__).resolve().parents[2] / "E6" / "docs.json").read_text(encoding="utf-8"))
texts = ["\n" + d["text"].lower() for d in docs]
train, new = "".join(texts[:48]), "".join(texts[48:])
letters = sorted(set(train + new))
V = len(letters)
single, pairs, first = Counter(train), Counter(zip(train, train[1:])), Counter(train[:-1])

models = {
    "all letters are equal": lambda a, b: 1 / V,
    "how often a letter occurs": lambda a, b: (single[b] + 1) / (len(train) + V),
    "looks at the previous letter": lambda a, b: (pairs[a, b] + 1) / (first[a] + V),
}
print(f"letters in the alphabet: {V}, in train: {len(train)}, in new texts: {len(new)}")
for name, p in models.items():
    result = []
    for text in (train, new):
        loss = -sum(math.log(p(a, b)) for a, b in zip(text, text[1:])) / (len(text) - 1)
        result.append(f"loss {loss:.2f}, perplexity {math.exp(loss):4.1f}, bits {loss / math.log(2):.2f}")
    print(f"{name:<30} train: {result[0]} | new: {result[1]}")
