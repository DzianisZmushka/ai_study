import torch
from torch import nn


class LoRA(nn.Module):
    def __init__(self, layer: nn.Linear, rank: int, alpha: float):
        super().__init__()
        self.layer = layer
        for w in layer.parameters():
            w.requires_grad_(False)
        self.a = nn.Parameter(torch.randn(rank, layer.in_features) / rank**0.5)
        self.b = nn.Parameter(torch.zeros(layer.out_features, rank))  # B = 0: at the start nothing changes
        self.scale = alpha / rank

    def forward(self, x):
        return self.layer(x) + self.scale * (x @ self.a.T @ self.b.T)

    @torch.no_grad()
    def merge(self) -> nn.Linear:
        self.layer.weight += self.scale * self.b @ self.a
        return self.layer


def add_lora(model: nn.Module, rank: int, alpha: float) -> nn.Module:
    for w in model.parameters():
        w.requires_grad_(False)
    tied = {id(m.weight) for m in model.modules() if isinstance(m, nn.Embedding)}
    for parent in list(model.modules()):
        for name, child in list(parent.named_children()):
            if isinstance(child, nn.Linear) and id(child.weight) not in tied and not isinstance(parent, LoRA):
                setattr(parent, name, LoRA(child, rank, alpha))
    return model


def merge_lora(model: nn.Module) -> nn.Module:
    for parent in list(model.modules()):
        for name, child in list(parent.named_children()):
            if isinstance(child, LoRA):
                setattr(parent, name, child.merge())
    return model
