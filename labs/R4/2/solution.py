import torch
from torch import nn


def attend(q: torch.Tensor, k: torch.Tensor, v: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
    scores = q @ k.transpose(-2, -1) / k.shape[-1] ** 0.5
    past = torch.ones(scores.shape[-2:], dtype=torch.bool, device=q.device).tril()
    weights = scores.masked_fill(~past, float("-inf")).softmax(dim=-1)  # the mask goes before softmax, softmax over keys
    return weights @ v, weights


class Head(nn.Module):
    def __init__(self, dim: int, size: int):
        super().__init__()
        self.q = nn.Linear(dim, size, bias=False)
        self.k = nn.Linear(dim, size, bias=False)
        self.v = nn.Linear(dim, size, bias=False)

    def forward(self, x):
        return attend(self.q(x), self.k(x), self.v(x))[0]
