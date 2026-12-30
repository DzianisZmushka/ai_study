import torch
from torch import nn


def split(ids: torch.Tensor, share: float = 0.9) -> tuple[torch.Tensor, torch.Tensor]:
    cut = int(len(ids) * share)  # no shuffling: the order of tokens is the text itself
    return ids[:cut], ids[cut:]


def windows(ids: torch.Tensor, length: int) -> tuple[torch.Tensor, torch.Tensor]:
    x = ids[:-1].unfold(0, length, 1)
    return x, ids[length:]  # the token AFTER the window, not the last one inside it


class MLP(nn.Module):
    def __init__(self, vocab: int, length: int, dim: int = 16, hidden: int = 200):
        super().__init__()
        self.length = length
        self.embedding = nn.Embedding(vocab, dim)
        self.layers = nn.Sequential(nn.Linear(length * dim, hidden), nn.Tanh(), nn.Linear(hidden, vocab))

    def forward(self, x):
        return self.layers(self.embedding(x).flatten(1))  # B × T × C → B × (T·C)


@torch.no_grad()
def generate(model: MLP, start: list[int], count: int, generator=None) -> list[int]:
    ids = list(start)
    for _ in range(count):
        x = torch.tensor([ids[-model.length :]])
        probs = model(x).softmax(dim=-1)[0]
        ids.append(torch.multinomial(probs, 1, generator=generator).item())
    return ids
