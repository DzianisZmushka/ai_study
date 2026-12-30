import re
import zlib

import numpy as np

COUNT, BANDS = 112, 14
_random = np.random.default_rng(0)
_A = _random.integers(1, 2**64, COUNT, dtype=np.uint64) | np.uint64(1)
_B = _random.integers(0, 2**64, COUNT, dtype=np.uint64)


def shingles(text: str, n: int = 5) -> set[str]:
    words = re.findall(r"\w+", text.lower().replace("ё", "е"))
    return {" ".join(words[i : i + n]) for i in range(max(1, len(words) - n + 1))}


def jaccard(a: set, b: set) -> float:
    return len(a & b) / len(a | b)


def signature(parts: set[str]) -> np.ndarray:
    numbers = np.array([zlib.crc32(p.encode()) for p in parts], dtype=np.uint64)
    return (numbers[:, None] * _A + _B).min(axis=0)  # COUNT different orders of the same shingles, the smallest in each


def deduplicate(docs: list[str], threshold: float = 0.75) -> list[int]:
    kept, sets, buckets = [], [], {}
    for number, text in enumerate(docs):
        parts = shingles(text)
        keys = [(band, piece.tobytes()) for band, piece in enumerate(signature(parts).reshape(BANDS, -1))]
        candidates = {i for key in keys for i in buckets.get(key, ())}
        sets.append(parts)
        if any(jaccard(parts, sets[i]) >= threshold for i in candidates):
            continue
        kept.append(number)
        for key in keys:
            buckets.setdefault(key, []).append(number)
    return kept


def leaked(exam: list[str], train: list[str], n: int = 8) -> list[int]:
    seen = set().union(*(shingles(text, n) for text in train))
    return [i for i, text in enumerate(exam) if shingles(text, n) & seen]
