import json
from collections import Counter
from datetime import date

CONTRACT = {"supplier": (str, False), "total": (float, False), "currency": (str, False), "due": (str, True)}
CURRENCIES = {"RUB", "EUR", "KZT"}


def _is_date(text: str) -> bool:
    try:
        return date.fromisoformat(text).isoformat() == text
    except ValueError:
        return False


def _fits(value, kind: type, nullable: bool) -> bool:
    if value is None:
        return nullable
    if kind is float:
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    return isinstance(value, kind)


def check(raw: str) -> list[str]:
    try:
        data = json.loads(raw)
    except ValueError:
        return ["not_json"]
    if not isinstance(data, dict):
        return ["not_object"]
    codes = [f"extra:{field}" for field in data if field not in CONTRACT]
    for field, (kind, nullable) in CONTRACT.items():
        if field not in data:
            codes.append(f"missing:{field}")
        elif not _fits(data[field], kind, nullable):
            codes.append(f"type:{field}")
    if isinstance(data.get("currency"), str) and data["currency"] not in CURRENCIES:
        codes.append("value:currency")
    if isinstance(data.get("due"), str) and not _is_date(data["due"]):
        codes.append("value:due")
    return codes


def gate(old: list[str], new: list[str], limit: float = 0.02) -> dict:
    if not old or len(old) != len(new):
        raise ValueError("compare both models on the same inputs")
    before, after = [check(raw) for raw in old], [check(raw) for raw in new]
    old_share, new_share = (sum(map(bool, side)) / len(side) for side in (before, after))
    return {
        "old": old_share,
        "new": new_share,
        "broken": [i for i, (a, b) in enumerate(zip(before, after)) if b and not a],
        "codes": dict(Counter(code for codes in after for code in codes)),
        "release": new_share <= min(limit, old_share),
    }
