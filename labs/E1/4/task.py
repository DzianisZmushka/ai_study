"""AI wrote this experiment: how much do answers vary at different temperatures?

The report says "temperature does not matter: every answer is the same". Find out why.
ask(prompt, temperature=..., seed=...) returns the text of an answer.
"""
from collections.abc import Callable


def variety(ask: Callable[..., str], prompt: str, temperatures: list[float], repeats: int = 8) -> dict[float, float]:
    """For each temperature return the share of different answers, from 0 to 1."""
    report = {}
    for temperature in temperatures:
        answers = [ask(prompt, temperature=temperature, seed=42) for _ in range(repeats)]
        report[temperature] = len(set(answers)) / repeats
    return report
