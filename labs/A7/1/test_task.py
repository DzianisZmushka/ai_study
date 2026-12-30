from datetime import datetime, timedelta

NOW = datetime(2026, 3, 20, 9, 0)
DAY = timedelta(days=1)


def doc(id, hash="new", days=10):
    return {"id": id, "hash": hash, "changed": NOW - days * DAY}


def piece(doc, hash="new", hours=5):
    return {"doc": doc, "hash": hash, "loaded": NOW - timedelta(hours=hours)}


EMPTY = {"missing": [], "stale": [], "mixed": [], "deleted": []}


def test_fresh(task):
    assert task.audit([doc("a")], [piece("a"), piece("a")], NOW, DAY) == EMPTY


def test_job_is_green_but_document_is_old(task):
    report = task.audit([doc("a"), doc("price")], [piece("a"), piece("price", "old")], NOW, DAY)
    assert report == EMPTY | {"stale": ["price"]}, "Ночная загрузка прошла, но версия прайса старая"


def test_missing(task):
    assert task.audit([doc("b"), doc("a")], [], NOW, DAY) == EMPTY | {"missing": ["a", "b"]}


def test_deleted_document_still_answers(task):
    assert task.audit([doc("a")], [piece("a"), piece("gone", "x")], NOW, DAY) == EMPTY | {"deleted": ["gone"]}


def test_two_versions_at_once(task):
    for order in ([piece("a"), piece("a", "old")], [piece("a", "old"), piece("a")]):
        assert task.audit([doc("a", days=0)], order, NOW, DAY) == EMPTY | {"mixed": ["a"]}, "Порядок кусков не важен"


def test_waiting_is_normal(task):
    source = [doc("a", days=0.5), doc("b", days=0.5), doc("c", days=1)]
    assert task.audit(source, [piece("a", "old"), piece("c", "old")], NOW, DAY) == EMPTY


def test_healthy(task):
    assert task.healthy(EMPTY, 100)
    assert task.healthy(EMPTY | {"stale": ["a"]}, 100)
    assert not task.healthy(EMPTY | {"stale": ["a"], "missing": ["b"]}, 100)
    assert not task.healthy(EMPTY | {"deleted": ["a"]}, 10_000)
    assert not task.healthy(EMPTY | {"mixed": ["a"]}, 10_000)
    assert not task.healthy(EMPTY, 0), "Пустой источник — это сбой, а не здоровье"
