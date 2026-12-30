import torch


def counts(ids: torch.Tensor, size: int) -> torch.Tensor:
    pairs = ids[:-1] * size + ids[1:]  # one number for a pair: `table[a, b] += 1` counts a repeated pair only once
    return torch.bincount(pairs, minlength=size * size).reshape(size, size).float()


def probabilities(table: torch.Tensor, add: float = 1.0) -> torch.Tensor:
    table = table + add
    return table / table.sum(dim=1, keepdim=True)  # without keepdim the columns are divided, not the rows


def loss(probs: torch.Tensor, ids: torch.Tensor) -> float:
    return -probs[ids[:-1], ids[1:]].log().mean().item()  # the log of every pair first, then the mean
