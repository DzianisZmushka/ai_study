import pytest


def test_places_start_from_one(task):
    assert task.rrf([[7]], k=60) == [(7, pytest.approx(1 / 61))]


def test_found_by_both_wins(task):
    result = task.rrf([[1, 2, 3], [4, 2, 5]])
    assert result[0] == (2, pytest.approx(2 / 62))
    assert [i for i, _ in result] == [2, 1, 4, 3, 5]


def test_weights(task):
    assert [i for i, _ in task.rrf([[1], [2]], weights=[1, 3])] == [2, 1]
    with pytest.raises(ValueError):
        task.rrf([[1], [2]], weights=[1])


def test_repeats(task):
    assert task.rrf([[1, 1, 2]]) == [(1, pytest.approx(1 / 61)), (2, pytest.approx(1 / 62))]


def test_equal_scores_best_place_first(task):
    assert [i for i, _ in task.rrf([[9], [3]])] == [3, 9]


def test_depth(task):
    asked = []

    def words(query, n):
        asked.append(n)
        return [1, 2, 3][:n]

    assert task.hybrid("q", [words, lambda q, n: [3, 4, 5][:n]], k=1) == [3], "Документ на третьем месте в одном поиске"
    assert asked == [20]


def test_one_search_is_broken(task):
    def broken(query, n):
        raise ConnectionError("server is down")

    assert task.hybrid("q", [broken, lambda q, n: [3, 4]], k=2) == [3, 4]
    with pytest.raises(RuntimeError):
        task.hybrid("q", [broken], k=2)
