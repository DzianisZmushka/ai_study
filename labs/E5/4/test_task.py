import pytest


def test_kind_judge(task):
    r = task.agreement([True] * 8 + [False] * 2, [True] * 10)
    assert r == {"agree": 0.8, "kappa": pytest.approx(0), "caught": 0, "false_alarm": 0}, "80% совпадений, а пользы ноль"


def test_useful_judge(task):
    r = task.agreement([True, True, True, False, False], [True, True, False, False, False])
    assert r["kappa"] == pytest.approx(0.32 / 0.52) and r["caught"] == 1 and r["false_alarm"] == pytest.approx(1 / 3)


def test_edges(task):
    r = task.agreement([True, True], [True, True])
    assert r["kappa"] == 0 and r["caught"] is None and r["false_alarm"] == 0
    for bad in (([], []), ([True], [True, False])):
        with pytest.raises(ValueError):
            task.agreement(*bad)


@pytest.mark.parametrize(("text", "expected"), [
    ("НЕВЕРНО", False), ("ВЕРНО", True), ("Срок назван правильно.\n**Верно.**\n\n", True),
    ("Ответ не может быть ВЕРНО понят", None), ("ВЕРНО\nНет, сумма другая.\nНЕВЕРНО", False), ("", None), ("Частично верно", None)])
def test_verdict(task, text, expected):
    assert task.read_verdict(text) is expected
