"""AI collected a golden set and says: "50 examples, ready". Write the check that finds what is wrong with it.

Each example: {"text": str, "label": str, "source": "real" | "made"}.

norm(text): lower case, only letters and digits, words separated by one space ("Нет  Wi-Fi!" → "нет wi fi").

audit(golden, labels, prompt_examples, least=5) returns a list of problems in this order:
1. "повтор: <text>" for every example whose norm has already been seen (the text as it is in this example);
2. "спор: <text>" for every text (its first example) that has different labels in the set;
3. "утечка: <text>" for every example whose norm is among prompt_examples: the model has already seen the answer;
4. "неизвестная метка: <label>", every label once, in the order they are met;
5. "мало <label>: <n>" for every label from labels with fewer than least DIFFERENT texts;
6. "настоящих <n> из <all>" if fewer than half of the examples are real.
"""


def norm(text: str) -> str:
    return text.lower()


def audit(golden: list[dict], labels: list[str], prompt_examples: list[str], least: int = 5) -> list[str]:
    problems = []
    if len(golden) < 50:
        problems.append("мало примеров")
    return problems
