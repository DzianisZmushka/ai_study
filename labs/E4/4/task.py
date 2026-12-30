"""The model read 12 invoices. AI wrote a check "is this value really in the document" and a report by fields.
The check lets invented values through and refuses good ones. Fix it.

grounded(value, text) returns True if the value is in the text of the document:
- None: always True (nothing was stated);
- str that looks like YYYY-MM-DD: the same date in the text as 04.03.2025, 9.07.2025, 03/06/25, 2025-03-04
  or "7 апреля 2025"; day first, then month;
- other str: the text contains it; case, line breaks, double spaces, kinds of quotes do not matter,
  but it must be whole: "31" is not in "2025/08-31", "318" is not in "3180";
- number: the text contains this number written as 9500, 9 500,00, 9.500,00, 9,500.00 or 9500.0.
  Whole again: 500 is not in "9 500,00".

by_field(answers, truths) returns {field: share of right answers}. Only an equal value is right.
"""
import re

MONTHS = ["января", "февраля", "марта", "апреля", "мая", "июня",
          "июля", "августа", "сентября", "октября", "ноября", "декабря"]


def grounded(value, text: str) -> bool:
    if isinstance(value, float):
        value = f"{value:g}"
    return str(value).lower() in text.lower().replace(" ", "")


def by_field(answers: list[dict], truths: list[dict]) -> dict[str, float]:
    right = sum(answer == truth for answer, truth in zip(answers, truths))
    return {field: right / len(truths) for field in truths[0]}
