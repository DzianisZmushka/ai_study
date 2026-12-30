"""AI wrote a router of tickets: rules first, then a cheap model, then a strong one. On the example it works,
in life tickets about money go to the technicians and nobody notices. Fix it.

route(text, rules, models) returns (topic, who):
- rules: {topic: regular expression}, case does not matter. A rule decides only if exactly ONE topic matched → "rule";
- otherwise ask the models in order: models is a list of (name, ask), ask(text) returns a string.
  An answer is accepted if after strip and lower it is one of LABELS → (topic, name);
- "другое" from a model that is not the last one is not accepted: the next model looks at the ticket;
- nobody answered: ("человеку", "nobody").

per_topic(pairs): pairs of (expected, got). Returns {topic: (precision, recall)} for every topic in expected:
- precision: of the tickets sent to this topic, the share that belongs there. None if nothing was sent;
- recall: of the tickets that belong to the topic, the share that got there.
"""
import re
from collections.abc import Callable

LABELS = ["связь", "оплата", "тариф", "расторжение", "другое"]


def route(text: str, rules: dict[str, str], models: list[tuple[str, Callable[[str], str]]]) -> tuple[str, str]:
    for topic, pattern in rules.items():
        if re.search(pattern, text):
            return topic, "rule"
    for name, ask in models:
        answer = ask(text)
        for label in LABELS:
            if label in answer:
                return label, name
    return LABELS[0], "nobody"


def per_topic(pairs: list[tuple[str, str]]) -> dict[str, tuple[float | None, float]]:
    accuracy = sum(expected == got for expected, got in pairs) / len(pairs)
    return {expected: (accuracy, accuracy) for expected, _ in pairs}
