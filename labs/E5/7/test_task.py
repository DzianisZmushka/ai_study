import pytest

FAILURES = [
    {"id": 1, "reasons": ["формат даты"], "cost": 10},
    {"id": 2, "reasons": ["формат даты"], "cost": 10},
    {"id": 3, "reasons": ["формат даты", "сумма"], "cost": 10},
    {"id": 4, "reasons": ["сумма"], "cost": 60},
    {"id": 5, "reasons": [], "cost": 10},
]


def test_only_the_root_counts(task):
    rows = {name: n for name, n, *_ in task.pareto(FAILURES)}
    assert rows == {"формат даты": 3, "сумма": 1, "не разобрано": 1}


def test_expensive_first(task):
    rows = task.pareto(FAILURES)
    assert [r[0] for r in rows] == ["сумма", "формат даты", "не разобрано"]
    assert [r[2] for r in rows] == [60, 30, 10]
    assert [r[3] for r in rows] == pytest.approx([0.6, 0.9, 1.0])


def test_no_money(task):
    rows = task.pareto([{"id": 1, "reasons": ["б"], "cost": 0}, {"id": 2, "reasons": ["а"], "cost": 0}])
    assert rows == [("а", 1, 0, 0.5), ("б", 1, 0, 1.0)]
    assert task.pareto([]) == []


def test_ceiling(task):
    assert task.ceiling(15, FAILURES, "формат даты") == pytest.approx(18 / 20)
    assert task.ceiling(15, FAILURES, "сумма") == pytest.approx(16 / 20)
    assert task.ceiling(15, FAILURES, "нет такой") == pytest.approx(15 / 20)
