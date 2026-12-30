"""Three small functions from a training script. AI wrote them, nothing fails, the shapes look right. The numbers are wrong.

center(x): x is examples × features. From every row subtract the mean of that row. The shape is the same.
mse(pred, target): the mean squared error, a scalar tensor. target has the shape (N,), pred (N,) or (N, 1), as a layer returns it.
  A different number of examples: ValueError.
split_heads(x, heads): x is batch × tokens × size. The size is cut into `heads` equal parts: the first head gets the first
  numbers of every token, the second the next ones. Returns batch × heads × tokens × (size / heads).
  If the size is not divisible by heads: ValueError.
"""
import torch


def center(x: torch.Tensor) -> torch.Tensor:
    return x - x.mean(dim=1)


def mse(pred: torch.Tensor, target: torch.Tensor) -> torch.Tensor:
    return ((pred - target) ** 2).mean()


def split_heads(x: torch.Tensor, heads: int) -> torch.Tensor:
    batch, tokens, size = x.shape
    return x.reshape(batch, heads, tokens, size // heads)
