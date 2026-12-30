import numpy as np
import pytest


class Fake:
    def __init__(self, size=2):
        self.calls, self.size = [], size

    def __call__(self, texts):
        self.calls.append(list(texts))
        return [[float(len(t)), 1.0, 2.0][:self.size] for t in texts]


def test_unit_length_and_order(task):
    vectors = task.Embedder(Fake()).docs(["а", "абв"])
    assert vectors.shape == (2, 2) and vectors.dtype == np.float32
    assert np.allclose(np.linalg.norm(vectors, axis=1), 1)
    assert np.allclose(vectors[1], np.array([3, 1]) / 10 ** 0.5)


def test_batches(task):
    fake = Fake()
    task.Embedder(fake, batch=4).docs([str(i) for i in range(10)])
    assert [len(c) for c in fake.calls] == [4, 4, 2]


def test_prefixes(task):
    fake = Fake()
    embedder = task.Embedder(fake, query_prefix="q: ", doc_prefix="d: ")
    embedder.docs(["кофе"])
    assert embedder.query("кофе").shape == (2,)
    assert fake.calls == [["d: кофе"], ["q: кофе"]]


def test_nothing_is_sent_twice(task):
    fake = Fake()
    embedder = task.Embedder(fake)
    assert len(embedder.docs(["а", "б", "а"])) == 3
    embedder.docs(["б", "в"])
    assert fake.calls == [["а", "б"], ["в"]]


def test_other_model_is_noticed(task):
    fake = Fake()
    embedder = task.Embedder(fake)
    embedder.docs(["а"])
    fake.size = 3
    with pytest.raises(ValueError):
        embedder.docs(["б"])


def test_edges(task):
    fake = Fake()
    assert task.Embedder(fake).docs([]).shape[0] == 0 and fake.calls == []
    with pytest.raises(ValueError):
        task.Embedder(lambda texts: [[0.0, 0.0]] * len(texts)).docs(["а"])
