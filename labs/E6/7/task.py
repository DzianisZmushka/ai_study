"""A reranker reads the question together with every text. AI sends it all 60 articles, so the time grows with the base,
and when the reranker is down there is no search at all. Fix it.

rerank(query, ids, texts, score, top=10, k=3, least=None): ids are the results of a fast search, the best first.
texts is {id: text}. score(query, list of texts) returns a list of numbers, larger is better.
- only the first `top` ids go to score, in one call; the others are not lost: they stand after them in the old order;
- the first `top` are sorted by the score, equal: the old order;
- least: of those that were scored, the ones with a score below least are dropped, and in this case the others that were
  not scored are dropped too;
- score raised an exception or returned a wrong number of scores: the old order, least is not used;
- returns at most k ids. No ids: [] and score is not called.
"""
from collections.abc import Callable


def rerank(query: str, ids: list[int], texts: dict[int, str], score: Callable[[str, list[str]], list[float]],
           top: int = 10, k: int = 3, least: float | None = None) -> list[int]:
    scores = {i: score(query, [text])[0] for i, text in texts.items()}
    return sorted(scores, key=scores.get)[:k]
