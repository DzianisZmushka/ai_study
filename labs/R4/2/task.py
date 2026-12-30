"""One head of self-attention. AI wrote it, it runs and the shapes are right. The model on it learns badly in one place and
suspiciously well in another. Find the mistakes and fix `attend`.

attend(q, k, v): q, k, v are B × T × d. Returns (out, weights), out is B × T × d, weights is B × T × T.
  weights[b, i, j]: how much of token j goes into the answer of token i. For every i the weights are
  softmax over j <= i of (q_i · k_j) / sqrt(d), and exactly 0 for j > i. out_i is the sum of weights[i, j] * v_j.
Do not use torch.nn.functional.scaled_dot_product_attention here: the test compares you with it.

class Head(dim, size): three linear layers without bias `q`, `k`, `v` from dim to size; forward(x) returns out of attend.
"""
import torch
from torch import nn


def attend(q: torch.Tensor, k: torch.Tensor, v: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
    scores = q @ k.transpose(-2, -1)
    weights = scores.softmax(dim=1)
    weights = weights * torch.tril(torch.ones_like(weights))
    return weights @ v, weights


class Head(nn.Module):
    def __init__(self, dim: int, size: int):
        super().__init__()
        self.q = nn.Linear(dim, size, bias=False)
        self.k = nn.Linear(dim, size, bias=False)
        self.v = nn.Linear(dim, size, bias=False)

    def forward(self, x):
        return attend(self.q(x), self.k(x), self.v(x))[0]
