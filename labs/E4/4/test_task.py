import json
from pathlib import Path

import pytest

TEXT = "ООО «Гранит»  счет №0092\nот 03/06/25, договор 2025/08-31\nщебень = 16 200\nНДС 2.700,00\nВсего 7 436,40"


@pytest.mark.parametrize("value", [None, 'ООО "гранит"', "ООО «Гранит» счет", "0092", "2025/08-31", 16200, 16200.0,
                                   2700.0, 7436.4, "2025-06-03"])
def test_value_from_the_document(task, value):
    assert task.grounded(value, TEXT) is True


@pytest.mark.parametrize("value", ["ООО «Гранит», частное предприятие", "92", "31", 200.0, 18900.0, 436.4, 74.0,
                                   "2025-03-06", "2025-06-04"])
def test_invented_value(task, value):
    assert task.grounded(value, TEXT) is False


@pytest.mark.parametrize("text", ["от 7 апреля 2025г.", "7.04.2025", "07/04/25", "2025-04-07"])
def test_dates(task, text):
    assert task.grounded("2025-04-07", text) and not task.grounded("2025-04-08", text)


@pytest.mark.parametrize("text", ["9500", "9 500,00", "9.500,00", "9,500.00", "9500.0"])
def test_numbers(task, text):
    assert task.grounded(9500.0, f"Итого {text} руб.") and not task.grounded(500.0, f"Итого {text} руб.")


def test_all_true_values_are_found(task):
    for invoice in json.loads((Path(__file__).parents[1] / "invoices.json").read_text(encoding="utf-8")):
        for field, value in invoice["truth"].items():
            assert task.grounded(value, invoice["text"]), f"{field} = {value!r} есть в счёте, а функция не нашла"


def test_accuracy_by_field(task):
    truths = [{"number": "1", "vat": None}, {"number": "2", "vat": 5.0}]
    answers = [{"number": "1", "vat": 0.0}, {"number": "2"}]
    assert task.by_field(answers, truths) == {"number": 1.0, "vat": 0.0}
    assert task.by_field([{"vat": 1.0}, {"vat": 5.0}], [{"vat": None}, {"vat": 5.0}]) == {"vat": 0.5}
