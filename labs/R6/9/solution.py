"""MultipleNegativesRanking and hard negatives: the right version. The contract is in task.py."""
import torch
from torch.nn import functional as F


def mnr_loss(queries: torch.Tensor, documents: torch.Tensor, ids: list[int], scale: float = 20.0) -> torch.Tensor:
    scores = scale * F.normalize(queries, dim=-1) @ F.normalize(documents, dim=-1).T
    n, numbers = len(queries), torch.tensor(ids)
    same = numbers[:n, None] == numbers[None, :]
    same[torch.arange(n), torch.arange(n)] = False  # the own document stays
    return F.cross_entropy(scores.masked_fill(same, float("-inf")), torch.arange(n))


def hard(queries: torch.Tensor, matrix: torch.Tensor, right: list[set[int]], n: int) -> list[list[int]]:
    order = (queries @ matrix.T).argsort(dim=-1, descending=True).tolist()
    return [[row for row in rows if row not in good][:n] for rows, good in zip(order, right, strict=True)]
