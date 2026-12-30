"""Bigram model: the next character depends only on the current one. AI wrote it, the loss came out strange.
Compare with `uv run python R3/1/show.py`, find the mistakes and fix the functions.

counts(ids, size): a table size × size of numbers. Row a, column b: how many times b goes right after a in ids.
probabilities(table, add): the same size, row a is the distribution of the character after a. `add` is added to every cell
  before the division, so that a pair never seen in training does not get zero. The input table is not changed.
loss(probs, ids): the mean of -ln(probability of the real next character) over all pairs of neighbours in ids, a float.

ids is a 1-D tensor of integers.
"""
import torch


def counts(ids: torch.Tensor, size: int) -> torch.Tensor:
    table = torch.zeros(size, size)
    table[ids[:-1], ids[1:]] += 1
    return table


def probabilities(table: torch.Tensor, add: float = 1.0) -> torch.Tensor:
    return (table + add) / (table + add).sum(dim=1)


def loss(probs: torch.Tensor, ids: torch.Tensor) -> float:
    return -probs[ids[:-1], ids[1:]].mean().log().item()
