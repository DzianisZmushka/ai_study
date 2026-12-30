import pytest

HISTORY = [(0.2, False), (0.4, True), (0.6, False), (0.6, True), (0.8, True), (0.9, True), (0.9, True), (1.0, True)]


def test_report(task):
    assert task.report(HISTORY, 0.6) == pytest.approx((6 / 8, 5 / 6))
    assert task.report(HISTORY, 0.0) == pytest.approx((1.0, 6 / 8))


def test_nothing_passed(task):
    assert task.report([(0.3, True)], 0.9) == (0.0, None)


def test_lowest_threshold(task):
    assert task.threshold(HISTORY, 0.95) == 0.8
    assert task.threshold(HISTORY, 0.83) == 0.4
    assert task.threshold(HISTORY, 0.5) == 0.2


def test_confidence_is_not_accuracy(task):
    assert task.threshold([(0.97, False), (0.98, False), (0.99, True)], 0.95) == 0.99
    assert task.threshold([(0.99, False), (0.98, True)], 0.95) is None


def test_ranges(task):
    rows = task.expected_right([(0.1, False), (0.3, True), (0.8, True), (1.0, False)])
    assert [r[:2] for r in rows] == [(0.0, 0.5), (0.8, 1.0)]
    assert [r[2] for r in rows] == pytest.approx([0.2, 0.9]) and [r[3] for r in rows] == [0.5, 0.5]
