from typing import Literal

import pytest


def book(client_id: int, day: str, part: Literal["утро", "вечер"] = "утро", tags: list[str] = None):
    """Записать клиента на выезд мастера.
    День должен быть свободным.

    :param client_id: номер клиента, не телефон
    :param day: дата ГГГГ-ММ-ДД
    :param part: половина дня
    :param tags: метки
    """


def test_describe(task):
    f = task.describe(book)["function"]
    assert f["name"] == "book" and f["description"] == "Записать клиента на выезд мастера.\nДень должен быть свободным."
    assert f["parameters"] == {"type": "object", "additionalProperties": False, "required": ["client_id", "day"], "properties": {
        "client_id": {"type": "integer", "description": "номер клиента, не телефон"}, "day": {"type": "string", "description": "дата ГГГГ-ММ-ДД"},
        "part": {"type": "string", "enum": ["утро", "вечер"], "description": "половина дня"},
        "tags": {"type": "array", "items": {"type": "string"}, "description": "метки"}}}


def test_no_description_is_a_mistake(task):
    def bad(phone: str):
        """Найти клиента."""

    with pytest.raises(ValueError, match="phone"):
        task.describe(bad)


def test_unknown_type(task):
    def bad(x: dict):
        """Т

        :param x: что угодно"""

    def untyped(y):
        """Т

        :param y: что угодно"""

    with pytest.raises(ValueError, match="x"):
        task.describe(bad)
    with pytest.raises(ValueError, match="y"):
        task.describe(untyped)


@pytest.mark.parametrize("arguments, texts", [
    ({"client_id": 101, "day": "2026-02-05"}, []),
    ({"day": "2026-02-05"}, ["нет аргумента client_id: номер клиента, не телефон"]),
    ({"client_id": "101", "day": 5}, ["client_id: нужен integer, пришло '101'", "day: нужен string, пришло 5"]),
    ({"client_id": True, "day": "x"}, ["client_id: нужен integer, пришло True"]),
    ({"client_id": 1, "day": "x", "part": "ночь"}, ["part: можно только утро, вечер, пришло 'ночь'"]),
    ({"client": 1, "day": "x"}, ["нет аргумента client_id: номер клиента, не телефон", "лишний аргумент client, есть только: client_id, day, part, tags"])])
def test_mistakes(task, arguments, texts):
    assert task.mistakes(arguments, task.describe(book)) == texts


def test_integer_is_a_number(task):
    def f(x: float, ok: bool):
        """Т

        :param x: число
        :param ok: да или нет"""

    assert task.mistakes({"x": 5, "ok": False}, task.describe(f)) == []
    assert task.mistakes({"x": True, "ok": 1}, task.describe(f)) == ["x: нужен number, пришло True", "ok: нужен boolean, пришло 1"]
