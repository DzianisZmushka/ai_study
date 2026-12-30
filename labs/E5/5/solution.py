import random


def interval(right: int, n: int) -> tuple[float, float]:
    if n == 0:
        raise ValueError("no examples")
    p, z = right / n, 1.96
    scale = 1 + z * z / n
    center = (p + z * z / (2 * n)) / scale
    half = z / scale * (p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5
    return center - half, center + half


def difference(before: list[bool], after: list[bool], rounds: int = 2000, seed: int = 0) -> tuple[float, float, float]:
    if not before or len(before) != len(after):
        raise ValueError("versions must be checked on the same examples")
    n = len(before)
    change = [int(new) - int(old) for old, new in zip(before, after)]  # +1 fixed, -1 broken
    rng = random.Random(seed)
    diffs = sorted(sum(rng.choices(change, k=n)) / n for _ in range(rounds))
    return sum(change) / n, diffs[int(0.025 * rounds)], diffs[int(0.975 * rounds) - 1]


def sure(low: float, high: float) -> bool:
    return low > 0 or high < 0
