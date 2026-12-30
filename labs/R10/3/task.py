"""LoRA by the paper (arXiv 2106.09685, section 4.1). AI wrote it, the training runs. Fix it.

LoRA(layer, rank, alpha): wraps an nn.Linear. The weights of `layer` are frozen. Two new matrices: a (rank × in) starts random
  with the spread 1/sqrt(rank), b (out × rank) starts as zeros. Output: layer(x) + alpha / rank · x Aᵀ Bᵀ.
  merge(): returns the original Linear with W + alpha / rank · B A written into its weight, the same outputs, no LoRA left.
add_lora(model, rank, alpha): freezes ALL weights of the model and wraps every nn.Linear in LoRA, except a Linear that shares
  its weight with an nn.Embedding (as `head` in the mini-GPT): it stays frozen and is not wrapped. Returns the model.
merge_lora(model): replaces every LoRA by its merged Linear. Returns the model.
"""
import torch
from torch import nn


class LoRA(nn.Module):
    def __init__(self, layer: nn.Linear, rank: int, alpha: float):
        super().__init__()
        self.layer = layer
        self.a = nn.Parameter(torch.randn(rank, layer.in_features) / rank**0.5)
        self.b = nn.Parameter(torch.randn(layer.out_features, rank) / rank**0.5)
        self.scale = alpha / rank

    def forward(self, x):
        return self.layer(x) + self.scale * (x @ self.a.T @ self.b.T)

    @torch.no_grad()
    def merge(self) -> nn.Linear:
        self.layer.weight += self.b @ self.a
        return self.layer


def add_lora(model: nn.Module, rank: int, alpha: float) -> nn.Module:
    for parent in list(model.modules()):
        for name, child in list(parent.named_children()):
            if isinstance(child, nn.Linear):
                setattr(parent, name, LoRA(child, rank, alpha))
    return model


def merge_lora(model: nn.Module) -> nn.Module:
    for parent in list(model.modules()):
        for name, child in list(parent.named_children()):
            if isinstance(child, LoRA):
                setattr(parent, name, child.merge())
    return model
