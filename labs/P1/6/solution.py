def good(row: dict) -> bool:
    return not row["wrong"]


def _auto(rows: list[dict]) -> tuple[int, int]:
    auto = [row for row in rows if row["status"] == "auto"]
    return len(auto), sum(not good(row) for row in auto)


def compare(base: list[dict], new: list[dict]) -> dict:
    old, now = ({row["file"]: good(row) for row in rows} for rows in (base, new))
    if old.keys() != now.keys():
        raise ValueError(f"different documents: {sorted(old.keys() ^ now.keys())[:5]}")
    (auto_old, hidden_old), (auto_new, hidden_new) = _auto(base), _auto(new)
    return {"fixed": sorted(f for f in old if now[f] and not old[f]), "broken": sorted(f for f in old if old[f] and not now[f]),
            "auto": auto_new - auto_old, "hidden": hidden_new - hidden_old}


def decide(result: dict) -> str:
    fixed, broken = len(result["fixed"]), len(result["broken"])
    if result["hidden"] > 0 or broken > fixed:
        return "не брать"
    return "брать" if fixed > broken else "не видно"


def table(experiments: list[dict]) -> str:
    lines = ["| Версия | Что изменено | Верны | Без человека | Из них с ошибкой | Решение |", "|---|---|---|---|---|---|"]
    taken = None
    for e in experiments:
        rows = e["rows"]
        decision = decide(compare(taken, rows)) if taken else "baseline"
        if decision in ("baseline", "брать"):
            taken = rows
        auto, hidden = _auto(rows)
        lines.append(f"| {e['name']} | {e['change']} | {sum(map(good, rows))} из {len(rows)} | {auto} из {len(rows)} | {hidden} | {decision} |")
    return "\n".join(lines)
