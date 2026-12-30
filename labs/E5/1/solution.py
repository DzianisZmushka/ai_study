def compare(before: dict[int, bool], after: dict[int, bool]) -> dict:
    common = sorted(before.keys() & after.keys())
    if not common:
        raise ValueError("no common examples")
    return {
        "fixed": [i for i in common if after[i] and not before[i]],
        "broken": [i for i in common if before[i] and not after[i]],
        "total": (sum(before[i] for i in common), sum(after[i] for i in common)),
    }


def verdict(before: dict[int, bool], after: dict[int, bool], critical: set[int]) -> str:
    result = compare(before, after)
    fixed, broken = len(result["fixed"]), len(result["broken"])
    if critical & set(result["broken"]):
        return "не выпускать"
    if fixed == broken:
        return "по-другому" if fixed else "без изменений"
    return "лучше" if fixed > broken else "хуже"
