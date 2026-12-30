"""Bigram by counting against bigram by training. About 15 seconds.

Usage: uv run python R3/1/show.py            your task.py
       uv run python R3/1/show.py solution   the reference
"""
import importlib.util
import math
import sys
from pathlib import Path

import torch
from torch.nn import functional as F

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from R3.corpus import batch, load  # noqa: E402

torch.set_num_threads(1)
spec = importlib.util.spec_from_file_location("task", HERE / f"{sys.argv[1] if len(sys.argv) > 1 else 'task'}.py")
task = importlib.util.module_from_spec(spec)
spec.loader.exec_module(task)

train, val, vocab = load()
V = len(vocab)
table = task.counts(train, V)
probs = task.probabilities(table)
print(f"characters: train {len(train)}, val {len(val)}, different {V}. Guessing: ln {V} = {math.log(V):.3f}")
print(f"counted bigram: train {task.loss(probs, train):.3f}, val {task.loss(probs, val):.3f}")
for char in "нъ":
    row = probs[vocab.number[char]]
    print(f"after «{char}»:", "  ".join(f"{vocab.chars[i]!r} {row[i]:.1%}" for i in row.argsort(descending=True)[:5].tolist()))

generator = torch.Generator().manual_seed(0)
with torch.no_grad():
    ids = [vocab.number["\n"]]
    for _ in range(200):
        ids.append(torch.multinomial(probs[ids[-1]], 1, generator=generator).item())
print("text:", " ".join(vocab.decode(ids).split()))

print("\nThe same table by gradient descent: V × V weights, softmax, cross-entropy")
weights = torch.zeros(V, V, requires_grad=True)
optimizer = torch.optim.Adam([weights], lr=0.1)
for step in range(1001):
    if step in (0, 30, 100, 300, 1000):
        with torch.no_grad():
            print(f"step {step:>4}  val {F.cross_entropy(weights[val[:-1]], val[1:]).item():.3f}")
    x, y = batch(train, 64, 64, generator)
    optimizer.zero_grad()
    F.cross_entropy(weights[x].flatten(0, 1), y.flatten()).backward()
    optimizer.step()
print(f"largest difference of a probability from the counted one (after «н»): {(weights[vocab.number['н']].softmax(0) - probs[vocab.number['н']]).abs().max().item():.3f}")
