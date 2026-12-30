from collections.abc import Callable
from datetime import date

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

PROMPT = """Извлеки данные из счёта. Верни JSON с полями:
supplier — кто выставил счёт, с формой собственности
number — номер счёта, null если номера нет
date — дата счёта в виде ГГГГ-ММ-ДД
net — сумма без НДС, число
vat — сумма НДС, число, null если НДС нет
total — вся сумма счёта с НДС, число"""


class Invoice(BaseModel):
    model_config = ConfigDict(extra="forbid")

    supplier: str
    number: str | None
    date: date
    net: float
    vat: float | None = Field(ge=0)
    total: float = Field(gt=0)

    @model_validator(mode="after")
    def check(self):
        if self.date > date.today():
            raise ValueError(f"дата {self.date} ещё не наступила")
        vat = self.vat or 0
        if vat >= self.total:
            raise ValueError(f"НДС {vat} не может быть больше или равен total {self.total}")
        if abs(self.net + vat - self.total) > 0.01:
            raise ValueError(f"net {self.net} + vat {vat} = {self.net + vat:.2f}, а total {self.total}")
        return self


def explain(error: ValidationError) -> str:
    return "; ".join(f"{'.'.join(map(str, e['loc'])) or 'счёт'}: {e['msg']}" for e in error.errors())


def extract(text: str, ask: Callable[[list[dict]], str], attempts: int = 3) -> tuple[Invoice | None, list[str]]:
    start = [{"role": "system", "content": PROMPT}, {"role": "user", "content": text}]
    messages, errors = start, []
    for _ in range(attempts):
        answer = ask(messages)
        try:
            return Invoice.model_validate_json(answer), []
        except ValidationError as error:
            errors.append(explain(error))
            # Only the last wrong answer: a long list of mistakes confuses the model and fills the window.
            messages = [*start, {"role": "assistant", "content": answer},
                        {"role": "user", "content": f"Проверка нашла ошибку: {errors[-1]}. "
                                                    "Перечитай счёт и верни исправленный JSON."}]
    return None, errors
