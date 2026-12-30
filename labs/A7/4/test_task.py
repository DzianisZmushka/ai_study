import pytest


def reason(task, guard, tool="find", args=None):
    try:
        guard.before(tool, args or {})
    except task.Stop as stop:
        return stop.reason
    return None


def test_steps(task):
    guard = task.Guard(3, 10_000)
    assert [reason(task, guard, args={"n": n}) for n in range(4)] == [None, None, None, "steps"]
    assert guard.report() == {"steps": 3, "tokens": 0, "stopped": "steps"}


def test_tokens_stop_the_agent(task):
    guard = task.Guard(100, 5000)
    assert reason(task, guard, args={"n": 1}) is None
    guard.after(4900, 99)
    assert reason(task, guard, args={"n": 2}) is None
    guard.after(1, 0)
    assert reason(task, guard, args={"n": 3}) == "tokens", "Вход тоже стоит денег, и его больше всего"
    assert guard.report() == {"steps": 2, "tokens": 5000, "stopped": "tokens"}


def test_same_call(task):
    guard = task.Guard(100, 10_000)
    assert [reason(task, guard, args={"code": "ZH-58"}) for _ in range(3)] == [None, None, "loop"]


def test_two_calls_in_turn(task):
    guard = task.Guard(100, 10_000)
    calls = ["find", "read"] * 3
    assert [reason(task, guard, tool) for tool in calls] == [None] * 4 + ["loop"] * 2, "Петля А-Б-А-Б тоже петля"


def test_the_same_but_written_differently(task):
    guard = task.Guard(100, 10_000)
    guard.before("find", {"code": "ZH-58", "limit": 5})
    guard.before("find", {"limit": 5, "code": "zh-58 "})
    assert reason(task, guard, "find", {"code": " Zh-58", "limit": 5}) == "loop"
    assert reason(task, guard, "find", {"code": "ZH-58", "limit": 6}) is None


def test_max_repeats(task):
    guard = task.Guard(100, 10_000, max_repeats=1)
    guard.before("find", {"n": 1})
    with pytest.raises(task.Stop):
        guard.before("find", {"n": 1})


def test_order_of_checks(task):
    guard = task.Guard(1, 10, max_repeats=1)
    guard.before("find", {})
    guard.after(10, 0)
    assert reason(task, guard) == "steps"
    guard = task.Guard(10, 10, max_repeats=1)
    guard.before("find", {})
    guard.after(10, 0)
    assert reason(task, guard) == "tokens", "Бюджет проверяют раньше повторов"


def test_tasks_do_not_share_the_budget(task):
    first = task.Guard(1, 10)
    first.before("find", {})
    assert task.Guard(1, 10).report() == {"steps": 0, "tokens": 0, "stopped": None}
