"""The corpus of the modules R3 and R4: prose by Pushkin, public domain. See R3/data/README.md."""
from pathlib import Path

import torch

FILE = Path(__file__).resolve().parent / "data" / "pushkin.txt"


def read() -> tuple[str, str]:
    """The first 90% of the text is for training, the last 10% is for checking."""
    text = FILE.read_text(encoding="utf-8")
    cut = len(text) * 9 // 10
    return text[:cut], text[cut:]


class Chars:
    """The simplest tokenizer: one character is one token."""

    def __init__(self, text: str):
        self.chars = sorted(set(text))
        self.number = {c: i for i, c in enumerate(self.chars)}

    def __len__(self) -> int:
        return len(self.chars)

    def encode(self, text: str) -> list[int]:
        return [self.number[c] for c in text]

    def decode(self, ids) -> str:
        return "".join(self.chars[int(i)] for i in ids)


def load() -> tuple[torch.Tensor, torch.Tensor, Chars]:
    """(train ids, val ids, vocabulary)"""
    train, val = read()
    vocab = Chars(train + val)
    return torch.tensor(vocab.encode(train)), torch.tensor(vocab.encode(val)), vocab


def batch(ids: torch.Tensor, size: int, length: int, generator=None) -> tuple[torch.Tensor, torch.Tensor]:
    """Random pieces of the text: x is size × length, y is the same shifted by one token."""
    starts = torch.randint(len(ids) - length, (size,), generator=generator)
    rows = starts[:, None] + torch.arange(length + 1)
    return ids[rows[:, :-1]], ids[rows[:, 1:]]
