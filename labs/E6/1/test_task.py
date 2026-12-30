import pytest

# the first number: "about water", the second: "about money"
VECTORS = {"лужа под машиной": [9, 1], "течёт шланг": [8, 1], "верните деньги": [1, 9], "возврат оплаты": [1, 8], "мокрый пол": [8, 2]}


def test_distance(task):
    assert task.distance([0, 0], [3, 4]) == 5
    assert task.distance([1, 9], [9, 1]) == pytest.approx(128 ** 0.5), "Суммы равны, а векторы далеки"
    with pytest.raises(ValueError):
        task.distance([1], [1, 2])


def test_meaning_not_letters(task):
    assert task.nearest(VECTORS, "лужа под машиной", 2) == ["течёт шланг", "мокрый пол"]
    assert task.nearest(VECTORS, "верните деньги", 1) == ["возврат оплаты"]


def test_equal_distance(task):
    assert task.nearest({"я": [0], "б": [1], "а": [-1]}, "я", 5) == ["а", "б"]


def test_stranger(task):
    assert task.stranger({k: v for k, v in VECTORS.items() if k != "возврат оплаты"}) == "верните деньги"
    assert task.stranger({"б": [0], "а": [1]}) == "а"
