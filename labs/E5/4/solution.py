def agreement(person: list[bool], judge: list[bool]) -> dict:
    if not person or len(person) != len(judge):
        raise ValueError("labels must be paired and not empty")
    n = len(person)
    agree = sum(p == j for p, j in zip(person, judge)) / n
    p, q = sum(person) / n, sum(judge) / n
    chance = p * q + (1 - p) * (1 - q)
    on_wrong = [not j for truth, j in zip(person, judge) if not truth]
    on_right = [not j for truth, j in zip(person, judge) if truth]
    return {
        "agree": agree,
        "kappa": (agree - chance) / (1 - chance) if chance < 1 else 0.0,
        "caught": sum(on_wrong) / len(on_wrong) if on_wrong else None,
        "false_alarm": sum(on_right) / len(on_right) if on_right else None,
    }


def read_verdict(text: str) -> bool | None:
    lines = [line for line in text.splitlines() if line.strip()]
    last = lines[-1].strip(" .,!:*\"«»`").upper() if lines else ""
    return {"ВЕРНО": True, "НЕВЕРНО": False}.get(last)
