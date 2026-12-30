import re
from itertools import permutations


def number(x) -> float | None:
    if isinstance(x, str):
        found = re.fullmatch(r"(-?\d+(?:\.\d+)?)\s*%?", x.strip())
        return float(found[1]) if found else None
    return None if x is None else float(x)


def close(truth, got, one_year: bool) -> bool:
    if truth is None or got is None:
        return truth is got
    if isinstance(truth, str) and one_year and re.fullmatch(r"\d{4}-\d\d", truth):
        if str(got).strip() == truth:
            return True
        truth = int(truth[5:])
    a, b = number(truth), number(got)
    if a is None or b is None:
        return a is b and str(truth).strip() == str(got).strip()
    if abs(a - b) < 0.01:
        return True
    digits = (2, 1, 0) if abs(a) >= 10 else (2, 1)
    return any(abs(round(b, d) - b) < 1e-9 and abs(a - b) <= 0.5 * 10**-d + 1e-9 for d in digits)


def same(truth, got) -> bool:
    if len(truth) != len(got):
        return False
    if not truth:
        return True
    width, columns = len(truth[0]), len(got[0])
    if not width <= columns <= width + 2:
        return False
    one_year = len({x[:4] for row in truth for x in row if isinstance(x, str) and re.fullmatch(r"\d{4}-\d\d", x)}) == 1

    def equal(order) -> bool:
        rest = [[row[i] for i in order] for row in got]
        for row in truth:
            found = next((r for r in rest if all(close(a, b, one_year) for a, b in zip(row, r))), None)
            if found is None:
                return False
            rest.remove(found)
        return True
    return any(equal(order) for order in permutations(range(columns), width))


def verdict(question: dict, outcome: dict) -> str:
    rows, status = outcome.get("rows") or [], outcome["status"]
    if status == "error" or status == "answer" and all(x is None for row in rows for x in row):
        return "loud"
    if question["kind"] != "answer":
        return "right_refusal" if status == "refuse" else "invented"
    if status == "refuse":
        return "refused"
    return "right" if same(question["truth"], rows) else "silent"
