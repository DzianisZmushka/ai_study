from collections import Counter

CRITERIA = ("point", "number", "check", "limit", "fact")


def plain(text: str) -> str:
    return " ".join(text.lower().replace("ё", "е").split())


def valid(answers: dict, mark: dict) -> bool:
    if mark["q"] not in answers or mark["criterion"] not in CRITERIA:
        return False
    if type(mark["score"]) is not int or mark["score"] not in (0, 1, 2):
        return False
    quote = plain(mark["quote"])
    if not quote:
        return mark["score"] == 0
    return quote in plain(answers[mark["q"]])


def accept(answers: dict, marks: list[dict]) -> tuple[list[dict], list[dict]]:
    checked = [valid(answers, m) for m in marks]
    times = Counter((m["q"], m["criterion"]) for m, ok in zip(marks, checked) if ok)
    good, bad = [], []
    for mark, ok in zip(marks, checked):
        (good if ok and times[mark["q"], mark["criterion"]] == 1 else bad).append(mark)
    return good, bad


def summary(good: list[dict]) -> dict:
    result = {}
    for criterion in CRITERIA:
        scores = [m["score"] for m in good if m["criterion"] == criterion]
        if scores:
            result[criterion] = (sum(scores) / len(scores), len(scores))
    return result


def weakest(good: list[dict]) -> list[str]:
    totals = summary(good)
    return sorted(totals, key=lambda c: totals[c][0])  # the sort is stable: equal ones stay in the order of CRITERIA


def calibrate(plants: dict, found: dict) -> dict:
    if missing := [str(i) for i in plants if i not in found]:
        raise ValueError(f"no verdict for: {', '.join(missing)}")
    broken = [i for i, planted in plants.items() if planted]
    clean = [i for i, planted in plants.items() if not planted]
    return {"caught": (sum(bool(found[i]) for i in broken), len(broken)),
            "false_alarm": (sum(bool(found[i]) for i in clean), len(clean))}
