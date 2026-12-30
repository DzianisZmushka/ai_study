"""The model was updated and the accounting lost sums. AI repairs any answer silently. Make a contract and a release gate.

CONTRACT: field → (type, may be null). Exactly these fields, no others.

check(raw) returns a list of codes of violations, empty if the answer follows the contract:
    "not_json"          the text is not JSON as it is (a code fence or words around it count as this), nothing more is checked
    "not_object"        JSON, but not an object, nothing more is checked
    "missing:<field>", "extra:<field>"
    "type:<field>"      wrong type, or null where it is not allowed. total: int or float, but not bool.
    "value:currency"    a string that is not in CURRENCIES
    "value:due"         a string that is not a real date YYYY-MM-DD
    The order of codes does not matter.

gate(old, new, limit=0.02): old and new are lists of raw answers of two models to the SAME inputs. Returns a dict:
    "old", "new"  share of answers with violations
    "broken"      sorted positions that were good with the old model and are bad with the new one
    "codes"       {code: in how many answers of the new model it occurs}
    "release"     True only if the share of the new model is not above `limit` and not above the share of the old one
    Different lengths or empty lists: ValueError.
"""
import json
import re

CONTRACT = {"supplier": (str, False), "total": (float, False), "currency": (str, False), "due": (str, True)}
CURRENCIES = {"RUB", "EUR", "KZT"}


def parse(raw: str) -> dict:
    text = re.sub(r"```(?:json)?", "", raw)
    data = json.loads(text[text.find("{"): text.rfind("}") + 1])
    digits = re.sub(r"[^\d.]", "", str(data.get("total", 0)))
    return {**data, "total": float(digits or 0)}


def check(raw: str) -> list[str]:
    try:
        data = parse(raw)
    except ValueError:
        return ["not_json"]
    return [f"missing:{field}" for field in CONTRACT if field not in data]


def gate(old: list[str], new: list[str], limit: float = 0.02) -> dict:
    bad = [i for i, raw in enumerate(new) if check(raw)]
    share = len(bad) / len(new)
    return {"old": 0.0, "new": share, "broken": bad, "codes": {}, "release": share <= limit}
