import re

MARK = re.compile(r"\[\s*(?:источник\w*|№)?\s*(\d+(?:\s*(?:,|;|и)\s*(?:источник\w*|№)?\s*\d+)*)\s*\]", re.I)
ONE = re.compile(r"\[(\d+)\]")


def sentences(answer: str) -> list[str]:
    return [s for s in re.split(r"(?<=[.!?\]])\s+(?=[^\s\[])", answer.strip()) if s]


def normalize(answer: str) -> str:
    return MARK.sub(lambda m: "".join(f"[{n}]" for n in re.findall(r"\d+", m[1])), answer)


def _words(text: str) -> set[str]:
    return set(re.findall(r"\w+", text.lower()))


def quote(sentence: str, text: str) -> str:
    asked = _words(ONE.sub(" ", sentence))
    lines = [line.strip() for line in text.splitlines()[1:] if line.strip()] or [text.strip()]
    best = max(lines, key=lambda line: len(asked & _words(line)))
    return best if len(best) <= 150 else best[:150].rstrip() + "…"


def render(answer: str, used: list[dict]) -> str:
    numbers, lines = {}, []
    for sentence in sentences(answer):
        for mark in map(int, ONE.findall(sentence)):
            if 1 <= mark <= len(used) and used[mark - 1]["file"] not in numbers:
                piece = used[mark - 1]
                numbers[piece["file"]] = len(numbers) + 1
                lines.append(f"[{len(numbers)}] {piece['doc']}: «{quote(sentence, piece['text'])}»")

    def shown(marks: re.Match) -> str:
        found = [numbers[used[n - 1]["file"]] for n in map(int, ONE.findall(marks[0])) if 1 <= n <= len(used)]
        return marks[1] + "".join(f"[{n}]" for n in dict.fromkeys(found)) if found else ""

    text = re.sub(r"(\s*)((?:\[\d+\])+)", shown, answer.strip())
    return f"{text}\n\nИсточники:\n" + "\n".join(lines) if lines else text
