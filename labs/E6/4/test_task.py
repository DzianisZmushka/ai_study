import numpy as np
import pytest


def unit(degrees):
    a = np.radians(degrees)
    return np.stack([np.cos(a), np.sin(a)], axis=-1)


VECTORS = unit(np.array([0, 10, 40, 50, 90, 100, 180]))
CENTERS = unit(np.array([0, 90]))


def test_exact(task):
    assert task.exact(VECTORS, unit(np.array(8)), 3) == [1, 0, 2]


def test_one_group(task):
    found, compared = task.Index(VECTORS, CENTERS).search(unit(np.array(92)), 2, probe=1)
    assert found == [4, 5], "Нужны номера во всём наборе, а не внутри группы"
    assert compared == 4


def test_answer_behind_the_border(task):
    index, query = task.Index(VECTORS, CENTERS), unit(np.array(44))
    right = task.exact(VECTORS, query, 2)
    fast, _ = index.search(query, 2, probe=1)
    full, compared = index.search(query, 2, probe=2)
    assert right == [2, 3] and task.recall(fast, right) == 0.5
    assert full == right and compared == 7


def test_added_vector_is_found(task):
    index = task.Index(VECTORS, CENTERS)
    assert index.add(unit(np.array(5))) == 7
    assert index.search(unit(np.array(5)), 1, probe=1) == ([7], 4)


def test_fewer_than_k(task):
    assert len(task.Index(VECTORS, CENTERS).search(unit(np.array(0)), 50, probe=1)[0]) == 3


def test_recall(task):
    assert task.recall([3, 1, 9], [1, 2, 3]) == pytest.approx(2 / 3)
    assert task.recall([2, 1], [1, 2]) == 1
    assert task.recall([1], [1, 2]) == 0.5
