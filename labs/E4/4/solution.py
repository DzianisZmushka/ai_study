import re

MONTHS = ["января", "февраля", "марта", "апреля", "мая", "июня",
          "июля", "августа", "сентября", "октября", "ноября", "декабря"]


def _plain(text: str) -> str:
    return " ".join(re.sub(r"[«»“”„\"]", '"', text).lower().split())


def _dates(text: str) -> set[str]:
    found = set(re.findall(r"\b(\d{4}-\d\d-\d\d)\b", text))
    for day, month, year in re.findall(r"\b(\d{1,2})[./](\d{1,2})[./](\d{4}|\d\d)(?!\d)", text):
        found.add(f"{year if len(year) == 4 else '20' + year}-{int(month):02}-{int(day):02}")
    for day, month, year in re.findall(rf"\b(\d{{1,2}}) ({'|'.join(MONTHS)}) (\d{{4}})", _plain(text)):
        found.add(f"{year}-{MONTHS.index(month) + 1:02}-{int(day):02}")
    return found


def _numbers(text: str) -> set[float]:
    found = set()
    for raw in re.findall(r"\d{1,3}(?:[ \u00a0.,]\d{3})+(?:[.,]\d{1,2})?(?!\d)|\d+(?:[.,]\d{1,2})?(?!\d)", text):
        tail = re.search(r"[.,](\d{1,2})$", raw)
        whole = re.sub(r"\D", "", raw[: tail.start()] if tail else raw)
        found.add(float(f"{whole}.{tail[1] if tail else 0}"))
    return found


def grounded(value, text: str) -> bool:
    if value is None:
        return True
    if not isinstance(value, str):
        return float(value) in _numbers(text)
    if re.fullmatch(r"\d{4}-\d\d-\d\d", value):
        return value in _dates(text)
    return bool(re.search(rf"(?<![\w/-]){re.escape(_plain(value))}(?![\w/-])", _plain(text)))


def by_field(answers: list[dict], truths: list[dict]) -> dict[str, float]:
    return {field: sum(field in a and a[field] == t[field] for a, t in zip(answers, truths)) / len(truths)
            for field in truths[0]}
