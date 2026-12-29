def parse(answer: str) -> dict[str, str]:
    steps = {}
    for line in answer.splitlines():
        step, colon, value = line.partition(":")
        if colon:
            steps[step.strip()] = value.split("(")[0].strip().lower()
    return steps


def wrong_steps(answer: str, truth: dict) -> list[str]:
    steps = parse(answer)
    return [step for step, value in truth.items()
            if value is not None and steps.get(step) != value.lower()]


def lucky(answer: str, truth: dict) -> bool:
    wrong = wrong_steps(answer, truth)
    return bool(wrong) and "ИТОГ" not in wrong
