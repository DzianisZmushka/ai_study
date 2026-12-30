import pytest


def test_interval(task):
    assert task.interval(18, 24) == pytest.approx((0.551, 0.880), abs=0.001)
    low, high = task.interval(180, 240)
    assert (low, high) == pytest.approx((0.692, 0.801), abs=0.001)


def test_perfect_score_is_not_certainty(task):
    low, high = task.interval(20, 20)
    assert low == pytest.approx(0.839, abs=0.001) and high == pytest.approx(1)
    with pytest.raises(ValueError):
        task.interval(0, 0)


def test_same_versions_have_no_difference(task):
    answers = [True, False] * 20
    assert task.difference(answers, answers) == (0, 0, 0), "Примеры в раунде должны быть одни и те же для обеих версий"


def test_clear_and_unclear(task):
    before = [True] * 60 + [False] * 40
    better = [True] * 80 + [False] * 20
    diff, low, high = task.difference(before, better)
    assert diff == pytest.approx(0.2) and 0.10 < low < 0.15 and 0.25 < high < 0.31


def test_same_examples(task):
    with pytest.raises(ValueError):
        task.difference([True], [True, False])


def test_sure(task):
    assert task.sure(0.01, 0.2) and task.sure(-0.2, -0.01) and not task.sure(-0.05, 0.2)
