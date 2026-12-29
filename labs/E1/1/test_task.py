"""Real token counts were measured with the tokenizer of the course model."""
import pytest

MEASURED = [
    ("Поставщик обязуется передать товар в срок, указанный в спецификации, а покупатель — принять его и оплатить в течение десяти рабочих дней.", 31),
    ("Клиент сообщает, что курьер не приехал в согласованное время, и просит перенести доставку на следующий вторник.", 29),
    ("The supplier shall deliver the goods within the period stated in the specification, and the buyer shall accept and pay for them within ten business days.", 28),
    ("40702810500000012345 044525225 7707083893 1027700132195", 55),
    ("Счёт №4417 от 12.03.2025, ИНН 7707083893, сумма 184 350,00 руб., НДС 20%: 30 725,00 руб.", 65),
]


@pytest.mark.parametrize("text, real", MEASURED)
def test_estimate_is_within_30_percent(task, text, real):
    got = task.estimate_tokens(text)
    assert 0.7 * real <= got <= 1.3 * real, f"Оценка {got}, на самом деле {real}"


def test_never_zero(task):
    assert task.estimate_tokens("") == 1
