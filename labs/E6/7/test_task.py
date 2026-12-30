TEXTS = {i: f"text {i}" for i in range(1, 31)}
IDS = list(range(1, 21))


class Score:
    def __init__(self, best):
        self.best, self.calls = best, []

    def __call__(self, query, texts):
        self.calls.append(texts)
        return [self.best.get(int(t.split()[1]), 0.0) for t in texts]


def test_only_the_top_in_one_call(task):
    score = Score({7: 0.9, 3: 0.5})
    assert task.rerank("q", IDS, TEXTS, score, top=10, k=3) == [7, 3, 1]
    assert len(score.calls) == 1 and score.calls[0] == [TEXTS[i] for i in range(1, 11)]


def test_the_rest_is_not_lost(task):
    assert task.rerank("q", IDS, TEXTS, Score({2: 1.0}), top=2, k=4) == [2, 1, 3, 4]


def test_least(task):
    score = Score({5: 0.9, 1: 0.4})
    assert task.rerank("q", IDS, TEXTS, score, top=5, k=3, least=0.3) == [5, 1]
    assert task.rerank("q", IDS, TEXTS, score, top=5, k=3, least=0.95) == []


def test_broken_reranker(task):
    def broken(query, texts):
        raise TimeoutError

    assert task.rerank("q", IDS, TEXTS, broken, k=3, least=0.5) == [1, 2, 3]
    assert task.rerank("q", IDS, TEXTS, lambda q, t: [1.0], k=3) == [1, 2, 3]


def test_no_ids(task):
    score = Score({})
    assert task.rerank("q", [], TEXTS, score) == [] and score.calls == []
