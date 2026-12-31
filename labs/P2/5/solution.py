import random
from statistics import median


def shares(rows: list[dict], k: int) -> dict[int, float]:
    groups = {}
    for row in rows:
        groups.setdefault(row["fact"], []).append(row["place"] is not None and row["place"] <= k)
    return {fact: sum(hits) / len(hits) for fact, hits in groups.items()}


def compare(base: list[dict], new: list[dict], k: int, limit_ms: float, rounds: int = 2000, seed: int = 0) -> dict:
    if {(r["fact"], r["ask"]) for r in base} != {(r["fact"], r["ask"]) for r in new}:
        raise ValueError("versions must be checked on the same questions")
    a, b = shares(base, k), shares(new, k)
    change = [b[fact] - a[fact] for fact in sorted(a)]
    rng = random.Random(seed)
    means = sorted(sum(rng.choices(change, k=len(change))) / len(change) for _ in range(rounds))
    low, high = means[int(0.025 * rounds)], means[int(0.975 * rounds) - 1]
    ms = median(r["ms"] for r in new)
    if high < 0 or ms > limit_ms:
        decision = "не брать"
    else:
        decision = "брать" if low > 0 else "не видно"
    return {"hits": sum(r["place"] is not None and r["place"] <= k for r in new), "of": len(new),
            "better": sorted(f for f in a if b[f] > a[f]), "worse": sorted(f for f in a if b[f] < a[f]),
            "change": sum(change) / len(change), "low": low, "high": high, "ms": ms, "decision": decision}
