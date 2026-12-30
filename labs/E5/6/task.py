"""AI wrote a gate: "accuracy did not fall below 80%, you may ship". The gate lets broken versions through. Fix it.

A run is a dictionary: {"golden": hash of the examples, "prompt": str, "model": str, "answers": {id: right or not},
"seconds": seconds per example}. History is a list of runs, from the oldest.

baseline(history, golden): the last run with this golden hash that was not rejected, None if there is none.
A rejected run has "accepted": False. Runs without this key count as accepted.

gate(old, new, critical, slower=1.3, lose=0): list of reasons NOT to ship, an empty list means you may. In this order:
- different golden hash: only ["другие примеры: сравнивать нельзя"];
- "потеряны примеры: <ids>": ids which are in old and not in new;
- "сломан критичный пример: <ids>": right before, wrong now, and in critical;
- "сломано <n>, исправлено <m>": if broken - fixed is more than lose;
- "медленнее в <x> раза": new seconds are more than slower times the old ones, x with one digit after the point.
Ids are sorted and joined with ", ".
"""


def baseline(history: list[dict], golden: str) -> dict | None:
    return history[0] if history else None


def gate(old: dict, new: dict, critical: set[int], slower: float = 1.3, lose: int = 0) -> list[str]:
    accuracy = sum(new["answers"].values()) / len(new["answers"])
    return [] if accuracy >= 0.8 else ["точность ниже 80%"]
