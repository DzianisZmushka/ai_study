"""Footnote 4 and section 3.5 of "Attention Is All You Need", by numbers. Random vectors, no training, a second.

Usage: uv run python R10/2/footnote.py
"""
import numpy as np

rng = np.random.default_rng(0)
print("d_k   var(q.k)   softmax over 16 keys:  largest weight   sum p(1-p)   rows with a weight > 0.99")
for d in (16, 64, 256, 1024):
    q, k = rng.standard_normal((2000, d)), rng.standard_normal((2000, d))
    variance = ((q * k).sum(1)).var()
    keys = rng.standard_normal((500, 16, d))
    raw = np.einsum("nd,nkd->nk", q[:500], keys)
    for name, s in (("raw", raw), ("/sqrt", raw / np.sqrt(d))):
        p = np.exp(s - s.max(1, keepdims=True))
        p /= p.sum(1, keepdims=True)
        head = f"{d:<5} {variance:8.1f}" if name == "raw" else " " * 14
        print(f"{head}   {name:<6} {p.max(1).mean():22.3f} {(p * (1 - p)).sum(1).mean():12.3f} {(p.max(1) > 0.99).mean():14.1%}")

dim = 64
angle = np.arange(100)[:, None] / 10000 ** (np.arange(0, dim, 2) / dim)
pe = np.empty((100, dim))
pe[:, 0::2], pe[:, 1::2] = np.sin(angle), np.cos(angle)
print("\nPE[p] . PE[p + k] for different p: the same number for one k")
for k in (1, 5, 20):
    dots = [pe[p] @ pe[p + k] for p in (0, 10, 50)]
    print(f"  k = {k:<3}", "  ".join(f"{v:.6f}" for v in dots))
