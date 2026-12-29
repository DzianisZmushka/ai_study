import pytest

GOOD = {"состояние": "исправен", "категория": "другое", "упаковка": "целая", "получен": "3 марта", "сегодня": "12 марта"}


def text(**changes):
    return "\n".join(f"{field.capitalize()}: {value}" for field, value in (GOOD | changes).items())


def test_card_is_parsed(task):
    assert task.parse_card("Вот карточка:\n" + text(категория=" Бельё ")) == GOOD | {"категория": "бельё"}


@pytest.mark.parametrize("card", [
    "Не могу определить",
    text().replace("Упаковка: целая\n", ""),
    text(упаковка="неизвестно"),
    text(состояние="скорее сломан"),
    text(получен="не указано"),
])
def test_bad_card_is_refused(task, card):
    assert task.parse_card(card) is None


@pytest.mark.parametrize("changes, expected", [
    ({}, "ДА"),
    ({"упаковка": "нарушена"}, "НЕТ"),
    ({"категория": "косметика"}, "НЕТ"),
    ({"сегодня": "17 марта"}, "ДА"),
    ({"сегодня": "18 марта"}, "НЕТ"),
    ({"состояние": "сломан", "категория": "бельё", "упаковка": "нарушена", "сегодня": "20 июня"}, "ДА"),
])
def test_rules(task, changes, expected):
    assert task.decide(GOOD | changes) == expected


def test_whole_chain(task):
    result = task.handle("письмо", lambda letter: text(), lambda letter, decision: f"{letter}: {decision}")
    assert result == {"decision": "ДА", "card": GOOD, "reply": "письмо: ДА"}


@pytest.mark.parametrize("card, parsed", [
    (text(упаковка="неизвестно"), None),
    (text(сегодня="1 января"), GOOD | {"сегодня": "1 января"}),
])
def test_doubt_goes_to_a_person(task, card, parsed):
    def write(letter, decision):
        raise AssertionError("Клиенту ушло письмо, хотя решение должен принять человек")
    assert task.handle("письмо", lambda letter: card, write) == {"decision": "ЧЕЛОВЕКУ", "card": parsed, "reply": None}
