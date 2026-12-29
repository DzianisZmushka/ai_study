import pytest

LABELS = ["СТОП", "РЕМОНТ", "ЗАМЕТКА"]


@pytest.mark.parametrize("answer, expected", [
    ("СТОП", "СТОП"),
    ("**РЕМОНТ**", "РЕМОНТ"),
    ("Срочность: заметка.", "ЗАМЕТКА"),
    ("СТОП. Да, именно стоп", "СТОП"),
    ("«Ремонт» — линия работает", "РЕМОНТ"),
])
def test_wrapped_answer(task, answer, expected):
    assert task.normalize(answer, LABELS) == expected


@pytest.mark.parametrize("answer", ["", "давление", "Не могу определить"])
def test_unknown_answer_is_not_invented(task, answer):
    assert task.normalize(answer, LABELS) is None


def test_two_labels_are_not_an_answer(task):
    assert task.normalize("СТОП или РЕМОНТ, зависит от запаха", LABELS) is None


def test_part_of_a_word(task):
    assert task.normalize("Сломан стопор", LABELS) is None
    assert task.normalize("Стопор сломан, нужен ремонт", LABELS) == "РЕМОНТ"
