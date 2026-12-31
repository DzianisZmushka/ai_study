def _has(text: str, part: str) -> bool:
    return " ".join(part.lower().split()) in " ".join(text.lower().split())


def cause(row: dict) -> str:
    if row["leak"]:
        return "утечка"
    if row["evidence"] is None:
        return "" if row["right"] or not row["show"] else "выдумка"
    if row["right"] and row["show"]:
        return ""
    if row["right"]:
        return "зря скрыт"
    if not any(_has(text, row["evidence"]) for text in row["docs"]):
        return "нет в базе"
    if not any(_has(text, row["evidence"]) for text in row["pieces"]):
        return "чанкинг"
    if not _has(row["prompt"], row["evidence"]):
        return "поиск"
    return "генерация"


def table(rows: list[dict]) -> list[dict]:
    groups = {}
    for row in rows:
        if name := cause(row):
            groups.setdefault(name, []).append(row)
    result = [{"cause": name, "n": len(part), "shown": sum(r["show"] for r in part), "facts": [r["fact"] for r in part]} for name, part in groups.items()]
    return sorted(result, key=lambda g: (g["cause"] != "утечка", -g["shown"], -g["n"], g["cause"]))
