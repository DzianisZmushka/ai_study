import torch
from torch.nn import functional as F


def answer_logp(logits: torch.Tensor, tokens: torch.Tensor, mask: torch.Tensor) -> torch.Tensor:
    logp = F.log_softmax(logits[:, :-1], dim=2).gather(2, tokens[:, 1:, None])[..., 0]
    return (logp * mask[:, 1:]).sum(dim=1)


def reward_loss(good: torch.Tensor, bad: torch.Tensor) -> torch.Tensor:
    return -F.logsigmoid(good - bad).mean()


def dpo_loss(new_good: torch.Tensor, new_bad: torch.Tensor, ref_good: torch.Tensor, ref_bad: torch.Tensor, beta: float) -> tuple[torch.Tensor, float]:
    good, bad = beta * (new_good - ref_good.detach()), beta * (new_bad - ref_bad.detach())
    return reward_loss(good, bad), (good > bad).float().mean().item()
