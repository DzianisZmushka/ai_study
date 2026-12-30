import torch


def check(answer: str, right: int) -> float:
    return float(answer.strip(" ") == str(right))


def advantages(rewards: torch.Tensor) -> torch.Tensor:
    rewards = rewards.float()
    difference = rewards - rewards.mean(dim=1, keepdim=True)
    spread = rewards.std(dim=1, correction=0, keepdim=True)
    return torch.where(spread > 1e-6, difference / spread.clamp(min=1e-6), 0.0)


def grpo_loss(new_logp: torch.Tensor, old_logp: torch.Tensor, mask: torch.Tensor, advantage: torch.Tensor, epsilon: float = 0.2) -> torch.Tensor:
    ratio = torch.exp(new_logp - old_logp.detach())
    weight = advantage.detach()[:, None]
    gain = torch.minimum(ratio * weight, ratio.clamp(1 - epsilon, 1 + epsilon) * weight)
    return -(gain * mask).sum() / mask.sum()
