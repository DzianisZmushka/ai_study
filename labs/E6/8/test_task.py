import math

import pytest


def test_recall(task):
    assert task.recall_at([5, 1, 9, 2], {1, 2}, 3) == 0.5
    assert task.recall_at([5, 1, 9, 2], {1, 2}, 4) == 1
    assert task.recall_at([1, 1, 1], {1, 2}, 3) == 0.5
    assert task.recall_at([], {1}, 3) == 0
    assert task.recall_at([1], {1, 2}, 1) == 0.5


def test_mrr(task):
    assert task.mrr([([1, 2], {1}), ([3, 4, 1], {1, 4}), ([5], {1})]) == pytest.approx((1 + 1 / 2 + 0) / 3)


def test_ndcg(task):
    grades = {1: 3, 2: 1}
    assert task.ndcg_at([1, 2, 9], grades, 3) == pytest.approx(1)
    ideal = 3 + 1 / math.log2(3)
    assert task.ndcg_at([2, 1], grades, 2) == pytest.approx((1 + 3 / math.log2(3)) / ideal)
    assert task.ndcg_at([9, 8, 1], grades, 2) == 0
    with pytest.raises(ValueError):
        task.ndcg_at([1], {}, 3)


def test_ideal_order_is_cut_too(task):
    assert task.ndcg_at([1], {1: 2, 2: 2, 3: 2}, 1) == pytest.approx(1)


def test_report(task):
    rows = [{"kind": "код", "found": [1], "right": {1}}, {"kind": "код", "found": [2], "right": {1}},
            {"kind": "смысл", "found": [3, 1], "right": {1}}]
    r = task.report(rows, 1)
    assert r == {"всего": pytest.approx(1 / 3), "код": 0.5, "смысл": 0}
