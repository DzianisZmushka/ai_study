import pytest

OPTIONS = ["связь", "оплата", "тариф", "тариф семейный"]
VOCAB = ["связ", "связка", "ь", "опл", "ата", "та", "тариф", " семейный", "другое", "!"]


def test_only_beginnings_of_options(task):
    assert task.allowed("", OPTIONS, VOCAB) == {"связ", "опл", "тариф"}
    assert task.allowed("связ", OPTIONS, VOCAB) == {"ь"}


def test_end_only_after_whole_option(task):
    assert task.allowed("связь", OPTIONS, VOCAB) == {task.END}
    assert task.allowed("тариф", OPTIONS, VOCAB) == {task.END, " семейный"}, "Короткий вариант — начало длинного"


def test_dead_end_is_closed(task):
    assert task.allowed("", ["связь", "оплата"], ["св", "связ", "ь", "опл", "ата"]) == {"связ", "опл"}, (
        "После «св» нечем продолжить: токена «язь» нет")


def scores(**best):
    return lambda prefix: {token: best.get(token, 0) for token in [*VOCAB, "<end>"]}


@pytest.mark.parametrize("best, expected", [
    ({"связка": 9, "опл": 2, "связ": 5}, "связь"),
    ({"другое": 9, "опл": 5, "та": 8}, "оплата"),
    ({"тариф": 9, " семейный": 5, "<end>": 7}, "тариф"),
    ({"тариф": 9, " семейный": 7, "<end>": 5}, "тариф семейный"),
])
def test_best_allowed_token_wins(task, best, expected):
    assert task.decode(OPTIONS, VOCAB, scores(**best)) == expected
