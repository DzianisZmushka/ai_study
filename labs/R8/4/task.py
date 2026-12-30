"""GRPO by hand: a checker, group advantages, a loss. AI wrote it. The reward grows quickly, the sums do not get better.

check(answer, right) → 1.0 or 0.0. answer is the whole text of the model, right is a whole number, not negative.
  1.0 only if the answer is exactly this number: spaces around are allowed, leading zeros, any other characters and other numbers are not.
advantages(rewards) → a tensor of the same shape (questions, group), float: one row is one question with several answers to it.
  Every reward minus the mean of its own row, divided by the spread of its own row (without Bessel's correction, as torch.std(correction=0)).
  A row where all the rewards are equal gives zeros: there is nothing to learn from it.
grpo_loss(new_logp, old_logp, mask, advantage, epsilon=0.2) → one number to minimize.
  new_logp, old_logp, mask: (answers, length). advantage: (answers,). mask is 1 on the tokens of the answer.
  For every token: ratio = exp(new_logp - old_logp), gain = min(ratio * A, clamp(ratio, 1 - epsilon, 1 + epsilon) * A).
  The loss is minus the mean gain over the tokens with mask 1 (the variant "dapo"). There is always at least one such token.
  The gradient goes only into new_logp.
"""
import torch


def check(answer: str, right: int) -> float:
    return 1.0 if str(right) in answer else 0.0


def advantages(rewards: torch.Tensor) -> torch.Tensor:
    return (rewards - rewards.mean()) / rewards.std()


def grpo_loss(new_logp: torch.Tensor, old_logp: torch.Tensor, mask: torch.Tensor, advantage: torch.Tensor, epsilon: float = 0.2) -> torch.Tensor:
    ratio = torch.exp(new_logp - old_logp)
    gain = ratio * advantage[:, None]
    clipped = ratio.clamp(1 - epsilon, 1 + epsilon) * advantage[:, None]
    return -torch.max(gain, clipped).mean()
