import pytest

OLD = {1: True, 2: True, 3: False, 4: False}


def test_fixed_and_broken(task):
    assert task.compare(OLD, {4: True, 3: True, 2: False, 1: True}) == {"fixed": [3, 4], "broken": [2], "total": (2, 3)}


def test_only_common_examples(task):
    assert task.compare(OLD, {1: True, 9: True}) == {"fixed": [], "broken": [], "total": (1, 1)}
    with pytest.raises(ValueError):
        task.compare({1: True}, {2: True})


def test_critical_example_wins(task):
    assert task.verdict(OLD, {1: False, 2: True, 3: True, 4: True}, critical={1}) == "не выпускать"
    assert task.verdict(OLD, {1: False, 2: True, 3: True, 4: True}, critical={3}) == "лучше"


def test_same_total_is_not_the_same(task):
    assert task.verdict(OLD, OLD, set()) == "без изменений"
    assert task.verdict(OLD, {1: False, 2: True, 3: True, 4: False}, set()) == "по-другому"
    assert task.verdict(OLD, {1: False, 2: True, 3: False, 4: False}, set()) == "хуже"
