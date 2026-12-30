import json
import sys
from math import sqrt
from pathlib import Path


def close(a: float, b: float) -> bool:
    return abs(a - b) <= 0.01 * max(abs(a), abs(b))


def price(estimate: dict) -> tuple[float, float]:
    works = [w["days"] for w in estimate["works"]]
    expected = sum((o + 4 * m + p) / 6 for o, m, p in works)
    sigma = sqrt(sum(((p - o) / 6) ** 2 for o, _, p in works))
    factor = (1 + estimate["management"]) * estimate["rate"] / 1000
    return tuple(days * factor + estimate["equipment"] for days in (expected, expected + 2 * sigma))


def payback(economics: dict, limit: int = 120) -> int | None:
    balance = -economics["invest"]
    for month in range(1, limit + 1):
        factor = economics["ramp"][month - 1] if month <= len(economics["ramp"]) else 1
        balance += economics["monthly_effect"] * factor - economics["monthly_cost"]
        if balance >= 0:
            return month
    return None


def mismatches(project: dict) -> list[str]:
    estimate, economics = project["estimate"], project["economics"]
    risks, proposal = project["risks"], project["proposal"]
    low, high = price(estimate)
    stages = proposal["stages"]
    checks = {
        "price": close(proposal["low"], low) and close(proposal["high"], high),
        "stages": all(close(sum(s[key] for s in stages), proposal[key]) for key in ("low", "high")),
        "ask": close(proposal["ask"], stages[0]["high"]),
        "invest": close(economics["invest"], proposal["high"]),
        "effect": close(economics["monthly_effect"], sum(e["money"] for e in economics["effects"])),
        "payback": proposal["payback"] == payback(economics),
    }
    days = {a["id"]: a["days"] for a in estimate["assumptions"]}
    for risk in risks:
        if (key := risk["assumption"]) is not None:
            checks[f"risk:{risk['id']}"] = key in days and close(risk["damage"], days[key] * estimate["rate"] / 1000)
    return [code for code, ok in checks.items() if not ok]


if __name__ == "__main__":
    found = mismatches(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")))
    print("\n".join(found) or "no mismatches")
