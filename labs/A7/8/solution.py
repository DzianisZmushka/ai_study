import json
import re

SECRET_KEYS = {"password", "token", "authorization", "full_name", "passport", "birth_date"}
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
GAP = r"[ ()-]*"
PHONE = re.compile(rf"(?<![\d+])(?:\+7|8)(?:{GAP}\d){{10}}(?!\d)")
CARD = re.compile(r"(?<!\d)\d{4}([ -]?)\d{4}\1\d{4}\1\d{4}(?!\d)")


def _luhn(digits: str) -> bool:
    total = 0
    for i, digit in enumerate(reversed(digits)):
        n = int(digit) * (2 if i % 2 else 1)
        total += n - 9 if n > 9 else n
    return total % 10 == 0


def _card(match: re.Match) -> str:
    return "[CARD]" if _luhn(re.sub(r"\D", "", match[0])) else match[0]


def _text(text: str) -> str:
    if text.lstrip()[:1] in ("{", "["):
        try:
            data = json.loads(text)
        except ValueError:
            pass
        else:
            cleaned = _walk(data)
            return text if cleaned == data else json.dumps(cleaned, ensure_ascii=False)
    return PHONE.sub("[PHONE]", CARD.sub(_card, EMAIL.sub("[EMAIL]", text)))


def _walk(value):
    if isinstance(value, dict):
        return {k: "[HIDDEN]" if str(k).lower() in SECRET_KEYS and v is not None else _walk(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_walk(v) for v in value]
    return _text(value) if isinstance(value, str) else value


def clean(record: dict) -> dict:
    return _walk(record)


def leaks(records: list[dict]) -> int:
    return sum(clean(record) != record for record in records)
