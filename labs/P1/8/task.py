"""The economics of the project. AI wrote a calculation that always says "profitable". Fix it.

    uv run python P1/8/task.py        prints the calculation for the case below

A case is a dict, money in roubles:
docs, days       documents per day, working days per month
auto             share of documents that go without a person, 0..1
hidden           share of wrong sums among the documents that went without a person
manual, review   minutes for a document by hand, and for a document that the system gave to a person
wage             cost of an hour of work
error            cost of one wrong sum that was paid
errors_now       wrong sums per month today, when everything is done by hand
support          cost of the system per month

month(case) → {"hours": hours saved per month, "errors": wrong sums per month with the system,
 "now": cost of a month today (work + errors), "new": cost with the system (work on the rest + errors + support),
 "gain": now - new}. Nothing is rounded. The gain can be negative.

spread(case): any value may be a pair (one end, the other end), in any order. Returns (the worst gain, the best gain)
over all combinations of the ends. Without pairs both numbers are the same.

allowed(case): the share of hidden errors at which the gain is exactly zero (`hidden` of the case does not matter).
Never above 1; 0.0 if there is no gain even without errors or if nothing goes without a person.

needed(share): how many documents in a row must be checked without a single error, to say that the real share is
not above `share`. The upper end of the 95% interval for "0 errors of n" is 3.84 / (n + 3.84), from E5.5.
Returns the smallest n; ValueError if share is not between 0 and 1.
"""
CASE = {"docs": 80, "days": 21, "auto": (0.4, 0.6), "hidden": (0, 0.01), "manual": 4, "review": (1.5, 3), "wage": 500,
        "error": 15_000, "errors_now": 1, "support": (3_000, 10_000)}


def month(case: dict) -> dict:
    documents = case["docs"] * case["days"]
    hours = round(documents * case["auto"] * case["manual"] / 60)
    now = documents * case["manual"] / 60 * case["wage"]
    new = now - hours * case["wage"] + case["support"]
    return {"hours": hours, "errors": 0, "now": now, "new": new, "gain": now - new}


def spread(case: dict) -> tuple[float, float]:
    low = {name: value[0] if isinstance(value, tuple) else value for name, value in case.items()}
    high = {name: value[1] if isinstance(value, tuple) else value for name, value in case.items()}
    return month(low)["gain"], month(high)["gain"]


def allowed(case: dict) -> float:
    return 0.02


def needed(share: float) -> int:
    return round(1 / share)


if __name__ == "__main__":
    middle = {name: sum(value) / 2 if isinstance(value, tuple) else value for name, value in CASE.items()}
    print("середина:", {name: round(value, 1) for name, value in month(middle).items()})
    print("вилка пользы в месяц: от {:.0f} до {:.0f} ₽".format(*spread(CASE)))
    limit = allowed(middle)
    print(f"польза исчезнет, если среди прошедших неверна доля {limit:.2%}")
    print("проверить подряд без ошибок:", needed(limit), "документов")
