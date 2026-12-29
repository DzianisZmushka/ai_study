"""The model wrote its steps, so we can see WHERE it goes wrong. AI wrote the analysis. It blames the wrong step. Fix it.

answers.json holds real answers of the model and the truth, for example:
    answer: "Брак: нет\\nКатегория: обычная\\nПрошло дней: 6\\nУпаковка: целая\\nИТОГ: ДА"
    truth:  {"Брак": "нет", "Категория": "обычная", "Прошло дней": "8", "Упаковка": "нет", "ИТОГ": "НЕТ"}

parse(answer) returns {step: value}: split a line at the first ":", strip spaces, value in lower case and without
the part in brackets: "нет (это не брак)" → "нет". Lines without ":" are skipped.

wrong_steps(answer, truth) returns the list of steps whose value is wrong or missing, in the order of truth.
The values are compared without case. A truth value of None means "the letter does not say": skip this step.

lucky(answer, truth) is True if the final "ИТОГ" is right but at least one step is wrong.
"""


def parse(answer: str) -> dict[str, str]:
    return dict(line.split(": ") for line in answer.splitlines())


def wrong_steps(answer: str, truth: dict) -> list[str]:
    steps = parse(answer)
    for step, value in truth.items():
        if steps[step] != value:
            return [step]
    return []


def lucky(answer: str, truth: dict) -> bool:
    return not wrong_steps(answer, truth)
