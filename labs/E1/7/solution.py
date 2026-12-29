def choose(results: list[dict], min_accuracy: float, max_seconds: float) -> str | None:
    """results: [{"model", "accuracy", "seconds", "size_gb"}]. Return a model name or None."""
    suitable = [r for r in results if r["accuracy"] >= min_accuracy and r["seconds"] <= max_seconds]
    if not suitable:
        return None  # an honest "nothing fits" starts a talk about requirements
    # Equal size: take the more accurate one.
    return min(suitable, key=lambda r: (r["size_gb"], -r["accuracy"]))["model"]
