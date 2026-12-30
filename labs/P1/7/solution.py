import re

FIELDS = ("supplier", "number", "net", "vat", "total")
LETTERS = re.compile(r"[\W_]")


def same(a, b) -> bool:
    if a is None or b is None:
        return a is b
    if isinstance(a, str) or isinstance(b, str):
        return re.sub(r"[\s«»\"“”]", "", str(a)).lower() == re.sub(r"[\s«»\"“”]", "", str(b)).lower()
    return abs(a - b) < 0.005


def _forms(value) -> set[str]:
    if isinstance(value, str):
        return {LETTERS.sub("", value).lower()}
    whole, cents = f"{value:.2f}".split(".")
    return {whole + cents} | ({whole} if cents == "00" else set())


def confidence(value, words: list) -> float | None:
    forms = _forms(value)
    known = [(plain, sure, text.isdigit()) for text, sure in words if (plain := LETTERS.sub("", text).lower())]
    found = []
    for start in range(len(known)):
        if not isinstance(value, str) and start and known[start - 1][2]:
            continue
        joined, lowest = "", 100.0
        for plain, sure, _ in known[start:]:
            joined, lowest = joined + plain, min(lowest, sure)
            if joined in forms:
                found.append(lowest)
            if not any(form.startswith(joined) for form in forms):
                break
    return max(found, default=None)


def weak(fields: dict, words: list, limit: float = 85) -> list[str]:
    result = []
    for name in FIELDS:
        if fields.get(name) is not None:
            sure = confidence(fields[name], words)
            if sure is None or sure < limit:
                result.append(name)
    return result


def merge(first: dict | None, second: dict | None) -> dict:
    names = first or second
    first, second = first or {}, second or {}
    fields, problems = {}, []
    for name in names:
        a, b = first.get(name), second.get(name)
        fields[name] = a if same(a, b) else None
        if not same(a, b):
            problems.append(f"{name}: {a} или {b}")
    return {"fields": fields, "problems": problems}
