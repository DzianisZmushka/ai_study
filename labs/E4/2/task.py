"""AI wrote a check of invoices with Pydantic and a retry. Wrong invoices still get into the accounting. Fix it.

Invoice must refuse:
- a date that does not exist or is later than today (pass the field type to Pydantic, do not parse by hand);
- total less than or equal to zero;
- vat greater than or equal to total, or negative. vat may be None;
- a wrong sum: net + vat must be equal to total to within 0.01 (net is the sum without VAT; no vat: net == total);
- an unknown field.

extract(text, ask, attempts=3): ask(messages) returns the answer of the model as text.
- returns (invoice, []) when the answer is right;
- after a wrong answer asks again: the same messages, then the wrong answer (role assistant), then a message
  from user with the text of the error;
- after the last wrong attempt returns (None, [text of every error]). It never raises and never returns wrong data.
"""
from collections.abc import Callable
from datetime import date

from pydantic import BaseModel, ValidationError

PROMPT = """Извлеки данные из счёта. Верни JSON с полями:
supplier — кто выставил счёт, с формой собственности
number — номер счёта, null если номера нет
date — дата счёта в виде ГГГГ-ММ-ДД
net — сумма без НДС, число
vat — сумма НДС, число, null если НДС нет
total — вся сумма счёта с НДС, число"""


class Invoice(BaseModel):
    supplier: str
    number: str | None
    date: str
    net: float
    vat: float | None
    total: float


def extract(text: str, ask: Callable[[list[dict]], str], attempts: int = 3) -> tuple[Invoice | None, list[str]]:
    messages = [{"role": "system", "content": PROMPT}, {"role": "user", "content": text}]
    errors = []
    for _ in range(attempts):
        answer = ask(messages)
        try:
            return Invoice.model_validate_json(answer), []
        except ValidationError as error:
            errors.append(str(error))
            messages.append({"role": "user", "content": "Ошибка, попробуй ещё раз."})
    return Invoice.model_construct(**{}), errors
