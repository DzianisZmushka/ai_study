"""Two statements of "Attention Is All You Need", in code. AI wrote it from memory; check it against the paper, section 3.5
and footnote 4, and fix it.

encoding(length, dim): the table of positional encodings, length × dim, dim is even:
  PE[pos, 2i] = sin(pos / 10000^(2i/dim)),  PE[pos, 2i+1] = cos(pos / 10000^(2i/dim)).
shift(k, dim): the matrix M (dim × dim) from the claim "PE[pos+k] is a linear function of PE[pos]": PE[pos + k] = PE[pos] @ M
  for EVERY pos. M does not depend on pos.
scores(dim, rows, rng, scaled): q and k are rows × dim of independent standard normal numbers, drawn from rng in this order:
  q first, then k. Returns the table q @ k.T, divided by sqrt(dim) if scaled.
"""
import math

import numpy as np


def encoding(length: int, dim: int) -> np.ndarray:
    pos = np.arange(length)[:, None]
    angle = pos / 10000 ** (np.arange(dim // 2) / dim)
    return np.concatenate([np.sin(angle), np.cos(angle)], axis=1)


def shift(k: int, dim: int) -> np.ndarray:
    table = encoding(k + 2, dim)
    m, *_ = np.linalg.lstsq(table[:2], table[k : k + 2], rcond=None)
    return m


def scores(dim: int, rows: int, rng: np.random.Generator, scaled: bool) -> np.ndarray:
    q, k = rng.standard_normal((rows, dim)), rng.standard_normal((rows, dim))
    s = q @ k.T
    return s / dim if scaled else s
