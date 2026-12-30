import re
from collections.abc import Callable

LABELS = ["связь", "оплата", "тариф", "расторжение", "другое"]


def route(text: str, rules: dict[str, str], models: list[tuple[str, Callable[[str], str]]]) -> tuple[str, str]:
    matched = [topic for topic, pattern in rules.items() if re.search(pattern, text, re.IGNORECASE)]
    if len(matched) == 1:
        return matched[0], "rule"
    for index, (name, ask) in enumerate(models):
        answer = ask(text).strip().lower()
        if answer in LABELS and (answer != "другое" or index == len(models) - 1):
            return answer, name
    return "человеку", "nobody"


def per_topic(pairs: list[tuple[str, str]]) -> dict[str, tuple[float | None, float]]:
    report = {}
    for topic in dict.fromkeys(expected for expected, _ in pairs):
        right = pairs.count((topic, topic))
        sent = sum(got == topic for _, got in pairs)
        report[topic] = (right / sent if sent else None, right / sum(expected == topic for expected, _ in pairs))
    return report
