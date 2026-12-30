import json
from datetime import date, timedelta

import pytest
from pydantic import ValidationError

GOOD = {"supplier": "ООО «Луч»", "number": "7", "date": "2025-03-04", "net": 100.0, "vat": 20.0, "total": 120.0}


def test_good_invoice(task):
    invoice = task.Invoice(**GOOD)
    assert invoice.date == date(2025, 3, 4) and invoice.total == 120
    assert task.Invoice(**GOOD | {"vat": None, "total": 100.0}).vat is None


@pytest.mark.parametrize("change", [
    {"date": "2025-02-30"},
    {"date": "04.03.2025"},
    {"date": (date.today() + timedelta(days=2)).isoformat()},
    {"net": 0.0, "vat": 0.0, "total": 0.0},
    {"net": 0.0, "vat": 120.0},
    {"net": 140.0, "vat": -20.0},
    {"total": 119.0},
    {"vat": None},
    {"currency": "RUB"},
])
def test_wrong_invoice_is_refused(task, change):
    with pytest.raises(ValidationError):
        task.Invoice(**GOOD | change)


def test_kopecks(task):
    task.Invoice(**GOOD | {"net": 0.1, "vat": 0.2, "total": 0.3})


def model(*answers):
    """A fake model: gives the answers in turn and remembers the requests."""
    queue, asked = list(answers), []

    def ask(messages):
        asked.append([dict(m) for m in messages])
        return queue.pop(0)
    ask.asked = asked
    return ask


def test_error_is_shown_to_the_model(task):
    wrong = json.dumps(GOOD | {"total": 119.0}, ensure_ascii=False)
    ask = model(wrong, json.dumps(GOOD))
    invoice, errors = task.extract("счёт", ask)
    assert invoice.total == 120 and errors == []
    first, second = ask.asked
    assert second[: len(first)] == first
    assert [m["role"] for m in second[len(first):]] == ["assistant", "user"]
    assert second[-2]["content"] == wrong, "Модель должна видеть свой неверный ответ"
    assert "119" in second[-1]["content"], "В сообщении нет самой ошибки"


def test_gives_up(task):
    ask = model("не JSON", "{}", json.dumps(GOOD | {"date": "2025-02-30"}))
    invoice, errors = task.extract("счёт", ask)
    assert invoice is None and len(errors) == 3 == len(ask.asked)


def test_number_of_attempts(task):
    ask = model("нет", "нет")
    assert task.extract("счёт", ask, attempts=2)[0] is None and len(ask.asked) == 2


@pytest.mark.model
def test_real_model(task):
    from common.llm import ask
    text = "ООО «Вектор»\nСчёт № 318 от 04.03.2025\nИтого без НДС: 9 500,00\nНДС 20%: 1 900,00\nВсего: 11 400,00 руб."
    invoice, errors = task.extract(text, lambda messages: ask(
        messages, temperature=0, max_tokens=200, response_format={"type": "json_object"}))
    assert invoice and invoice.total == 11400, errors
