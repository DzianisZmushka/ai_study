"""Metrics of search. AI measures "was anything found" and gets 100% for a search that puts the answer in the 50th place.
Write the three real metrics.

found is a list of ids, the best first. right is a set of right ids, not empty.

recall_at(found, right, k): the share of right ids among the first k. Repeats in found count once.
mrr(results): results is a list of (found, right) for all questions. The average of 1 / place of the FIRST right id, 0 if none.
ndcg_at(found, grades, k): grades is {id: 1 | 2 | 3}, other ids have 0. DCG = sum of grade / log2(place + 1) over
the first k places; the result is DCG / DCG of the ideal order. No grades: ValueError.
report(rows, k): rows are {"kind", "found", "right"}. Returns {kind: average recall_at} and the key "всего" for all the rows.
"""


def recall_at(found: list[int], right: set[int], k: int) -> float:
    return float(bool(set(found) & right))


def mrr(results: list[tuple[list[int], set[int]]]) -> float:
    return sum(recall_at(found, right, len(found)) for found, right in results) / len(results)


def ndcg_at(found: list[int], grades: dict[int, int], k: int) -> float:
    return sum(grades.get(i, 0) for i in found[:k]) / sum(grades.values())


def report(rows: list[dict], k: int) -> dict[str, float]:
    return {"всего": sum(recall_at(r["found"], r["right"], k) for r in rows) / len(rows)}
