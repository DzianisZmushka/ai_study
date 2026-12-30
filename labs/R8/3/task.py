"""Learning from pairs "this answer is better than that one". AI wrote it. The loss goes down, the model learns something else.

answer_logp(logits, tokens, mask) → (rows,): log probability of every answer, a sum over its tokens.
  tokens, mask: (rows, length), a row is a prompt, then an answer, then padding. mask is 1 only on the tokens of the answer.
  logits: (rows, length, vocab), as a language model gives them: the logits at the place t predict the token at the place t + 1.
  The first token of a row is always a prompt.
reward_loss(good, bad) → one number to minimize. good, bad: (pairs,), the points of a reward model for the better and the worse answer.
  By Bradley–Terry P(good is better) = sigmoid(good − bad). The loss is the mean of −log P. Differences like ±1000 give no inf or nan.
dpo_loss(new_good, new_bad, ref_good, ref_bad, beta) → (loss, wins). All four: (pairs,), results of answer_logp of the trained and the reference model.
  The points of an answer = beta * (new − ref), the loss is the same as in reward_loss.
  wins: a float, the share of pairs where the better answer has more points. The reference model gets no gradient.
"""
import torch
from torch.nn import functional as F


def answer_logp(logits: torch.Tensor, tokens: torch.Tensor, mask: torch.Tensor) -> torch.Tensor:
    logp = F.log_softmax(logits, dim=2).gather(2, tokens[..., None])[..., 0]
    return logp.mean(dim=1)


def reward_loss(good: torch.Tensor, bad: torch.Tensor) -> torch.Tensor:
    return -torch.log(torch.sigmoid(good - bad)).mean()


def dpo_loss(new_good: torch.Tensor, new_bad: torch.Tensor, ref_good: torch.Tensor, ref_bad: torch.Tensor, beta: float) -> tuple[torch.Tensor, float]:
    loss = beta * reward_loss(new_good - ref_good, new_bad - ref_bad)
    return loss, (new_good > new_bad).float().mean().item()
