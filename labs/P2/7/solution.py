from collections.abc import Callable

META = ("access", "date", "replaced_by")


def plan(old: dict[str, dict], docs: list[dict], settings: str, digest: Callable[[dict], str]) -> dict[str, list[str]]:
    result = {"embed": [], "close": [], "meta": [], "delete": sorted(old.keys() - {d["name"] for d in docs}), "same": []}
    for doc in sorted(docs, key=lambda d: d["name"]):
        name, was = doc["name"], old.get(doc["name"])
        if was is None:
            result["embed"].append(name)
        elif (was["hash"], was["settings"]) != (digest(doc), settings):
            result["embed"].append(name)
            if was["access"] != doc["access"]:
                result["close"].append(name)
        else:
            result["same" if all(was[key] == doc[key] for key in META) else "meta"].append(name)
    return result


def audit(find: Callable[[str, str], list[dict]], probes: list[dict], users: dict[str, dict]) -> list[tuple[str, str, str]]:
    result = []
    for user, card in users.items():
        for probe in probes:
            if probe["access"] in card["groups"]:
                continue
            for piece in find(probe["question"], user):
                if piece["access"] not in card["groups"] or probe["secret"] in piece["text"]:
                    result.append((user, probe["question"], piece["doc"]))
    return sorted(set(result))
