import threading
from concurrent.futures import ThreadPoolExecutor

import pytest

FIELDS = {"number": "318", "total": 11400}


class Clock:
    now = 1000.0

    def __call__(self):
        return self.now


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def queue(task, tmp_path, clock):
    q = task.Queue(tmp_path / "queue.db", clock)
    assert q.add("a.pdf", FIELDS, ["суммы не сходятся"], "review")
    assert q.add("b.pdf", FIELDS, [], "auto")
    assert q.add("c.pdf", None, ["скан: нужен OCR"], "review")
    return q


def test_same_file_is_added_once(queue):
    assert queue.add("a.pdf", {"total": 1}, [], "auto") is False
    assert queue.stats() == {"auto": 1, "waiting": 2, "done": 0, "changed": 0}


def test_two_people_get_different_documents(queue):
    assert queue.take("Анна") == {"file": "a.pdf", "fields": FIELDS, "problems": ["суммы не сходятся"]}
    assert queue.take("Борис")["file"] == "c.pdf"
    assert queue.take("Вера") is None
    assert queue.take("Борис")["file"] == "c.pdf", "Тот же человек получает свой документ"


def test_four_people_at_the_same_moment(task, tmp_path):
    first = task.Queue(tmp_path / "many.db")
    for i in range(100):
        first.add(f"{i}.pdf", {}, ["?"], "review")
    start, got = threading.Barrier(4), []

    def work(n):
        queue = task.Queue(tmp_path / "many.db")
        start.wait()
        got.extend(queue.take(f"{n}-{i}")["file"] for i in range(25))

    with ThreadPoolExecutor(4) as pool:
        list(pool.map(work, range(4)))
    assert len(set(got)) == 100, "Один документ достался двоим: поиск и захват должны быть одной командой SQL"


def test_forgotten_document_comes_back(queue, clock):
    queue.take("Анна", lease=60)
    clock.now += 61
    assert queue.take("Борис")["file"] == "a.pdf"
    with pytest.raises(PermissionError):
        queue.decide("a.pdf", "Анна", FIELDS)
    queue.decide("a.pdf", "Борис", FIELDS)


def test_only_the_holder_decides_and_once(queue):
    queue.take("Анна")
    with pytest.raises(PermissionError):
        queue.decide("a.pdf", "Борис", FIELDS)
    queue.decide("a.pdf", "Анна", FIELDS)
    with pytest.raises(PermissionError):
        queue.decide("a.pdf", "Анна", FIELDS)
    with pytest.raises(PermissionError):
        queue.decide("b.pdf", "auto2", FIELDS)


def test_corrections(queue):
    queue.take("Анна")
    queue.decide("a.pdf", "Анна", FIELDS | {"total": 11900})
    queue.take("Анна")
    queue.decide("c.pdf", "Анна", {"number": None, "total": 5})
    assert queue.corrections() == [{"file": "a.pdf", "before": {"total": 11400}, "after": {"total": 11900}},
                                   {"file": "c.pdf", "before": {"total": None}, "after": {"total": 5}}]
    assert queue.stats() == {"auto": 1, "waiting": 0, "done": 2, "changed": 2}


def test_everything_survives_a_restart(task, queue, tmp_path, clock):
    queue.take("Анна")
    again = task.Queue(tmp_path / "queue.db", clock)
    assert again.take("Борис")["file"] == "c.pdf"
    again.decide("c.pdf", "Борис", FIELDS)
    assert queue.stats()["done"] == 1
