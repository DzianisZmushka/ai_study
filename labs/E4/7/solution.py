import re


def _words(text: str) -> list[str]:
    return re.findall(r"\w+", text.lower().replace("ё", "е"))


def wer(truth: str, heard: str) -> float:
    a, b = _words(truth), _words(heard)
    if not a:
        raise ValueError("no words in the reference text")
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        previous, row = row, [i]
        for j, y in enumerate(b, 1):
            row.append(min(previous[j] + 1, row[j - 1] + 1, previous[j - 1] + (x != y)))
    return row[-1] / len(a)


def lost(truth: str, heard: str, critical: list[str]) -> list[str]:
    a, b = _words(truth), _words(heard)
    return [word for word in critical if a.count(_words(word)[0]) > b.count(_words(word)[0])]
