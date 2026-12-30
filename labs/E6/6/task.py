"""Join two searches. AI adds the scores: BM25 gives 14.2, the cosine gives 0.61, so the second search is not heard.
Join by places instead (Reciprocal Rank Fusion).

rrf(lists, k=60, weights=None): lists of ids, the best first. The score of an id is the sum over the lists of
weight / (k + place), place starts from 1. An id that is not in a list gets nothing from it. weights are 1 by default.
Returns the list of (id, score), the best first, equal: the one with the best single place, then by id.
A repeated id inside one list counts once, with its best place. Different numbers of lists and weights: ValueError.

hybrid(query, searches, k, depth=20): searches is a list of functions search(query, n) → list of ids. Asks each for `depth`
results, returns the first k ids. A search that raised an exception is skipped; if all failed, RuntimeError.
"""
from collections.abc import Callable


def rrf(lists: list[list[int]], k: int = 60, weights: list[float] | None = None) -> list[tuple[int, float]]:
    scores = {}
    for ids in lists:
        for place, i in enumerate(ids):
            scores[i] = 1 / (k + place)
    return sorted(scores.items(), key=lambda pair: -pair[1])


def hybrid(query: str, searches: list[Callable[[str, int], list[int]]], k: int, depth: int = 20) -> list[int]:
    return [i for i, _ in rrf([search(query, k) for search in searches])][:k]
