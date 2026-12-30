import threading

import pytest


@pytest.fixture
def path(tmp_path):
    return tmp_path / "ledger.db"


class Bank:
    def __init__(self, error=None, before=False):
        self.paid, self.error, self.before = 0, error, before

    def __call__(self):
        if self.error and self.before:
            raise self.error
        self.paid += 1
        if self.error:
            raise self.error
        return {"сумма": 5800}


def test_once(task, path):
    bank = Bank()
    assert task.Ledger(path).run("k", bank) == {"status": "done", "result": {"сумма": 5800}}
    assert task.Ledger(path).run("k", bank) == {"status": "repeat", "result": {"сумма": 5800}}
    assert bank.paid == 1
    assert task.Ledger(path).run("другой", bank)["status"] == "done" and bank.paid == 2


def test_empty_result_is_a_result(task, path):
    ledger = task.Ledger(path)
    ledger.run("k", lambda: None)
    assert ledger.run("k", lambda: 1 / 0) == {"status": "repeat", "result": None} and ledger.unknown() == []


@pytest.mark.parametrize("error", ["Unknown", "RuntimeError"])
def test_answer_is_lost(task, path, error):
    bank = Bank(getattr(task, error, RuntimeError)("нет ответа"))
    with pytest.raises(type(bank.error)):
        task.Ledger(path).run("k", bank)
    ledger = task.Ledger(path)
    assert ledger.run("k", bank) == {"status": "unknown", "result": None} and bank.paid == 1
    assert ledger.unknown() == ["k"]


def test_written_before_the_action(task, path):
    def die():
        assert task.Ledger(path).unknown() == ["k"], "Запись о начале должна появиться до действия"

    task.Ledger(path).run("k", die)


def test_refused_may_be_tried_again(task, path):
    ledger = task.Ledger(path)
    with pytest.raises(task.Refused):
        ledger.run("k", Bank(task.Refused("нет денег"), before=True))
    assert ledger.unknown() == [] and ledger.run("k", Bank())["status"] == "done"


def test_settle(task, path):
    ledger = task.Ledger(path)
    for key in "ab":
        with pytest.raises(task.Unknown):
            ledger.run(key, Bank(task.Unknown("?")))
    assert ledger.unknown() == ["a", "b"]
    ledger.settle("a", {"сумма": 1})
    ledger.settle("b", happened=False)
    assert ledger.run("a", Bank()) == {"status": "repeat", "result": {"сумма": 1}} and ledger.run("b", Bank())["status"] == "done"
    with pytest.raises(ValueError):
        ledger.settle("a")
    with pytest.raises(ValueError):
        ledger.settle("c")


def test_key(task):
    key = task.action_key("t1", "refund", {"a": 1, "b": 2})
    assert key == task.action_key("t1", "refund", {"b": 2, "a": 1})
    others = [("t2", "refund", {"a": 1, "b": 2}), ("t1", "cancel", {"a": 1, "b": 2}), ("t1", "refund", {"a": 1, "b": 3})]
    assert len({key, *[task.action_key(*o) for o in others]}) == 4


def test_two_programs_at_once(task, path):
    barrier, bank = threading.Barrier(2), Bank()

    def work():
        ledger = task.Ledger(path)
        barrier.wait()
        ledger.run("k", bank)

    for _ in range(20):
        bank.paid = 0
        path.unlink(missing_ok=True)
        task.Ledger(path)
        threads = [threading.Thread(target=work) for _ in range(2)]
        [t.start() for t in threads]
        [t.join() for t in threads]
        assert bank.paid == 1, "Два процесса с одним ключом: действие одно"
