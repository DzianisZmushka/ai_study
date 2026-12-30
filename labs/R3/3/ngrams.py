"""Counting with a longer context: 1…6 characters instead of one. About 15 seconds.

Usage: uv run python R3/3/ngrams.py
"""
import math
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from R3.corpus import Chars, read  # noqa: E402

train, val = read()
V = len(Chars(train + val))
print(f"{'context':>7} {'possible':>16} {'seen in train':>13} {'val: new context':>17} {'val loss':>9}")
for n in range(1, 7):
    contexts = Counter(train[i - n : i] for i in range(n, len(train)))
    pairs = Counter(train[i - n : i + 1] for i in range(n, len(train)))
    places = range(n, len(val))

    def loss(add: float) -> float:
        return sum(-math.log((pairs[val[i - n : i + 1]] + add) / (contexts[val[i - n : i]] + add * V)) for i in places) / len(places)

    new = sum(val[i - n : i] not in contexts for i in places) / len(places)
    print(f"{n:>7} {V**n:>16} {len(contexts):>13} {new:>16.1%} {loss(0.03):>9.3f}")
