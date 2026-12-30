import numpy as np
import pytest

WORDS = [f"word{i % 20}" for i in range(200)]


def test_split_keeps_words_apart(task):
    train, test = task.split(WORDS, 0.25, seed=1)
    left, right = {WORDS[i] for i in train}, {WORDS[i] for i in test}
    assert not left & right, f"Слова есть в обеих частях: {sorted(left & right)[:3]}"
    assert len(right) == 5 and sorted([*train, *test]) == list(range(200))
    assert list(train) == sorted(train)
    assert len({WORDS[i] for i in task.split(WORDS, 0.28, seed=1)[1]}) == 6, "0,28 от 20 слов — 5,6, округляем до 6"


def test_split_seed(task):
    first, same, other = [list(task.split(WORDS, 0.25, seed=s)[1]) for s in (1, 1, 2)]
    assert first == same and first != other


def test_control_label_belongs_to_the_word(task):
    labels = task.control_labels(WORDS, seed=3)
    assert set(labels.tolist()) == {0, 1} and len(labels) == 200
    for word in set(WORDS):
        assert len({labels[i] for i, w in enumerate(WORDS) if w == word}) == 1, "У слова в разных строках разные метки: такое не выучить и не запомнить"
    assert labels.sum() == 100, "Половина слов должна получить 1"
    assert (task.control_labels(WORDS, 3) == labels).all()


def test_scaler_remembers_train(task):
    apply = task.scaler(np.array([[0.0, 5.0], [2.0, 5.0]]))
    assert apply(np.array([[1.0, 5.0]])) == pytest.approx(np.array([[0.0, 0.0]])), "Одна строка: среднее и разброс берутся из train"
    assert apply(np.array([[3.0, 5.0]]))[0, 0] == pytest.approx(2)


def test_report(task):
    good = task.report(0.93, 0.60, 0.50)
    assert good["selectivity"] == pytest.approx(0.33) and good["gain"] == pytest.approx(0.43) and good["meaningful"]
    assert not task.report(0.95, 0.94, 0.50)["meaningful"], "Зонд так же хорошо выучил бессмысленные метки"
    assert not task.report(0.91, 0.55, 0.90)["meaningful"], "90% даёт и ответ «всегда частый класс»"
    assert task.report(0.68, 0.51, 0.50)["meaningful"], "Умеренная точность тоже что-то значит, если контроль низкий"
