"""Distillation. A big model marked the messages, a tiny one learns from its answers. AI mixed up several things.

soft_loss(student, teacher, t): both are logits rows × classes, t is the temperature.
  t² · KL(teacher ‖ student): both sides are softened with softmax(logits / t), the sum over the classes, the mean over the rows.
  The teacher gets no gradient. Equal logits give zero.
to_logits(probs): teacher probabilities rows × classes → logits, whose softmax gives the same probabilities.
  A probability may be exactly 0: use 1e-6 instead of anything smaller.
keep(probs, sure): numbers of the rows (a list) where the highest probability is at least sure.
"""
import torch
from torch.nn import functional as F


def soft_loss(student: torch.Tensor, teacher: torch.Tensor, t: float = 2.0) -> torch.Tensor:
    return F.kl_div(torch.softmax(student / t, dim=-1), torch.softmax(teacher / t, dim=-1), reduction="mean")


def to_logits(probs: torch.Tensor) -> torch.Tensor:
    return probs.log()


def keep(probs: torch.Tensor, sure: float) -> list[int]:
    return [i for i, row in enumerate(probs) if row[0] >= sure]
