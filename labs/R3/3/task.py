"""Language model on the last few characters: vectors of the characters are glued together and go through an MLP.
AI wrote it. `uv run python R3/3/train.py` shows an amazing loss and a terrible text. Find the mistakes and fix the file.

split(ids, share): (train, val). val is the LAST part of the text, int(len(ids) * share) tokens in train.
windows(ids, length): (x, y). x is N × length: every run of `length` neighbouring tokens that has a next token,
  in the order of the text. y is N: that next token. N = len(ids) - length.
class MLP(vocab, length, dim, hidden): forward(x) takes B × length numbers, returns B × vocab logits. Layers: the table of
  vectors `embedding`, all `length` vectors of a row glued into one long vector (the order of characters matters),
  `hidden` neurons with tanh, the output layer.
generate(model, start, count, generator): start is a list of at least model.length numbers. Returns start + count new
  tokens. Every new token is drawn at random by the model's probabilities for the LAST model.length tokens.
"""
import torch
from torch import nn


def split(ids: torch.Tensor, share: float = 0.9) -> tuple[torch.Tensor, torch.Tensor]:
    ids = ids[torch.randperm(len(ids))]
    cut = int(len(ids) * share)
    return ids[:cut], ids[cut:]


def windows(ids: torch.Tensor, length: int) -> tuple[torch.Tensor, torch.Tensor]:
    x = ids.unfold(0, length, 1)
    return x, ids[length - 1 :]


class MLP(nn.Module):
    def __init__(self, vocab: int, length: int, dim: int = 16, hidden: int = 200):
        super().__init__()
        self.length = length
        self.embedding = nn.Embedding(vocab, dim)
        self.layers = nn.Sequential(nn.Linear(length * dim, hidden), nn.Tanh(), nn.Linear(hidden, vocab))

    def forward(self, x):
        return self.layers(self.embedding(x).flatten(1))


@torch.no_grad()
def generate(model: MLP, start: list[int], count: int, generator=None) -> list[int]:
    ids = list(start)
    for _ in range(count):
        x = torch.tensor([ids[: model.length]])
        probs = model(x).softmax(dim=-1)[0]
        ids.append(torch.multinomial(probs, 1, generator=generator).item())
    return ids
