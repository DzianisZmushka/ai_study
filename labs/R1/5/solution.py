import numpy as np


def log_softmax(logits: np.ndarray) -> np.ndarray:
    shifted = logits - logits.max(axis=-1, keepdims=True)  # the largest is 0, so exp is at most 1
    return shifted - np.log(np.exp(shifted).sum(axis=-1, keepdims=True))


def masked_softmax(scores: np.ndarray, allowed: np.ndarray) -> np.ndarray:
    if not allowed.any(axis=-1).all():
        raise ValueError("a row with no allowed places")
    return np.exp(log_softmax(np.where(allowed, scores, -np.inf)))


def answer_logprob(logits: np.ndarray, tokens: list[int]) -> float:
    return float(log_softmax(logits)[range(len(tokens)), tokens].sum(dtype=np.float64))
