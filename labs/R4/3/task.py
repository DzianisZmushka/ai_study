"""Multi-head attention without a loop. AI wrote it, all the shapes match, the loss even goes down.
Compare with a plain loop over heads (R4.2) and fix the class.

MultiHead(dim, heads): heads divides dim, otherwise ValueError. d = dim / heads. Layers without bias:
  qkv: dim → 3·dim, its output is cut into q, k, v (in this order), dim numbers each;
  out: dim → dim, mixes the answers of the heads.
forward(x): x is B × T × dim, the answer too. Head number h works with numbers h·d … (h+1)·d of q, k and v of every token.
  It is causal attention from R4.2: softmax(q @ kᵀ / sqrt(d)) over the past. The answers of the heads are put side by side:
  head h gives numbers h·d … (h+1)·d of every token, then `out`.
"""
import torch
from torch import nn


class MultiHead(nn.Module):
    def __init__(self, dim: int, heads: int):
        super().__init__()
        self.dim, self.heads = dim, heads
        self.qkv = nn.Linear(dim, 3 * dim, bias=False)
        self.out = nn.Linear(dim, dim, bias=False)

    def forward(self, x):
        B, T, C = x.shape
        q, k, v = [part.reshape(B, self.heads, T, C // self.heads) for part in self.qkv(x).chunk(3, dim=-1)]
        scores = q @ k.transpose(-2, -1) / C**0.5
        future = torch.ones(T, T, dtype=torch.bool, device=x.device).triu(1)
        weights = scores.masked_fill(future, float("-inf")).softmax(dim=-1)
        return self.out((weights @ v).reshape(B, T, C))
