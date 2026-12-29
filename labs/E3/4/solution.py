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
    """Day of the year: "3 марта" → 62. None if this is not a date."""
    match = re.fullmatch(r"(\d{1,2}) ([а-я]+)", text)
    if not match or match[2] not in MONTHS:
        return None
    return DAYS_BEFORE[MONTHS.index(match[2])] + int(match[1])


def parse_card(text: str) -> dict[str, str] | None:
    card = {}
    for line in text.lower().splitlines():
        field, _, value = line.partition(":")
        if field.strip() in FIELDS:
            card[field.strip()] = value.strip()
    for field in FIELDS:
        value, allowed = card.get(field, ""), ALLOWED[field]
        if (parse_date(value) is None) if allowed is None else (value not in allowed):
            return None
    return card


def days_passed(card: dict[str, str]) -> int:
    return parse_date(card["сегодня"]) - parse_date(card["получен"])


def decide(card: dict[str, str]) -> str:
    days = days_passed(card)
    if card["состояние"] == "сломан":
        return "ДА" if days <= 365 else "НЕТ"
    if card["категория"] != "другое":
        return "НЕТ"
    return "ДА" if days <= 14 and card["упаковка"] == "целая" else "НЕТ"


def handle(letter: str, extract: Callable[[str], str], write: Callable[[str, str], str]) -> dict:
    card = parse_card(extract(letter))
    if card is None or days_passed(card) < 0:
        return {"decision": "ЧЕЛОВЕКУ", "card": card, "reply": None}
    decision = decide(card)
    return {"decision": decision, "card": card, "reply": write(letter, decision)}
