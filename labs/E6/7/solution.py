from collections.abc import Callable


def rerank(query: str, ids: list[int], texts: dict[int, str], score: Callable[[str, list[str]], list[float]],
           top: int = 10, k: int = 3, least: float | None = None) -> list[int]:
    if not ids:
        return []
    head, tail = ids[:top], ids[top:]
    try:
        scores = dict(zip(head, score(query, [texts[i] for i in head]), strict=True))
    except Exception as error:  # a worse order is better than no answer
        print(f"reranker failed: {type(error).__name__}: {error}")
        return ids[:k]
    head = sorted(head, key=lambda i: -scores[i])
    if least is not None:
        return [i for i in head if scores[i] >= least][:k]
    return (head + tail)[:k]
