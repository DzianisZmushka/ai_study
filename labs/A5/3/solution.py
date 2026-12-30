def _effects(case: dict, months: int) -> list[float]:
    ramp = case["ramp"]
    return [case["monthly_effect"] * (ramp[m] if m < len(ramp) else 1) for m in range(months)]


def payback(case: dict, limit: int = 60) -> int | None:
    balance = -case["invest"]
    for month, effect in enumerate(_effects(case, limit), 1):
        balance += effect - case["monthly_cost"]
        if balance >= 0:
            return month
    return None


def result(case: dict, months: int) -> float:
    return sum(_effects(case, months)) - case["monthly_cost"] * months - case["invest"]


def scale(case: dict, share: float) -> dict:
    return {**case, "share": share, "monthly_effect": case["monthly_effect"] * share / case["share"]}


def break_even(case: dict, months: int) -> float | None:
    effect = sum(_effects(case, months))
    if not effect:
        return None
    return case["share"] * (case["invest"] + case["monthly_cost"] * months) / effect
