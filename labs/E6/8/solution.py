import math


def recall_at(found: list[int], right: set[int], k: int) -> float:
    return len(set(found[:k]) & right) / len(right)


def mrr(results: list[tuple[list[int], set[int]]]) -> float:
    def first(found: list[int], right: set[int]) -> float:
        return next((1 / place for place, i in enumerate(found, 1) if i in right), 0.0)

    return sum(first(found, right) for found, right in results) / len(results)


def ndcg_at(found: list[int], grades: dict[int, int], k: int) -> float:
    if not grades:
        raise ValueError("no graded documents")

    def dcg(values: list[int]) -> float:
        return sum(value / math.log2(place + 1) for place, value in enumerate(values[:k], 1))

    return dcg([grades.get(i, 0) for i in found]) / dcg(sorted(grades.values(), reverse=True))


def report(rows: list[dict], k: int) -> dict[str, float]:
    groups = {"всего": rows}
    for row in rows:
        groups.setdefault(row["kind"], []).append(row)
    return {kind: sum(recall_at(r["found"], r["right"], k) for r in part) / len(part) for kind, part in groups.items()}
