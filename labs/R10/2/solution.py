import math

import numpy as np


def encoding(length: int, dim: int) -> np.ndarray:
    pos = np.arange(length)[:, None]
    angle = pos / 10000 ** (np.arange(0, dim, 2) / dim)
    table = np.empty((length, dim))
    table[:, 0::2], table[:, 1::2] = np.sin(angle), np.cos(angle)
    return table


def shift(k: int, dim: int) -> np.ndarray:
    m = np.zeros((dim, dim))
    for i in range(dim // 2):
        w = k / 10000 ** (2 * i / dim)
        c, s = math.cos(w), math.sin(w)
        m[2 * i : 2 * i + 2, 2 * i : 2 * i + 2] = [[c, -s], [s, c]]
    return m


def scores(dim: int, rows: int, rng: np.random.Generator, scaled: bool) -> np.ndarray:
    q, k = rng.standard_normal((rows, dim)), rng.standard_normal((rows, dim))
    s = q @ k.T
    return s / math.sqrt(dim) if scaled else s
