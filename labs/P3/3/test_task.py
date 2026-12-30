import pytest

T = [["Невский", 4100.5], ["Озерки", 2300.0]]


def test_order_does_not_matter(task):
    assert task.same(T, [(2300, "Озерки"), (4100.5, "Невский")])


def test_extra_columns(task):
    assert task.same(T, [(1, "Невский", 4100.5), (2, "Озерки", 2300)]), "Лишний id не делает ответ неверным"
    assert task.same(T, [(1, "Невский", 4100.5, 40), (2, "Озерки", 2300, 60)]), "Две лишние колонки ещё можно"
    assert not task.same(T, [(1, 2, 3, "Невский", 4100.5), (1, 2, 3, "Озерки", 2300)]), "Три лишние колонки — это уже не ответ"
    assert not task.same(T, [("Невский",), ("Озерки",)]), "Колонки с числом нет"


def test_one_column_for_all_rows(task):
    assert not task.same([["а", 5], ["б", 7]], [("а", 5, 0), ("б", 0, 7)]), "Число каждый раз в другой колонке"


@pytest.mark.parametrize("got, ok", [(17.28, True), (17.284, True), (17.3, True), (17, True), (17.4, False), (17.2, False), (18, False), (0.1728, False)])
def test_rounding(task, got, ok):
    assert task.same([[17.28]], [(got,)]) == ok


def test_small_numbers_are_not_rounded_to_whole(task):
    assert not task.same([[1.62]], [(2,)]) and task.same([[1.62]], [(1.6,)])


def test_counts_are_exact(task):
    assert not task.same([[713]], [(712,)]) and task.same([[713]], [(713.0,)])


def test_repeats_and_missing_rows(task):
    assert not task.same([["а", 1], ["а", 1], ["б", 2]], [("а", 1), ("б", 2), ("б", 2)])
    assert not task.same(T, [("Невский", 4100.5)])


def test_years_hours_months(task):
    assert task.same([["2025", 5]], [(2025, 5)]) and task.same([[8, 5]], [("08", 5)])
    assert task.same([["2025-03", 5], ["2025-04", 6]], [("03", 5), ("04", 6)])
    assert not task.same([["2024-03", 5], ["2025-04", 6]], [("03", 5), ("04", 6)]), "Годы разные, по «03» не понять, какой"
    assert not task.same([["2025-03", 5]], [("04", 5)])


def test_text(task):
    assert task.same([["Невский", 5]], [(" Невский ", 5)]), "Пробелы по краям"
    assert task.same([[17.28]], [("17.28",)]) and task.same([["а", 17.28]], [("а", "17.3 %")]), "printf в SQL возвращает текст, но число верное"
    assert not task.same([[17.28]], [("17.4%",)]) and not task.same([["Невский", 5]], [("Озерки", 5)])


def test_none(task):
    assert not task.same([[0]], [(None,)]) and task.same([["а", None]], [("а", None)])


QUESTION, NO = {"kind": "answer", "truth": [[100]]}, {"kind": "no_data"}


@pytest.mark.parametrize("question, outcome, name", [
    (QUESTION, {"status": "answer", "rows": [(100,)]}, "right"), (QUESTION, {"status": "answer", "rows": [(10000,)]}, "silent"),
    (QUESTION, {"status": "refuse"}, "refused"), (QUESTION, {"status": "error"}, "loud"), (NO, {"status": "refuse"}, "right_refusal"),
    (NO, {"status": "answer", "rows": [(0,)]}, "invented"), (NO, {"status": "error"}, "loud"), ({"kind": "clarify"}, {"status": "answer", "rows": [("Аверина",)]}, "invented")])
def test_verdict(task, question, outcome, name):
    assert task.verdict(question, outcome) == name


def test_empty_answer_is_seen_by_a_person(task):
    assert task.verdict(QUESTION, {"status": "answer", "rows": [(None,)]}) == "loud"
    assert task.verdict(NO, {"status": "answer", "rows": []}) == "loud", "Пустая таблица — не выдуманное число"
