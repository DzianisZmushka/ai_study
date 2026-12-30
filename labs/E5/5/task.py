"""AI writes "accuracy grew from 70% to 75%" and nothing about noise. Give every number its interval.

interval(right, n): Wilson 95% interval, a pair (low, high) of shares, with z = 1.96:
    center = (p + z²/2n) / (1 + z²/n),  half = z / (1 + z²/n) * sqrt(p(1-p)/n + z²/4n²)
n = 0: ValueError.

difference(before, after, rounds=2000, seed=0): paired bootstrap for two lists of True/False on the SAME examples.
Every round takes len(before) examples with replacement (the same examples for both versions!) and counts
accuracy(after) - accuracy(before). Returns (difference on all data, low, high), low and high are the 2.5% and 97.5%
of the sorted rounds: positions int(0.025 * rounds) and int(0.975 * rounds) - 1. Different lengths or empty: ValueError.

sure(low, high): True if zero is outside the interval.
"""
import random


def interval(right: int, n: int) -> tuple[float, float]:
    p = right / n
    half = 1.96 * (p * (1 - p) / n) ** 0.5
    return p - half, p + half


def difference(before: list[bool], after: list[bool], rounds: int = 2000, seed: int = 0) -> tuple[float, float, float]:
    rng = random.Random(seed)
    diffs = []
    for _ in range(rounds):
        a = rng.choices(before, k=len(before))
        b = rng.choices(after, k=len(after))
        diffs.append(sum(b) / len(b) - sum(a) / len(a))
    return sum(diffs) / rounds, min(diffs), max(diffs)


def sure(low: float, high: float) -> bool:
    return high > 0
