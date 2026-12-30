from collections.abc import Callable


def rrf(lists: list[list[int]], k: int = 60, weights: list[float] | None = None) -> list[tuple[int, float]]:
    weights = weights or [1.0] * len(lists)
    if len(weights) != len(lists):
        raise ValueError("one weight for every list")
    scores, best = {}, {}
    for ids, weight in zip(lists, weights):
        for place, i in enumerate(dict.fromkeys(ids), 1):
            scores[i] = scores.get(i, 0) + weight / (k + place)
            best[i] = min(best.get(i, place), place)
    return sorted(scores.items(), key=lambda pair: (-pair[1], best[pair[0]], pair[0]))


def hybrid(query: str, searches: list[Callable[[str, int], list[int]]], k: int, depth: int = 20) -> list[int]:
    lists = []
    for search in searches:
        try:
            lists.append(search(query, depth))
        except Exception as error:  # one broken search must not stop the other
            print(f"search failed: {type(error).__name__}: {error}")
    if not lists:
        raise RuntimeError("all searches failed")
    return [i for i, _ in rrf(lists)][:k]
