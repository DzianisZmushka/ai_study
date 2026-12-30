from itertools import product

CASE = {"docs": 80, "days": 21, "auto": (0.4, 0.6), "hidden": (0, 0.01), "manual": 4, "review": (1.5, 3), "wage": 500,
        "error": 15_000, "errors_now": 1, "support": (3_000, 10_000)}


def month(case: dict) -> dict:
    documents = case["docs"] * case["days"]
    auto = documents * case["auto"]
    hours_now = documents * case["manual"] / 60
    hours_new = (documents - auto) * case["review"] / 60
    now = hours_now * case["wage"] + case["errors_now"] * case["error"]
    errors = auto * case["hidden"]
    new = hours_new * case["wage"] + errors * case["error"] + case["support"]
    return {"hours": hours_now - hours_new, "errors": errors, "now": now, "new": new, "gain": now - new}


def spread(case: dict) -> tuple[float, float]:
    ends = [value if isinstance(value, tuple) else (value,) for value in case.values()]
    gains = [month(dict(zip(case, values)))["gain"] for values in product(*ends)]
    return min(gains), max(gains)


def allowed(case: dict) -> float:
    clean = month(case | {"hidden": 0})["gain"]
    auto = case["docs"] * case["days"] * case["auto"]
    if clean <= 0 or auto == 0:
        return 0.0
    return min(1.0, clean / (auto * case["error"]))


def needed(share: float) -> int:
    if not 0 < share < 1:
        raise ValueError("the share must be between 0 and 1")
    n = 1
    while 3.84 / (n + 3.84) > share:
        n += 1
    return n


if __name__ == "__main__":
    middle = {name: sum(value) / 2 if isinstance(value, tuple) else value for name, value in CASE.items()}
    print("середина:", {name: round(value, 1) for name, value in month(middle).items()})
    print("вилка пользы в месяц: от {:.0f} до {:.0f} ₽".format(*spread(CASE)))
    limit = allowed(middle)
    print(f"польза исчезнет, если среди прошедших неверна доля {limit:.2%}")
    print("проверить подряд без ошибок:", needed(limit), "документов")
