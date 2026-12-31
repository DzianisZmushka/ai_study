import random
from collections import Counter


def problems(facts: list[dict], docs: dict[str, dict], users: dict[str, dict], phrasings: int = 4) -> list[tuple[int, str]]:
    result, seen = [], {}
    for fact in facts:
        found = []
        asks = [" ".join(ask.lower().split()) for ask in fact["ask"]]
        if len(set(asks)) < phrasings:
            found.append(f"формулировок {len(set(asks))}, нужно {phrasings}")
        found += [f"вопрос уже есть у {seen[ask]}" for ask in dict.fromkeys(asks) if ask in seen]
        for ask in asks:
            seen.setdefault(ask, fact["id"])
        doc = docs.get(fact["doc"])
        if fact["kind"] == "нет ответа":
            if fact["evidence"] or fact["must"]:
                found.append("для вопроса без ответа указан ответ")
        elif doc is None:
            found.append(f"нет документа {fact['doc']}")
        else:
            if " ".join((fact["evidence"] or "").split()) not in " ".join(doc["text"].split()) or not fact["evidence"]:
                found.append("опоры нет в документе")
            sees = bool(doc["access"]) and doc["access"] in users[fact["user"]]["groups"]
            if fact["kind"] == "права" and sees:
                found.append("у пользователя есть доступ")
            if fact["kind"] != "права":
                if not sees:
                    found.append("у пользователя нет доступа")
                if doc["replaced_by"]:
                    found.append(f"документ заменён: {doc['replaced_by']}")
        result += [(fact["id"], text) for text in found]
    return result


def halves(facts: list[dict], seed: int = 0) -> dict[int, str]:
    kinds, result = {}, {}
    for fact in facts:
        kinds.setdefault(fact["kind"], []).append(fact["id"])
    extra = 0  # odd kinds give the spare fact to the halves in turn
    for kind in sorted(kinds):
        ids = sorted(kinds[kind])
        random.Random(f"{seed}-{kind}").shuffle(ids)
        middle = len(ids) // 2
        if len(ids) % 2:
            middle, extra = middle + (extra % 2 == 0), extra + 1
        result |= {i: "dev" if n < middle else "test" for n, i in enumerate(ids)}
    return result


def balance(facts: list[dict]) -> dict[str, dict[str, int]]:
    counts = Counter((fact["half"], fact["kind"]) for fact in facts)
    return {half: {kind: counts[half, kind] for kind in sorted({f["kind"] for f in facts})} for half in ("dev", "test")}
