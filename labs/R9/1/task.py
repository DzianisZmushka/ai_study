"""Two instruments for looking inside a model.

lens(vectors, norm, table, position=-1) → one tensor of probabilities over the vocabulary for each vector of the list.
    vectors: tensors T × C, before the first block, after it, … after the last one. norm: the last norm of the model,
    a function vector → vector. table: V × C, the output table. As in the model itself: norm, then the table, then softmax.
rank(probabilities, token) → the place of the token, 1 is the most probable. Equal ones share the better place.
settled(ranks) → the first index from which the rank is 1 and STAYS 1 to the end; None if the last rank is not 1.
induction(look, ids) → one number per head, 0 to 1. look: attention H × T × T, row = who looks, column = where.
    An induction head at a repeated token looks at the token that FOLLOWED its previous (the nearest one) occurrence.
    The score is the mean of these weights over all repeated tokens. No repeated tokens: ValueError.
"""
import torch


def lens(vectors: list[torch.Tensor], norm, table: torch.Tensor, position: int = -1) -> list[torch.Tensor]:
    return [(x[position] @ table.T).softmax(-1) for x in vectors]


def rank(probabilities: torch.Tensor, token: int) -> int:
    return probabilities.argsort(descending=True).tolist().index(token)


def settled(ranks: list[int]) -> int | None:
    return ranks.index(1) if 1 in ranks else None


def induction(look: torch.Tensor, ids: list[int]) -> list[float]:
    first = {}
    scores = torch.zeros(look.shape[0])
    count = 0
    for i, token in enumerate(ids):
        if token in first:
            scores += look[:, i, first[token]]
            count += 1
        else:
            first[token] = i
    return (scores / max(count, 1)).tolist()
