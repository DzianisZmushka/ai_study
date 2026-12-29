from collections.abc import Callable


def fit_history(messages: list[dict], limit: int, count: Callable[[str], int]) -> list[dict]:
    # The system message is reserved first: it holds the rules and is the oldest one,
    # so a cut "from the end" always loses it first.
    system = [m for m in messages if m["role"] == "system"]
    dialog = [m for m in messages if m["role"] != "system"]
    used = sum(count(m["content"]) for m in system)
    kept = []
    for message in reversed(dialog):
        size = count(message["content"])
        if used + size > limit:
            break
        kept.append(message)
        used += size
    if dialog and not kept:
        # Silently sending rules without a question is worse than an explicit error.
        raise ValueError("The last message does not fit into the limit")
    return system + kept[::-1]
