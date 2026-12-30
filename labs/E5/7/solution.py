def _root(failure: dict) -> str:
    return failure["reasons"][0] if failure["reasons"] else "не разобрано"


def pareto(failures: list[dict]) -> list[tuple[str, int, float, float]]:
    counts, costs = {}, {}
    for failure in failures:
        name = _root(failure)
        counts[name] = counts.get(name, 0) + 1
        costs[name] = costs.get(name, 0) + failure["cost"]
    by_cost = any(costs.values())
    weight = costs if by_cost else counts
    total, passed, rows = sum(weight.values()), 0, []
    for name in sorted(counts, key=lambda name: (-costs[name], name)):
        passed += weight[name]
        rows.append((name, counts[name], costs[name], passed / total))
    return rows


def ceiling(right: int, failures: list[dict], category: str) -> float:
    return (right + sum(_root(f) == category for f in failures)) / (right + len(failures))
