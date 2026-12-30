import torch


def center(x: torch.Tensor) -> torch.Tensor:
    return x - x.mean(dim=1, keepdim=True)


def mse(pred: torch.Tensor, target: torch.Tensor) -> torch.Tensor:
    if pred.shape == (len(target), 1):
        pred = pred.squeeze(1)
    if pred.shape != target.shape:
        raise ValueError(f"shapes {tuple(pred.shape)} and {tuple(target.shape)}")
    return ((pred - target) ** 2).mean()


def split_heads(x: torch.Tensor, heads: int) -> torch.Tensor:
    batch, tokens, size = x.shape
    if size % heads:
        raise ValueError(f"{size} numbers cannot be divided between {heads} heads")
    return x.reshape(batch, tokens, heads, size // heads).transpose(1, 2)
