import re


def normalize(answer: str, labels: list[str]) -> str | None:
    words = set(re.findall(r"\w+", answer.lower()))
    found = [label for label in labels if label.lower() in words]
    return found[0] if len(found) == 1 else None
