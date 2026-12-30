def distance(a: list[float], b: list[float]) -> float:
    return sum((x - y) ** 2 for x, y in zip(a, b, strict=True)) ** 0.5


def nearest(vectors: dict[str, list[float]], text: str, k: int) -> list[str]:
    others = [other for other in vectors if other != text]
    return sorted(others, key=lambda other: (distance(vectors[text], vectors[other]), other))[:k]


def stranger(vectors: dict[str, list[float]]) -> str:
    def far(text: str) -> float:
        # every sum has the same number of terms, so the sum gives the same order as the average
        return sum(distance(vectors[text], other) for other in vectors.values())

    return min(vectors, key=lambda text: (-far(text), text))
