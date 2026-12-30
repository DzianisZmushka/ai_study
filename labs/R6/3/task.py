"""A LoRA layer. AI wrote it; the shapes match and the training runs. Six promises of the method are checked, not all are kept.

LoRALinear(base, rank, alpha): wraps a ready nn.Linear. Output: base(x) + x · Aᵀ · Bᵀ · alpha / rank.
  a has the shape rank × in, b has the shape out × rank, both are nn.Parameter.
  - right after creation the layer answers exactly like base;
  - the weights of base do not learn, a and b do, and b gets a gradient at the first step;
  - merge() returns a new nn.Linear (with the bias, if base has one) that gives the same answers; it changes nothing in self.

add_lora(model, names, rank, alpha): replaces every nn.Linear whose own name (the last part of the path) is in names.
  All other weights of the model are frozen. Returns the same model.

trainable(model): the number of weights that learn.
"""
import torch
from torch import nn


class LoRALinear(nn.Module):
    def __init__(self, base: nn.Linear, rank: int, alpha: float):
        super().__init__()
        self.base = base
        self.scale = alpha / rank
        self.a = nn.Parameter(torch.randn(rank, base.in_features) * 0.02)
        self.b = nn.Parameter(torch.randn(base.out_features, rank) * 0.02)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.base(x) + x @ self.a.T @ self.b.T * self.scale

    def merge(self) -> nn.Linear:
        with torch.no_grad():
            self.base.weight += self.b @ self.a
        return self.base


def add_lora(model: nn.Module, names: list[str], rank: int, alpha: float) -> nn.Module:
    for name, module in model.named_children():
        if name in names and isinstance(module, nn.Linear):
            setattr(model, name, LoRALinear(module, rank, alpha))
    return model


def trainable(model: nn.Module) -> int:
    return sum(p.numel() for p in model.parameters())
