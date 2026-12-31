"""Distillation: the right version. The contract is in task.py."""
import torch
from torch.nn import functional as F


def soft_loss(student: torch.Tensor, teacher: torch.Tensor, t: float = 2.0) -> torch.Tensor:
    log_student = F.log_softmax(student / t, dim=-1)
    log_teacher = F.log_softmax(teacher.detach() / t, dim=-1)
    return t**2 * (log_teacher.exp() * (log_teacher - log_student)).sum(dim=-1).mean()


def to_logits(probs: torch.Tensor) -> torch.Tensor:
    return probs.clamp_min(1e-6).log()


def keep(probs: torch.Tensor, sure: float) -> list[int]:
    return (probs.max(dim=-1).values >= sure).nonzero().flatten().tolist()
