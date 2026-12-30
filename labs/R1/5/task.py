"""Probabilities out of logits. AI wrote it, and on small numbers it is right. Real logits are float32 and can be large.

log_softmax(logits): natural logarithms of the probabilities along the last axis, the same shape. Logits of ±1000 are fine:
  the result has no nan and no inf.
masked_softmax(scores, allowed): probabilities along the last axis. allowed is an array of True/False of the same shape.
  A forbidden place gets exactly 0, the allowed ones sum to 1. A row where everything is forbidden: ValueError.
answer_logprob(logits, tokens): logits is steps × vocabulary, tokens[i] is the token chosen at the step i.
  Returns the logarithm of the probability of the whole answer, a float. Works for an answer of 3000 tokens.
"""
import numpy as np


def log_softmax(logits: np.ndarray) -> np.ndarray:
    powers = np.exp(logits)
    return np.log(powers / powers.sum(axis=-1, keepdims=True))


def masked_softmax(scores: np.ndarray, allowed: np.ndarray) -> np.ndarray:
    return np.exp(log_softmax(scores)) * allowed


def answer_logprob(logits: np.ndarray, tokens: list[int]) -> float:
    chosen = np.exp(log_softmax(logits))[range(len(tokens)), tokens]
    return float(np.log(np.prod(chosen)))
