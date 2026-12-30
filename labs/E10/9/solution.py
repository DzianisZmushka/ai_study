import hashlib

STEPS = (0.05, 0.25, 1.0)


def in_canary(user: str, release: str, share: float) -> bool:
    number = int(hashlib.sha256(f"{release}:{user}".encode()).hexdigest(), 16) % 10_000
    return number < share * 10_000


def to_label(rows: list[dict], critical: set[str]) -> list[int]:
    different = [row for row in rows if row["old"] != row["new"]]
    return [row["id"] for row in sorted(different, key=lambda r: (not {r["old"], r["new"]} & critical, r["id"]))]


def compare(rows: list[dict]) -> dict:
    result = {"fixed": [], "broken": [], "topics": {}}
    for row in rows:
        if row["old"] == row["new"]:
            continue
        if row["label"] is None:
            raise ValueError(f"row {row['id']}: the answers differ, but there is no label")
        kind = "fixed" if row["new"] == row["label"] else "broken" if row["old"] == row["label"] else None
        if kind:
            result[kind].append(row["id"])
            result["topics"].setdefault(row["label"], {"fixed": 0, "broken": 0})[kind] += 1
    return result


def next_share(share: float, control: dict, canary: dict, enough: int = 200, worse: float = 0.02) -> float:
    old, new = control["requests"], canary["requests"]
    if new >= enough and old and canary["bad"] / new > control["bad"] / old + worse:
        return 0.0
    if min(old, new) < enough:
        return share
    return next((step for step in STEPS if step > share), share)
