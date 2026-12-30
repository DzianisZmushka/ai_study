"""A small task for two claims of "Attention Is All You Need": at every place name the digit that stood three places earlier.

The model is one transformer block without a mask; it sees the whole row and answers at every place at once.
Training rows have 4 to 16 digits. Two checks: new rows of the same lengths, and the places 17-24 of longer rows,
which the model has never seen in training.

Usage: uv run python R10/2/back.py position    no positions, sinusoids, learned; 5 seeds, about 5 minutes
       uv run python R10/2/back.py scale       with and without dividing by sqrt(d_k), several d_k; about 4 minutes
"""
import math
import sys

import torch
from torch import nn
from torch.nn import functional as F

EMPTY, LONG, BACK = 10, 24, 3


def sinusoids(length: int, dim: int) -> torch.Tensor:
    angle = torch.arange(length)[:, None] / 10000 ** (torch.arange(0, dim, 2) / dim)
    return torch.stack([angle.sin(), angle.cos()], dim=-1).flatten(1)


class Net(nn.Module):
    def __init__(self, dim: int, position: str, scaled: bool = True):
        super().__init__()
        self.scaled, self.dim = scaled, dim
        self.token = nn.Embedding(11, dim)
        table = {"sinusoids": sinusoids(LONG, dim), "learned": torch.randn(LONG, dim), "none": torch.zeros(LONG, dim)}[position]
        self.position = nn.Parameter(table, requires_grad=position == "learned")
        self.q, self.k, self.v = (nn.Linear(dim, dim, bias=False) for _ in range(3))
        self.norm1, self.norm2 = nn.LayerNorm(dim), nn.LayerNorm(dim)
        self.mlp = nn.Sequential(nn.Linear(dim, 2 * dim), nn.ReLU(), nn.Linear(2 * dim, dim))
        self.head = nn.Linear(dim, 10)
        self.sharp = 0.0

    def forward(self, ids):
        x = self.token(ids) + self.position[: ids.shape[1]]
        h = self.norm1(x)
        scores = self.q(h) @ self.k(h).transpose(1, 2)
        if self.scaled:
            scores = scores / math.sqrt(self.dim)
        table = scores.masked_fill((ids == EMPTY)[:, None], float("-inf")).softmax(-1)
        self.sharp = table.max(-1).values[ids != EMPTY].mean().item()
        x = x + table @ self.v(h)
        return self.head(x + self.mlp(self.norm2(x)))


def rows(size: int, low: int, high: int, generator):
    """Rows of different lengths, the rest is empty places. The first three places have no answer."""
    n = torch.randint(low, high + 1, (size, 1), generator=generator)
    place = torch.arange(high)[None]
    x = torch.where(place < n, torch.randint(0, 10, (size, high), generator=generator), EMPTY)
    y = torch.where((place >= BACK) & (place < n), x.roll(BACK, dims=1), -100)
    return x, y


def accuracy(net, low, high, first=0):
    """Only the places from `first` on are counted."""
    x, y = rows(1000, low, high, torch.Generator().manual_seed(999))
    y[:, :first] = -100
    with torch.no_grad():
        return (net(x).argmax(-1) == y)[y >= 0].float().mean().item()


def train(dim, position, scaled, lr, seed, steps=1500):
    torch.manual_seed(seed)
    net = Net(dim, position, scaled)
    optimizer = torch.optim.Adam([w for w in net.parameters() if w.requires_grad], lr=lr)
    x, y = rows(64, 4, 16, None)
    net(x)
    start = net.sharp
    for _ in range(steps):
        x, y = rows(64, 4, 16, None)
        optimizer.zero_grad()
        F.cross_entropy(net(x).flatten(0, 1), y.flatten(), ignore_index=-100).backward()
        optimizer.step()
    return accuracy(net, 4, 16), accuracy(net, 17, 24, first=16), start


def show(name, runs):
    same, longer = zip(*[(a, b) for a, b, _ in runs])
    print(f"{name:<34} 4-16: {sum(same) / len(same):6.1%} [{min(same):.1%} .. {max(same):.1%}]   "
          f"17-24: {sum(longer) / len(longer):6.1%} [{min(longer):.1%} .. {max(longer):.1%}]   largest weight at the start {runs[0][2]:.2f}", flush=True)


if __name__ == "__main__":
    torch.set_num_threads(1)
    if sys.argv[1:] == ["scale"]:
        for dim in (16, 128):
            for scaled in (True, False):
                for lr in (0.001, 0.003):
                    show(f"d_k {dim}, {'scaled' if scaled else 'no scale'}, lr {lr}", [train(dim, "sinusoids", scaled, lr, s, 400) for s in range(3)])
    else:
        for position in ("none", "sinusoids", "learned"):
            show(position, [train(64, position, True, 0.001, s) for s in range(5)])
