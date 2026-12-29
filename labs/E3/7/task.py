"""A tool for debugging prompts: remove one part at a time and see what changes.
AI wrote it, and its advice sends you in the wrong direction. Fix it.

parts: {"role": "...", "rules": "...", ...} in the order of the prompt.
ask(system, text) returns the answer of the model.

accuracy(parts, cases, ask): share of cases where the stripped answer equals the label. The system prompt is
all parts joined by an empty line.

ablate(parts, cases, ask) returns {name: change}: how much the accuracy changes if this ONE part is removed
from the FULL prompt. Positive: without the part it is better, so the part does harm.
"""
from collections.abc import Callable


def accuracy(parts: dict[str, str], cases: list[dict], ask: Callable[[str, str], str]) -> float:
    system = "\n\n".join(parts.values())
    return sum(case["label"] in ask(system, case["text"]) for case in cases) / len(cases)


def ablate(parts: dict[str, str], cases: list[dict], ask: Callable[[str, str], str]) -> dict[str, float]:
    result, before = {}, accuracy(parts, cases[:1], ask)
    for name in list(parts):
        parts.pop(name)
        after = accuracy(parts, cases[:1], ask)
        result[name] = before - after
        before = after
    return result
