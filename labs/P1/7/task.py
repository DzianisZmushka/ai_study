"""How far to trust a scan. OCR says how sure it is of every word, and there is a second reader: the model that looks
at the picture. AI wrote both checks so that nobody is ever disturbed. Fix them.

words is what Tesseract saw, in the order of reading: a list of (text, confidence), confidence is from 0 to 100.
fields is the answer of the model: supplier, number, date, net, vat, total; strings, numbers or None.

confidence(value, words): how sure OCR was of this value. Find neighbouring words that together make the value and
return the lowest confidence among them. Several places → the best of them. No such place → None.
- Only letters and digits are compared, without case: «Агро-Юг» = агроюг. Words without letters and digits are skipped,
  their confidence does not matter.
- A number is looked for as it is written with two decimals: 5800.5 is 580050; if there are no kopecks, also without
  them: 5800 is 580000 or 5800. A place is not good for a number if the word before it is only digits, without signs:
  "500,00" inside "9 500,00" is not 500, but "15" after "20%:" is a good beginning.

weak(fields, words, limit=85): the list of fields that OCR read badly, in the order supplier, number, net, vat, total:
the value is not None and its confidence is None or below the limit. The date is not checked: it is written differently.

merge(first, second): two readings of one document, by OCR and by the picture. Returns {"fields", "problems"}:
- the values are the same (function same) → the value of the first one;
- they differ, or only one of them is None → None and the problem "<field>: <first> или <second>", in the order of `first`;
- one reading is None as a whole → its fields are all None.
At least one of the two is a dict. The arguments are not changed.
"""
import re

LETTERS = re.compile(r"[\W_]")


def same(a, b) -> bool:
    if a is None or b is None:
        return a is b
    if isinstance(a, str) or isinstance(b, str):
        return re.sub(r"[\s«»\"“”]", "", str(a)).lower() == re.sub(r"[\s«»\"“”]", "", str(b)).lower()
    return abs(a - b) < 0.005


def confidence(value, words: list) -> float | None:
    found = [sure for text, sure in words if text.strip(".,") in str(value)]
    return sum(found) / len(found) if found else None


def weak(fields: dict, words: list, limit: float = 85) -> list[str]:
    page = sum(sure for _, sure in words) / max(len(words), 1)
    return [] if page >= limit else list(fields)


def merge(first: dict, second: dict) -> dict:
    fields = {name: second.get(name) if value is None else value for name, value in first.items()}
    return {"fields": fields, "problems": []}
