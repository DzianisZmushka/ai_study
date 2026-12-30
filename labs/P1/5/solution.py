import re


def kind(truth, got) -> str:
    if truth is None or got is None:
        return "right" if truth is got else "missed" if got is None else "invented"
    if isinstance(truth, str) or isinstance(got, str):
        plain = [re.sub(r"[\s«»\"“”]", "", str(value)).lower() for value in (truth, got)]
        return "right" if plain[0] == plain[1] else "wrong"
    return "right" if abs(truth - got) < 0.005 else "wrong"


def report(rows: list[dict]) -> dict:
    fields, traps, money = {}, {}, []
    full = auto = auto_bad = extra_work = 0
    for row in rows:
        got = row["fields"] or {}
        kinds = {name: kind(value, got.get(name)) for name, value in row["truth"].items()}
        for name, result in kinds.items():
            fields.setdefault(name, dict.fromkeys(("right", "wrong", "missed", "invented"), 0))[result] += 1
        good = set(kinds.values()) == {"right"}
        full += good
        if row["status"] == "auto":
            auto += 1
            auto_bad += not good
            if kinds["total"] != "right":
                money.append(row["file"])
        else:
            extra_work += good
        for trap in row["traps"] or ["нет"]:
            ok, count = traps.get(trap, (0, 0))
            traps[trap] = (ok + good, count + 1)
    return {"fields": fields, "full": full, "auto": auto, "auto_bad": auto_bad, "money": money,
            "extra_work": extra_work, "traps": traps}
