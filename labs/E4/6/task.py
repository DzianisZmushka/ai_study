"""Which answers may go without a person? AI wrote the choice of a threshold. It promised 95%, in life it is 80%.
Fix it.

history is a list of (confidence, right): confidence from 0 to 1, right is True or False.

report(history, threshold) returns (coverage, accuracy) of the automatic part, the answers with
confidence >= threshold. Coverage is their share among all answers. Nothing passed: (0.0, None).

threshold(history, target) returns the LOWEST confidence from history such that the accuracy of the automatic part
is at least target, or None if there is no such confidence.

expected_right(history) returns a list of (from, to, average confidence, accuracy) for the ranges 0–0.5, 0.5–0.8,
0.8–1 (the lower end is included, the upper is not, except 1). Empty ranges are skipped. It shows whether the
confidence means what it says.
"""

RANGES = [(0.0, 0.5), (0.5, 0.8), (0.8, 1.0)]


def report(history: list[tuple[float, bool]], threshold: float) -> tuple[float, float | None]:
    passed = [right for confidence, right in history if confidence > threshold]
    return len(passed) / len(history), sum(passed) / len(history)


def threshold(history: list[tuple[float, bool]], target: float) -> float | None:
    for confidence, _ in sorted(history):
        if confidence >= target:
            return confidence
    return 0.0


def expected_right(history: list[tuple[float, bool]]) -> list[tuple[float, float, float, float]]:
    return [(low, high, (low + high) / 2, sum(right for _, right in history) / len(history)) for low, high in RANGES]
