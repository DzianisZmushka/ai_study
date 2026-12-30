def baseline(history: list[dict], golden: str) -> dict | None:
    return next((run for run in reversed(history) if run["golden"] == golden and run.get("accepted", True)), None)


def gate(old: dict, new: dict, critical: set[int], slower: float = 1.3, lose: int = 0) -> list[str]:
    if old["golden"] != new["golden"]:
        return ["другие примеры: сравнивать нельзя"]
    a, b = old["answers"], new["answers"]
    lost = sorted(a.keys() - b.keys())
    broken = sorted(i for i in a.keys() & b.keys() if a[i] and not b[i])
    fixed = [i for i in a.keys() & b.keys() if b[i] and not a[i]]
    reasons = []
    if lost:
        reasons.append("потеряны примеры: " + ", ".join(map(str, lost)))
    if hurt := [i for i in broken if i in critical]:
        reasons.append("сломан критичный пример: " + ", ".join(map(str, hurt)))
    if len(broken) - len(fixed) > lose:
        reasons.append(f"сломано {len(broken)}, исправлено {len(fixed)}")
    if new["seconds"] > slower * old["seconds"]:
        reasons.append(f"медленнее в {new['seconds'] / old['seconds']:.1f} раза")
    return reasons
