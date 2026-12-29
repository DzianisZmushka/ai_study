from collections.abc import Callable


def accuracy(parts: dict[str, str], cases: list[dict], ask: Callable[[str, str], str]) -> float:
    system = "\n\n".join(parts.values())
    return sum(ask(system, case["text"]).strip() == case["label"] for case in cases) / len(cases)


def ablate(parts: dict[str, str], cases: list[dict], ask: Callable[[str, str], str]) -> dict[str, float]:
    base = accuracy(parts, cases, ask)
    return {
        name: accuracy({k: v for k, v in parts.items() if k != name}, cases, ask) - base
        for name in parts
    }
