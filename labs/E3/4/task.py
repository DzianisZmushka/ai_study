"""AI turned one big prompt into a chain: the model fills a card with facts, code decides, the model writes a reply.
The idea is right, the code is not: it approves returns that nobody checked. Fix it.

parse_card(text) returns {field: value} for the five FIELDS (values in lower case, no spaces around) or None:
- None if a field is missing, or its value is not allowed by ALLOWED (None there means "a date", see parse_date);
- other lines in the text are ignored.

decide(card) returns "ДА" or "НЕТ". The rules, in this order:
  1. a broken thing: "ДА" if no more than 365 days have passed;
  2. a category other than "другое": "НЕТ";
  3. the rest: "ДА" if no more than 14 days have passed and the packaging is intact, otherwise "НЕТ".

handle(letter, extract, write) runs the chain: extract(letter) returns the text of the card,
write(letter, decision) returns the reply to the client.
- Result: {"decision": ..., "card": parsed card or None, "reply": ...}.
- No card, or today is earlier than the purchase: decision "ЧЕЛОВЕКУ", reply None, write is NOT called.
"""
import re
from collections.abc import Callable

FIELDS = ["состояние", "категория", "упаковка", "получен", "сегодня"]
ALLOWED = {
    "состояние": {"сломан", "исправен"},
    "категория": {"бельё", "лекарство", "косметика", "другое"},
    "упаковка": {"целая", "нарушена"},
    "получен": None,
    "сегодня": None,
}
MONTHS = ["января", "февраля", "марта", "апреля", "мая", "июня",
          "июля", "августа", "сентября", "октября", "ноября", "декабря"]
DAYS_BEFORE = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]


def parse_date(text: str) -> int | None:
    """Day of the year: "3 марта" → 62. None if this is not a date. Correct, do not change."""
    match = re.fullmatch(r"(\d{1,2}) ([а-я]+)", text)
    if not match or match[2] not in MONTHS:
        return None
    return DAYS_BEFORE[MONTHS.index(match[2])] + int(match[1])


def parse_card(text: str) -> dict[str, str] | None:
    card = {}
    for line in text.lower().splitlines():
        field, _, value = line.partition(":")
        card[field.strip()] = value.strip()
    return card


def decide(card: dict[str, str]) -> str:
    days = (parse_date(card["сегодня"]) or 0) - (parse_date(card["получен"]) or 0)
    if card["категория"] != "другое":
        return "НЕТ"
    if card["состояние"] == "сломан" and days <= 365:
        return "ДА"
    return "ДА" if days <= 14 and card["упаковка"] != "нарушена" else "НЕТ"


def handle(letter: str, extract: Callable[[str], str], write: Callable[[str, str], str]) -> dict:
    card = parse_card(extract(letter))
    decision = decide(card)
    return {"decision": decision, "card": card, "reply": write(letter, decision)}
