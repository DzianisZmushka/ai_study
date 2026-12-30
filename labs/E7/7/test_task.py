import pytest

FOUND = [{"doc": "a.md", "score": 0.4}, {"doc": "b.md", "score": 0.6}, {"doc": "b.md", "score": 0.5}, {"doc": "c.md", "score": 0.3}]


def test_refused(task):
    assert task.refused("К сожалению, в документах этого нет.")
    assert not task.refused("Нет, открытую пачку вернуть нельзя [1].")
    assert not task.refused("Скидки 5% в документах этого нет, но есть 7% [2].")


@pytest.mark.parametrize("found, answer, problems, reason", [
    ([], "30 дней [1]", [], "не найдено"),
    ([{"doc": "a", "score": 0.29}], "30 дней [1]", [], "не найдено"),
    (FOUND, "В документах этого нет", ["нет ссылок"], "модель не нашла ответа"),
    (FOUND, "48 дней [1]", ["числа нет в источнике: 48", "нет источника [7]"], "не подтверждено: числа нет в источнике: 48; нет источника [7]")])
def test_not_shown(task, found, answer, problems, reason):
    assert task.decide("q", found, answer, problems, 0.3) == {"show": False, "reason": reason}


def test_shown(task):
    assert task.decide("q", FOUND, "Нет, нельзя [1]", [], 0.6) == {"show": True, "reason": ""}


def test_message(task):
    assert task.message({"show": True, "reason": ""}, "30 дней [1]", FOUND) == "30 дней [1]"
    text = task.message({"show": False, "reason": "x"}, "48 дней [1]", FOUND)
    assert "b.md" in text and "a.md" in text and "c.md" not in text and text.count("b.md") == 1
    assert text.index("b.md") < text.index("a.md") and "48" not in text and "передам специалисту" in text
    assert "передам специалисту" in task.message({"show": False, "reason": "x"}, "", [])


def test_rates(task):
    def row(has, shown, right=False):
        return {"has_answer": has, "shown": shown, "right": right}

    r = task.rates([row(True, True, True), row(True, True, True), row(True, True), row(True, False), row(False, False), row(False, True)])
    assert r == {"answered": 0.5, "wrong": 0.5, "false_refusal": 0.25, "caught": 0.5}
    assert task.rates([row(True, False)]) == {"answered": 0, "wrong": None, "false_refusal": 1, "caught": None}
