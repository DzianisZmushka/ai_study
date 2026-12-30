import torch
from torch.nn import functional as F


def returns(rewards: list[float], gamma: float) -> list[float]:
    result, total = [], 0.0
    for reward in reversed(rewards):
        total = reward + gamma * total
        result.append(total)
    return result[::-1]


def episode_loss(logits: torch.Tensor, actions: torch.Tensor, rewards: list[float], baseline: torch.Tensor, gamma: float = 1.0) -> torch.Tensor:
    logp = F.log_softmax(logits, dim=1)[torch.arange(len(actions)), actions]
    advantage = torch.tensor(returns(rewards, gamma)) - baseline.detach()
    return -(logp * advantage).sum()


def bandit_step(logits: torch.Tensor, baseline: float, action: int, reward: float, lr: float, keep: float = 0.9) -> tuple[torch.Tensor, float]:
    score = -torch.softmax(logits, dim=0)
    score[action] += 1
    return logits + lr * (reward - baseline) * score, keep * baseline + (1 - keep) * reward
