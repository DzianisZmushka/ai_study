import pytest


def rows(n):
    return [{"text": f"гайка м{i}", "card": f"гайка | ? | M{i} | ? | ?", "tag": "простая" if i % 2 else "сленг"} for i in range(1, n + 1)]


def answers(cases, marks):
    """+ the right card, - a wrong one"""
    return {row["text"]: row["card"] if mark == "+" else "гайка | ? | M99 | ? | ?" for row, mark in zip(cases, marks)}


def test_pairs(task):
    """Исправленное и сломанное по строкам, а не разница сумм"""
    cases = rows(5)
    got = task.pairs(cases, answers(cases, "+---+"), answers(cases, "-+++-"))
    assert got["fixed"] == ["гайка м2", "гайка м3", "гайка м4"] and got["broken"] == ["гайка м1", "гайка м5"], got


@pytest.mark.parametrize("before, after, p", [("-----+", "++++++", 0.0625), ("-----+", "+++++-", 0.21875), ("++-", "++-", 1), ("+-", "-+", 1),
                                              ("+++----------", "---++++++++++", 0.092285)])
def test_sign_test(task, before, after, p):
    """Знаковый тест: 5 исправлено и 0 сломано — это 2 · 1/32"""
    cases = rows(len(before))
    assert task.pairs(cases, answers(cases, before), answers(cases, after))["p"] == pytest.approx(p, abs=1e-5)


def test_lost_answer(task):
    """Прогон оборвался: это ошибка, а не неверный ответ"""
    cases = rows(3)
    with pytest.raises(KeyError):
        task.pairs(cases, answers(cases, "+++"), answers(cases[:2], "++"))
    with pytest.raises(KeyError):
        task.pairs(cases, answers(cases[:2], "++"), answers(cases, "+++"))


def test_by_tag(task):
    cases = rows(5)
    got = task.by_tag(cases, answers(cases, "+-+++"))
    assert got == {"простая": (3, 3), "сленг": (1, 2)} and list(got) == ["простая", "сленг"]


@pytest.mark.parametrize("one, two, status", [
    ("гайка | ? | M8 | ? | цинк", "гайка | ? | M8 | ? | цинк", "auto"),
    ("гайка | ? | M8 | ? | цинк", "гайка |  ? | M8 | ? | цинк ", "auto"),
    ("гайка | ? | M8 | ? | цинк", "гайка | ? | M8 | ? | ?", "человек"),
    ("гайка | ? | M9 | ? | цинк", "гайка | ? | M9 | ? | цинк", "человек")])
def test_agree(task, one, two, status):
    """Совпали и сомнений нет. Одинаково неверный размер не проходит, лишний пробел не мешает"""
    card, got = task.agree("гайка м8 оц", one, two)
    assert got == status and (status == "auto" or card == one)
