def gate(baseline: dict, runs: list[dict], critical: set, lose: int = 0, max_errors: float = 0.05) -> dict:
    def useless(reason: str) -> dict:
        return {"exit": 2, "reasons": [reason], "flaky": []}

    old = {str(id): right for id, right in ((baseline or {}).get("answers") or {}).items()}
    critical = {str(id) for id in critical}
    if not old:
        return useless("нет baseline: сравнивать не с чем")
    if not runs:
        return useless("нет ни одного прогона")
    votes: list[dict] = []
    for number, run in enumerate(runs, 1):
        answers = {str(id): right for id, right in run["answers"].items()}
        if run["golden"] != baseline["golden"]:
            return useless(f"прогон {number}: другие примеры")
        if lost := old.keys() - answers.keys():
            return useless(f"прогон {number}: нет ответа на {', '.join(sorted(lost, key=int))}")
        errors = sum(right is None for right in answers.values())
        if errors > max_errors * len(answers):
            return useless(f"прогон {number}: сбоев программы {errors} из {len(answers)}")
        votes.append(answers)

    ids = sorted(old, key=int)
    count = {id: sum(bool(answers[id]) for answers in votes) for id in ids}
    right = {id: count[id] * 2 > len(votes) for id in ids}
    broken = [id for id in ids if old[id] and not right[id]]
    fixed = [id for id in ids if right[id] and not old[id]]
    reasons = []
    if hurt := [id for id in broken if id in critical]:
        reasons.append("сломан критичный пример: " + ", ".join(hurt))
    if len(broken) - len(fixed) > lose:
        reasons.append(f"сломано {len(broken)} ({', '.join(broken)}), исправлено {len(fixed)}")
    return {"exit": 1 if reasons else 0, "reasons": reasons, "flaky": [id for id in ids if 0 < count[id] < len(votes)]}
