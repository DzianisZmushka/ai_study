import math

import pytest


def test_words(task):
    assert task.words("Код E12, артикул ZH-5804.") == ["код", "e12", "артикул", "zh-5804"]
    assert task.words("Обновление 3.2 — готово") == task.words("обновления 3.2 готово")
    assert task.words("Счёт") == task.words("счет")


def test_code_with_a_comma(task):
    index = task.BM25(["Ошибка E05, нет давления", "Ошибка E12, датчик"])
    assert [n for n, _ in index.search("E12?", 5)] == [1]


def test_word_forms(task):
    index = task.BM25(["Чистка молочной системы", "Доставка зёрен"])
    assert index.search("молочную", 5)[0][0] == 0


def test_formula(task):
    index = task.BM25(["а-1 б-1", "а-1 в-1 г-1 д-1"])
    [(first, high), (second, low)] = index.search("а-1", 5)
    idf = math.log(1 + 0.5 / 2.5)
    assert (first, second) == (0, 1), "Короткий текст с тем же словом важнее"
    assert high == pytest.approx(idf * 2.5 / (1 + 1.5 * (0.25 + 0.75 * 2 / 3)))
    assert low == pytest.approx(idf * 2.5 / (1 + 1.5 * (0.25 + 0.75 * 4 / 3)))


def test_rare_word_matters_more(task):
    texts = ["машина x-1 машина машина", "машина y-1", "машина z-1", "машина q-1"]
    assert task.BM25(texts).search("машина y-1", 1)[0][0] == 1


def test_repeats_in_the_question_do_not_count(task):
    index = task.BM25(["x-1", "y-1"])
    assert index.search("x-1 x-1 x-1", 1) == index.search("x-1", 1)


def test_nothing_found(task):
    assert task.BM25(["x-1", "y-1"]).search("z-1", 5) == []
