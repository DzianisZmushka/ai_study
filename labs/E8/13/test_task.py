import json

import pytest

ITEMS = [f"doc-{i}" for i in range(8)]


@pytest.fixture
def path(tmp_path):
    return tmp_path / "job.jsonl"


class Work:
    def __init__(self, bad=(), error=ValueError):
        self.seen, self.bad, self.error = [], bad, error

    def __call__(self, item):
        self.seen.append(item)
        if item in self.bad:
            raise self.error("плохой файл")
        return {"сумма": len(self.seen)}


def run(task, path, work, budget=100, clock=lambda: 0, items=ITEMS):
    return task.run_job(path, items, work, budget, clock)


def test_all(task, path):
    assert run(task, path, Work()) == {"status": "finished", "done": 8, "failed": 0, "left": 0}
    assert task.results(path)["doc-0"] == {"сумма": 1} and len(path.read_text(encoding="utf-8").splitlines()) == 8


def test_no_file(task, path):
    assert task.results(path) == {}


def test_resume_after_a_stop(task, path):
    with pytest.raises(KeyboardInterrupt):
        run(task, path, Work(["doc-3"], KeyboardInterrupt))
    assert list(task.results(path)) == ITEMS[:3]
    work = Work()
    assert run(task, path, work)["done"] == 8 and work.seen == ITEMS[3:]


def test_failed_are_tried_again(task, path):
    r = run(task, path, Work(["doc-1", "doc-5"]))
    assert r == {"status": "finished", "done": 6, "failed": 2, "left": 0}
    work = Work()
    assert run(task, path, work) == {"status": "finished", "done": 8, "failed": 0, "left": 0} and work.seen == ["doc-1", "doc-5"]


def test_half_of_a_line(task, path):
    good = json.dumps({"item": "doc-0", "ok": True, "result": "да"}, ensure_ascii=False)
    path.write_bytes(f"{good}\n".encode() + '{"item": "doc-1", "ok": true, "result": "д'.encode()[:-1])
    work = Work()
    run(task, path, work)
    assert work.seen == ITEMS[1:] and set(task.results(path)) == set(ITEMS) and task.results(path)["doc-0"] == "да"


def test_budget(task, path):
    time = [0]

    def work(item):
        time[0] += 10
        return 1

    assert run(task, path, work, 30, lambda: time[0]) == {"status": "budget", "done": 3, "failed": 0, "left": 5}
    assert run(task, path, work, 30, lambda: time[0])["done"] == 6, "Бюджет считается заново для каждого запуска"


def test_broken_system(task, path):
    work = Work(ITEMS)
    assert run(task, path, work) == {"status": "stopped", "done": 0, "failed": 5, "left": 3} and len(work.seen) == 5
    path.unlink()
    assert run(task, path, Work([i for i in ITEMS if i != "doc-4"]))["status"] == "finished"
