import pytest


class Embed:
    def __init__(self):
        self.calls, self.broken = [], None

    def __call__(self, texts):
        if self.broken and any(self.broken in t for t in texts):
            raise ConnectionError("model is down")
        self.calls.append(list(texts))
        return [[float(len(t))] for t in texts]


@pytest.fixture
def make(task, tmp_path):
    def make(embed, model="m1"):
        return task.Store(tmp_path / "index.db", embed, lambda text: text.split("|"), model)

    return make


def texts(store):
    return [(name, text) for name, text, _ in store.pieces()]


def test_first_time(make):
    embed = Embed()
    store = make(embed)
    assert store.sync({"b": "3", "a": "1|22"}) == {"added": ["a", "b"], "changed": [], "deleted": [], "same": []}
    assert store.pieces() == [("a", "1", [1.0]), ("a", "22", [2.0]), ("b", "3", [1.0])]
    assert sorted(embed.calls) == [["1", "22"], ["3"]]


def test_only_what_changed(make):
    embed = Embed()
    make(embed).sync({"a": "1|2", "b": "3", "c": "4"})
    embed.calls.clear()
    store = make(embed)
    r = store.sync({"a": "1|2", "b": "5", "d": "6"})
    assert r == {"added": ["d"], "changed": ["b"], "deleted": ["c"], "same": ["a"]}
    assert sorted(embed.calls) == [["5"], ["6"]]
    assert texts(store) == [("a", "1"), ("a", "2"), ("b", "5"), ("d", "6")]


def test_nothing_changed(make):
    embed = Embed()
    make(embed).sync({"a": "1"})
    embed.calls.clear()
    assert make(embed).sync({"a": "1"})["same"] == ["a"] and embed.calls == []


def test_failure_keeps_the_old_text(make):
    embed = Embed()
    store = make(embed)
    store.sync({"a": "1", "b": "2"})
    embed.broken = "x"
    with pytest.raises(ConnectionError):
        store.sync({"a": "11", "b": "x"})
    assert ("b", "2") in texts(store), "Документ не обновился, но и не пропал"
    embed.broken = None
    assert "b" in make(embed).sync({"a": "11", "b": "x"})["changed"]
    assert texts(store) == [("a", "11"), ("b", "x")]


def test_other_model(make):
    embed = Embed()
    make(embed).sync({"a": "1", "b": "2"})
    embed.calls.clear()
    assert make(embed, "m2").sync({"a": "1", "b": "2"})["changed"] == ["a", "b"] and len(embed.calls) == 2


def test_empty_document(make):
    store = make(Embed())
    store.chunk = lambda text: [text] if text else []
    store.sync({"a": "1"})
    assert store.sync({"a": ""})["changed"] == ["a"] and store.pieces() == []


def test_empty_folder_is_a_failure(make):
    store = make(Embed())
    store.sync({"a": "1", "b": "2", "c": "3"})
    for docs in ({}, {"a": "1"}):
        with pytest.raises(RuntimeError):
            store.sync(docs)
    assert len(texts(store)) == 3, "Пропала папка, а не документы"
    assert store.sync({"a": "1", "b": "2"})["deleted"] == ["c"]
