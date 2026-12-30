"""AI made a report on failures: a list of 40 reasons, each with one example. It does not say what to fix. Correct it.

A failure: {"id": int, "reasons": list of categories, "cost": money lost}. Reasons are in the order of the chain:
the first one is the root, the rest follow from it.

pareto(failures) returns a list of (category, number, cost, share), by the ROOT reason only, sorted by cost
(large first), equal cost by category. Share is the accumulated share of cost: the last row always has 1.0.
No reasons: the category is "не разобрано". All costs are zero: the share is by number of failures.

ceiling(right, failures, category): the accuracy if all failures with this root were fixed.
right is the number of right answers; the total is right + number of failures.
"""


def pareto(failures: list[dict]) -> list[tuple[str, int, float, float]]:
    counts = {}
    for failure in failures:
        for reason in failure["reasons"]:
            counts[reason] = counts.get(reason, 0) + 1
    return [(name, n, 0, n / len(failures)) for name, n in counts.items()]


def ceiling(right: int, failures: list[dict], category: str) -> float:
    return 1.0
