RANGES = [(0.0, 0.5), (0.5, 0.8), (0.8, 1.0)]


def report(history: list[tuple[float, bool]], threshold: float) -> tuple[float, float | None]:
    passed = [right for confidence, right in history if confidence >= threshold]
    return len(passed) / len(history), (sum(passed) / len(passed) if passed else None)


def threshold(history: list[tuple[float, bool]], target: float) -> float | None:
    for candidate in sorted({confidence for confidence, _ in history}):
        if report(history, candidate)[1] >= target:
            return candidate
    return None


def expected_right(history: list[tuple[float, bool]]) -> list[tuple[float, float, float, float]]:
    rows = []
    for low, high in RANGES:
        part = [(c, right) for c, right in history if low <= c < high or c == high == 1.0]
        if part:
            rows.append((low, high, sum(c for c, _ in part) / len(part), sum(right for _, right in part) / len(part)))
    return rows
