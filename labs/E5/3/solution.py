def report(pairs: list[tuple[str, str]]) -> dict[str, dict]:
    result = {}
    for label in dict.fromkeys(expected for expected, _ in pairs):
        n = sum(expected == label for expected, _ in pairs)
        sent = sum(got == label for _, got in pairs)
        right = sum(expected == got == label for expected, got in pairs)
        precision, recall = (right / sent if sent else None), right / n
        f1 = 2 * precision * recall / (precision + recall) if right else 0.0
        result[label] = {"precision": precision, "recall": recall, "f1": f1, "n": n}
    return result


def macro_f1(pairs: list[tuple[str, str]]) -> float:
    rows = report(pairs).values()
    return sum(row["f1"] for row in rows) / len(rows)


def fields(pairs: list[tuple[dict, dict]]) -> dict[str, dict[str, int]]:
    result = {}
    for expected, got in pairs:
        for name, value in expected.items():
            counts = result.setdefault(name, {"right": 0, "wrong": 0, "missed": 0, "invented": 0})
            answer = got.get(name)
            if answer == value:
                counts["right"] += 1
            elif answer is None:
                counts["missed"] += 1
            elif value is None:
                counts["invented"] += 1
            else:
                counts["wrong"] += 1
    return result
