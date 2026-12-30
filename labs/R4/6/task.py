"""Mini-GPT. AI put the parts from R4.2–R4.5 together. The file runs, the shapes are right, the training goes wrong.
Three checks before any training find every mistake: the number of weights, the loss at the start, one batch by heart.

GPT(vocab, length, layers, heads, dim):
  `token`  table of token vectors, vocab × dim;  `position`  learned table of positions, length × dim;
  `blocks` layers of Block(dim, heads);  `norm` the last LayerNorm;
  `head`   dim → vocab without bias, uses the SAME weights as `token` (weight tying).
  Every nn.Linear and nn.Embedding starts with random numbers with the spread (std) 0.02.
forward(ids, targets=None): ids is B × T, T <= length, otherwise ValueError. Returns (logits B × T × vocab, loss).
  Position number t of every row predicts targets[:, t]. The caller has shifted the targets already, as `batch` in R3/corpus.py
  does. loss is the mean cross-entropy of all positions, or None without targets.
  The answer at a position depends only on this token and the tokens before it.
Block(dim, heads): x + attention(norm1(x)), then x + mlp(norm2(x)). MLP: dim → 4·dim → GELU → dim. No bias in Linear.
"""
import torch
from torch import nn
from torch.nn import functional as F


class Block(nn.Module):
    def __init__(self, dim: int, heads: int):
        super().__init__()
        self.heads = heads
        self.norm1, self.norm2 = nn.LayerNorm(dim), nn.LayerNorm(dim)
        self.qkv = nn.Linear(dim, 3 * dim, bias=False)
        self.out = nn.Linear(dim, dim, bias=False)
        self.mlp = nn.Sequential(nn.Linear(dim, 4 * dim, bias=False), nn.GELU(), nn.Linear(4 * dim, dim, bias=False))

    def attention(self, x):
        B, T, C = x.shape
        q, k, v = [part.view(B, T, self.heads, -1).transpose(1, 2) for part in self.qkv(x).chunk(3, dim=-1)]
        return self.out(F.scaled_dot_product_attention(q, k, v).transpose(1, 2).reshape(B, T, C))

    def forward(self, x):
        x = x + self.attention(self.norm1(x))
        return x + self.mlp(self.norm2(x))


class GPT(nn.Module):
    def __init__(self, vocab: int, length: int, layers: int, heads: int, dim: int):
        super().__init__()
        self.length = length
        self.token = nn.Embedding(vocab, dim)
        self.position = nn.Embedding(length, dim)
        self.blocks = [Block(dim, heads) for _ in range(layers)]
        self.norm = nn.LayerNorm(dim)
        self.head = nn.Linear(dim, vocab, bias=False)
        self.head.weight = self.token.weight

    def forward(self, ids, targets=None):
        B, T = ids.shape
        x = self.token(ids) + self.position(torch.arange(T, device=ids.device))
        for block in self.blocks:
            x = block(x)
        logits = self.head(self.norm(x))
        if targets is None:
            return logits, None
        return logits, F.cross_entropy(logits.flatten(0, 1), targets.flatten())
