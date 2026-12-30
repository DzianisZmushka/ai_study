"""AI wrote a calculator for the business case. It shows the client a payback of a year, and the project loses money.

A case is a dict:
    invest          one-off costs, roubles
    monthly_cost    cost of running the system, roubles a month
    monthly_effect  effect per month at the planned share, roubles
    share           planned share of requests where the system helps, 0..1
    ramp            list of factors for the first months, e.g. [0, 0.5]: no effect in month 1, half in month 2, then full

payback(case, limit=60): the number of the first month (from 1) after which the accumulated result, investment included,
    is not negative. The running cost is paid from month 1. None if this does not happen within `limit` months.
result(case, months): accumulated result in roubles after `months` months: effects minus running costs minus investment.
scale(case, share): a NEW case where the effect is proportional to the new share. Investment and running cost stay.
    The input is not changed.
break_even(case, months): the smallest share at which result(case, months) is zero, a float. It may be above 1:
    the project is impossible, show it as it is. If the ramp leaves no effect in these months, None.
"""


def payback(case: dict, limit: int = 60) -> int | None:
    return round(case["invest"] / case["monthly_effect"])


def result(case: dict, months: int) -> float:
    return case["monthly_effect"] * months - case["invest"]


def scale(case: dict, share: float) -> dict:
    factor = share / case["share"]
    case["monthly_effect"] *= factor
    case["monthly_cost"] *= factor
    case["share"] = share
    return case


def break_even(case: dict, months: int) -> float | None:
    needed = case["invest"] / months
    return min(1, case["share"] * needed / case["monthly_effect"])
