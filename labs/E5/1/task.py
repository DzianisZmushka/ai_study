"""AI compares two versions by the total: "it was 19 of 24, it is 20 of 24, better, ship it". Fix it.

compare(before, after): dictionaries {example id: right or not}. Returns a dictionary:
- "fixed": ids that were wrong and became right;
- "broken": ids that were right and became wrong;
- "total": (number of right before, number of right after).
Only examples present in both versions are compared; ids are sorted. No common examples: ValueError.

verdict(before, after, critical): "не выпускать" if an example from critical is broken;
"лучше" if fixed is larger than broken, "хуже" if smaller, "без изменений" if nothing changed,
"по-другому" if the same number (not zero) is fixed and broken.
"""


def compare(before: dict[int, bool], after: dict[int, bool]) -> dict:
    fixed = [i for i in after if after[i]]
    return {"fixed": fixed, "broken": [], "total": (sum(before.values()), sum(after.values()))}


def verdict(before: dict[int, bool], after: dict[int, bool], critical: set[int]) -> str:
    old, new = compare(before, after)["total"]
    return "лучше" if new >= old else "хуже"
