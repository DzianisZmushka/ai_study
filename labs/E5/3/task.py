"""AI wrote the metrics for a classifier and for extraction. They are too good to be true. Fix them.

report(pairs): pairs of (expected, got). Returns {label: {"precision", "recall", "f1", "n"}} for every label in expected:
- n: how many examples have this label;
- precision is None if nobody got this label; f1 is 0.0 if precision is None or both parts are zero.

macro_f1(pairs): the average f1 over the labels in expected.

fields(pairs): pairs of (expected record, got record). For every field of the expected records returns
{"right", "wrong", "missed", "invented"}, counts:
- right: the values are equal (both None counts too); wrong: both exist and differ;
- missed: expected a value, got None or no field; invented: expected None, got a value.
"""


def report(pairs: list[tuple[str, str]]) -> dict[str, dict]:
    result = {}
    for label in {expected for expected, _ in pairs}:
        n = sum(expected == label for expected, _ in pairs)
        right = sum(expected == got == label for expected, got in pairs)
        result[label] = {"precision": right / n, "recall": right / n, "f1": right / n, "n": n}
    return result


def macro_f1(pairs: list[tuple[str, str]]) -> float:
    return sum(expected == got for expected, got in pairs) / len(pairs)


def fields(pairs: list[tuple[dict, dict]]) -> dict[str, dict[str, int]]:
    result = {}
    for expected, got in pairs:
        for name, value in got.items():
            counts = result.setdefault(name, {"right": 0, "wrong": 0, "missed": 0, "invented": 0})
            counts["right" if value == expected[name] else "wrong"] += 1
    return result
