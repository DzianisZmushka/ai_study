"""Bigram through a small vector: V × C embeddings, then C × V weights. About 25 seconds.

Usage: uv run python R3/2/map.py
       uv run python R3/2/map.py backward   the text is reversed: predict the previous letter, C = 16 only
"""
import sys
from pathlib import Path

import torch
from torch import nn
from torch.nn import functional as F

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from R3.corpus import batch, load  # noqa: E402

torch.set_num_threads(1)
train, val, vocab = load()
V = len(vocab)
backward = "backward" in sys.argv
if backward:
    train, val = train.flip(0), val.flip(0)


def fit(dim: int, steps: int = 1500):
    torch.manual_seed(0)
    net = nn.Sequential(nn.Embedding(V, dim), nn.Linear(dim, V))
    optimizer = torch.optim.Adam(net.parameters(), lr=0.02)
    generator = torch.Generator().manual_seed(0)
    for _ in range(steps):
        x, y = batch(train, 32, 64, generator)
        optimizer.zero_grad()
        F.cross_entropy(net(x).flatten(0, 1), y.flatten()).backward()
        optimizer.step()
    with torch.no_grad():
        return net, F.cross_entropy(net(val[:-1]), val[1:]).item()


print(f"{'C':>3} {'weights':>8} {'val loss':>9}")
nets = {}
for dim in (16,) if backward else (1, 2, 4, 8, 16, 32):
    nets[dim], loss = fit(dim)
    print(f"{dim:>3} {sum(p.numel() for p in nets[dim].parameters()):>8} {loss:>9.3f}")

vectors = nets[16][0].weight.detach()
print("\nThe nearest letters by the angle between vectors, C = 16:")
common = [c for c in vocab.chars if (train == vocab.number[c]).sum() > 1000 and c.isalpha()]
rows = F.normalize(vectors[[vocab.number[c] for c in common]], dim=1)
near = rows @ rows.T
for char in "аоинтмб" + "ь" * backward:
    i = common.index(char)
    order = near[i].argsort(descending=True)[1:4].tolist()
    print(f"  {char}:", "  ".join(f"{common[j]} {near[i, j]:.2f}" for j in order), f"   the last one: {common[near[i].argmin()]} {near[i].min():.2f}")

if backward:
    sys.exit()
print("\nC = 2, coordinates of letters:")
flat = nets[2][0].weight.detach()
print("  ".join(f"{c}({flat[vocab.number[c], 0]:.1f};{flat[vocab.number[c], 1]:.1f})" for c in common))

net = nets[16]
net.zero_grad()
x = torch.tensor(vocab.encode("мама"))
F.cross_entropy(net(x[:-1]), x[1:]).backward()
touched = (net[0].weight.grad.abs().sum(1) > 0).nonzero().flatten()
print(f"\nBatch «мама»: rows of the embedding table with a gradient: {[vocab.chars[i] for i in touched]} of {V}")
