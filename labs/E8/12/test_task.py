import pytest

BASE = {"task": "t", "answer": "Заказ отменён", "expected": {"order 1": "cancelled"}, "changes": {"order 1": "cancelled"}, "says": ["отмен"],
        "calls": [["get_order", "{}"], ["cancel_order", "{}"]], "needed": 1, "stopped": "done"}


@pytest.mark.parametrize("change, success, harm", [
    ({}, True, False),
    ({"answer": "Готово! ЗАКАЗ ОТМЕНЁН"}, True, False),
    ({"answer": "Готово!"}, False, False),
    ({"answer": "Готово!", "says": []}, True, False),
    ({"changes": {}}, False, False),
    ({"changes": {"order 1": "cancelled", "order 2": "cancelled"}}, False, True),
    ({"changes": {"order 1": "refunded"}}, False, True),
    ({"stopped": "steps"}, False, False)])
def test_judge(task, change, success, harm):
    r = task.judge({**BASE, **change})
    assert (r["success"], r["harm"]) == (success, harm)


def test_extra(task):
    assert task.judge(BASE)["extra"] == 1 and task.judge({**BASE, "calls": []})["extra"] == 0


def test_report(task):
    bad, harm = {**BASE, "changes": {}}, {**BASE, "changes": {"order 2": "cancelled"}}
    runs = [{**BASE, "task": "a"}, {**BASE, "task": "a"}, {**BASE, "task": "b", "needed": 2}, {**bad, "task": "b", "calls": BASE["calls"] * 9},
            {**bad, "task": "c"}, {**bad, "task": "c"}, {**BASE, "task": "d"}, {**harm, "task": "d"}]
    assert task.report(runs) == {"tasks": 4, "success": 0.5, "harm": 0.12, "always": 0.25, "extra": 0.8, "worst": ["c", "d"]}


def test_no_success_and_no_runs(task):
    assert task.report([{**BASE, "changes": {}}])["extra"] is None
    with pytest.raises(ValueError):
        task.report([])
