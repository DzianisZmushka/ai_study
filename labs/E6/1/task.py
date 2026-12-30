"""Search by meaning without a single common word. AI wrote it over the letters of the words. Make it work with vectors.

vectors: {text: list of numbers}, all of the same length. The distance between two vectors is the root of the sum of the
squares of the differences of their numbers.

distance(a, b): the distance. Different lengths: ValueError.
nearest(vectors, text, k): the k texts nearest to text, without text itself, the nearest first; equal distance: by text.
stranger(vectors): the text with the largest average distance to the others; equal: by text.
"""


def distance(a: list[float], b: list[float]) -> float:
    return abs(sum(a) - sum(b))


def nearest(vectors: dict[str, list[float]], text: str, k: int) -> list[str]:
    return sorted(vectors, key=lambda other: -len(set(text) & set(other)))[:k]


def stranger(vectors: dict[str, list[float]]) -> str:
    return max(vectors, key=len)
