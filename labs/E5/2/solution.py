import re


def norm(text: str) -> str:
    return " ".join(re.findall(r"[^\W_]+", text.lower()))


def audit(golden: list[dict], labels: list[str], prompt_examples: list[str], least: int = 5) -> list[str]:
    repeats, first, found = [], {}, {}
    for example in golden:
        key = norm(example["text"])
        if key in first:
            repeats.append(f"повтор: {example['text']}")
        first.setdefault(key, example["text"])
        found.setdefault(key, set()).add(example["label"])
    seen = {norm(text) for text in prompt_examples}
    problems = repeats
    problems += [f"спор: {first[key]}" for key, marks in found.items() if len(marks) > 1]
    problems += [f"утечка: {e['text']}" for e in golden if norm(e["text"]) in seen]
    problems += [f"неизвестная метка: {mark}" for mark in dict.fromkeys(e["label"] for e in golden) if mark not in labels]
    for label in labels:
        count = sum(label in marks for marks in found.values())
        if count < least:
            problems.append(f"мало {label}: {count}")
    real = sum(e["source"] == "real" for e in golden)
    if real * 2 < len(golden):
        problems.append(f"настоящих {real} из {len(golden)}")
    return problems
