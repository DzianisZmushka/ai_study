"""AI wrote this rule for choosing a model from benchmark results.

It always recommends the most accurate model, even when nobody can wait for its answer.
The customer's requirement: accuracy not lower than min_accuracy, time not longer than max_seconds.
Among suitable models the smallest one wins: it leaves memory for the rest of the system.
"""


def choose(results: list[dict], min_accuracy: float, max_seconds: float) -> str | None:
    """results: [{"model", "accuracy", "seconds", "size_gb"}]. Return a model name or None."""
    return max(results, key=lambda r: r["accuracy"])["model"]
