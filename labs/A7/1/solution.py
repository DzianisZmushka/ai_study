from datetime import datetime, timedelta


def audit(source: list[dict], index: list[dict], now: datetime, max_lag: timedelta) -> dict[str, list[str]]:
    versions: dict[str, set[str]] = {}
    for piece in index:
        versions.setdefault(piece["doc"], set()).add(piece["hash"])
    report = {"missing": [], "stale": [], "mixed": [], "deleted": []}
    for doc in source:
        found = versions.get(doc["id"], set())
        late = now - doc["changed"] > max_lag
        if doc["hash"] in found:
            if len(found) > 1:
                report["mixed"].append(doc["id"])
        elif late:
            report["stale" if found else "missing"].append(doc["id"])
    report["deleted"] = list(versions.keys() - {doc["id"] for doc in source})
    return {name: sorted(ids) for name, ids in report.items()}


def healthy(report: dict[str, list[str]], documents: int) -> bool:
    if not documents or report["mixed"] or report["deleted"]:
        return False
    return len(report["missing"]) + len(report["stale"]) <= documents * 0.01
