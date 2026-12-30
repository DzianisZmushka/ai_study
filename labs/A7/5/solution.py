from collections import Counter


def mix(records: list[dict]) -> dict[str, float]:
    if not records:
        raise ValueError("no records")
    return {kind: n / len(records) for kind, n in Counter(r["kind"] for r in records).items()}


def shift(pilot: list[dict], live: list[dict]) -> float:
    a, b = mix(pilot), mix(live)
    return sum(abs(a.get(kind, 0) - b.get(kind, 0)) for kind in a.keys() | b.keys()) / 2


def accuracy(records: list[dict]) -> dict[str, tuple[float, int]]:
    groups: dict[str, list[bool]] = {}
    for r in records:
        if r["right"] is not None:
            groups.setdefault(r["kind"], []).append(r["right"])
    return {kind: (sum(v) / len(v), len(v)) for kind, v in groups.items()}


def forecast(pilot: list[dict], live: list[dict]) -> tuple[float | None, float]:
    known, weights = accuracy(pilot), mix(live)
    covered = sum(share for kind, share in weights.items() if kind in known)
    if not covered:
        return None, 1.0
    value = sum(share * known[kind][0] for kind, share in weights.items() if kind in known) / covered
    return value, 1 - covered
