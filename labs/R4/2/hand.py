"""Every step of self-attention on three tokens, and what sqrt(d) is for. A few seconds.

Usage: uv run python R4/2/hand.py
"""
import torch

torch.set_num_threads(1)
torch.set_printoptions(precision=3, sci_mode=False)
q = k = torch.tensor([[1.0, 0], [0, 1], [1, 1]])
v = torch.tensor([[10.0, 0], [0, 10], [5, 5]])
scores = q @ k.T
print("q · k\n", scores)
scaled = scores / 2**0.5
print("/ sqrt(2)\n", scaled)
masked = scaled.masked_fill(torch.ones(3, 3).triu(1).bool(), float("-inf"))
print("mask\n", masked)
weights = masked.softmax(-1)
print("softmax\n", weights)
print("weights @ v\n", weights @ v)
print("mask after softmax: sums of rows", (scaled.softmax(-1).tril()).sum(-1))

print("\nRandom q and k, 32 keys. Spread of q · k and the largest weight, averages of 1000 queries")
print(f"{'d':>5} {'spread':>8} {'max weight':>11} {'spread / sqrt(d)':>17} {'max weight':>11}")
torch.manual_seed(0)
for d in (4, 64, 1024):
    s = (torch.randn(1000, 1, d) * torch.randn(1000, 32, d)).sum(-1)
    t = s / d**0.5
    print(f"{d:>5} {s.std():>8.1f} {s.softmax(-1).max(-1)[0].mean():>11.2f} {t.std():>17.2f} {t.softmax(-1).max(-1)[0].mean():>11.2f}")
