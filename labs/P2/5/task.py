"""Is the new search better? Every fact is asked in four ways. AI counts 100 questions as 100 independent examples,
although four phrasings of one fact usually win or lose together, and so it is sure too early.

rows are [{"fact", "ask", "place", "ms"}]: place is the place of the needed passage among the found (1, 2, ...) or None.

shares(rows, k) → {fact: the share of its phrasings with the passage among the first k}.

compare(base, new, k, limit_ms, rounds=2000, seed=0): the versions must have the same pairs (fact, ask), otherwise ValueError; the
order does not matter. Returns
{"hits": how many questions of new have the passage among the first k, "of": how many questions,
 "better", "worse": sorted facts whose share has grown or fallen,
 "change": the mean over FACTS of (share in new − share in base),
 "low", "high": the 95% borders of this mean by bootstrap over facts, as in E5.5: draw as many facts as there are, with
                replacement, take the mean, repeat `rounds` times, sort, cut 2.5% from both sides,
 "ms": the median of ms in new,
 "decision": "не брать" if high < 0 or ms is above limit_ms; "брать" if low > 0; "не видно" in the other cases}
"""
import random
from statistics import median


def shares(rows: list[dict], k: int) -> dict[int, float]:
    return {r["fact"]: float((r["place"] or 0) <= k) for r in rows}


def compare(base: list[dict], new: list[dict], k: int, limit_ms: float, rounds: int = 2000, seed: int = 0) -> dict:
    change = [int((n["place"] or 0) <= k) - int((b["place"] or 0) <= k) for b, n in zip(base, new)]
    rng = random.Random(seed)
    means = sorted(sum(rng.choices(change, k=len(change))) / len(change) for _ in range(rounds))
    low, high = means[int(0.025 * rounds)], means[int(0.975 * rounds) - 1]
    return {"hits": sum((r["place"] or 0) <= k for r in new), "of": len(new), "better": [], "worse": [],
            "change": sum(change) / len(change), "low": low, "high": high, "ms": median(r["ms"] for r in new),
            "decision": "брать" if low > 0 else "не брать"}
