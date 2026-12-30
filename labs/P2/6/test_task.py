import pytest

PRICE = {"doc": "Прайс 2026, 2026-01-15", "file": "price.csv", "text": "Прайс 2026\nТехника = GD-30; сутки = 4 900\nТехника = Э-18; сутки = 12 500"}
PRICE2 = PRICE | {"text": "Прайс 2026\nТехника = ВП-90; сутки = 1 600"}
FUEL = {"doc": "Топливо, 2026-02-10", "file": "fuel.md", "text": "Топливо\nТехнику выдаём с полным баком.\nНедолив: 110 ₽ за литр и 500 ₽ за заправку."}
RULES = {"doc": "Правила, 2026-02-01", "file": "rules.md", "text": "Правила > Срок\nСутки проката — 24 часа."}


@pytest.mark.parametrize("before, after", [
    ("Цена 5 [1, 2].", "Цена 5 [1][2]."), ("[1;2]", "[1][2]"), ("[1 и 2]", "[1][2]"), ("[источник 2]", "[2]"),
    ("[Источники 1, 2, 3]", "[1][2][3]"), ("[ №2 ]", "[2]"), ("[1][3]", "[1][3]"), ("цена [по прайсу] 4 900 [1]", "цена [по прайсу] 4 900 [1]")])
def test_marks(task, before, after):
    assert task.normalize(before) == after


def test_quote_is_the_closest_line(task):
    assert task.quote("За литр возьмём 110 ₽ [2].", FUEL["text"]) == "Недолив: 110 ₽ за литр и 500 ₽ за заправку."


def test_quote_is_not_the_headings(task):
    assert task.quote("Срок по правилам [1].", "Правила > Срок по правилам\nСутки проката — 24 часа.") == "Сутки проката — 24 часа."


def test_mark_is_not_a_word(task):
    assert task.quote("Цена выросла [4].", "Прайс\nСрок — 4 дня.\nЦена — 500 ₽.") == "Цена — 500 ₽."


def test_quote_is_short(task):
    assert task.quote("а", "Т\n" + "а " * 200) == ("а " * 75).rstrip() + "…"


def test_quote_of_one_line(task):
    assert task.quote("сутки", "Сутки — 24 часа") == "Сутки — 24 часа"


def test_only_cited_sources(task):
    assert task.render("За литр 110 ₽ [3].", [PRICE, RULES, FUEL]) == (
        "За литр 110 ₽ [1].\n\nИсточники:\n[1] Топливо, 2026-02-10: «Недолив: 110 ₽ за литр и 500 ₽ за заправку.»")


def test_numbers_follow_the_text(task):
    r = task.render("Недолив 110 ₽ за литр [3]. Сутки Э-18 стоят 12 500 [1].", [PRICE, RULES, FUEL])
    assert r == ("Недолив 110 ₽ за литр [1]. Сутки Э-18 стоят 12 500 [2].\n\nИсточники:\n"
                 "[1] Топливо, 2026-02-10: «Недолив: 110 ₽ за литр и 500 ₽ за заправку.»\n[2] Прайс 2026, 2026-01-15: «Техника = Э-18; сутки = 12 500»")


def test_quote_is_for_the_first_sentence(task):
    r = task.render("Технику выдаём с полным баком [1]. Недолив: 110 ₽ за литр и 500 ₽ за заправку [1].", [FUEL])
    assert r.endswith("«Технику выдаём с полным баком.»"), "цитата подобрана ко всему ответу, а не к предложению с первой ссылкой"


def test_two_pieces_of_one_file(task):
    r = task.render("Сутки GD-30 стоят 4 900 [1][2]. Ещё есть ВП-90 [2].", [PRICE, PRICE2])
    assert r == "Сутки GD-30 стоят 4 900 [1]. Ещё есть ВП-90 [1].\n\nИсточники:\n[1] Прайс 2026, 2026-01-15: «Техника = GD-30; сутки = 4 900»"


def test_mark_without_source(task):
    assert task.render("Сутки — 24 часа [1][7].", [RULES]) == "Сутки — 24 часа [1].\n\nИсточники:\n[1] Правила, 2026-02-01: «Сутки проката — 24 часа.»"
    assert task.render("Сутки — 24 часа [7].", [RULES]) == "Сутки — 24 часа."
    assert task.render("Привет.", [RULES]) == "Привет."
