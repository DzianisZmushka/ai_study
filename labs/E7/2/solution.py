import re
from collections import Counter


def _key(line: str) -> str:
    return " ".join(re.sub(r"\d", "", line).split())


def clean(pages: list[str]) -> str:
    split = [[line.strip() for line in page.splitlines() if line.strip()] for page in pages]

    def edges(lines: list[str]) -> set[int]:
        return {i for i in range(len(lines)) if i < 2 or i >= len(lines) - 2}

    counts = Counter(key for lines in split for key in {_key(lines[i]) for i in edges(lines)})
    repeated = {key for key, n in counts.items() if len(pages) >= 3 and n > len(pages) / 2}
    kept = [line for lines in split for i, line in enumerate(lines) if not (i in edges(lines) and _key(line) in repeated)]
    return re.sub(r"(?<=[^\W\d_])-\n(?=[a-zа-яё])", "", "\n".join(kept))


def rows_to_text(table: list[list[str | None]], context: str = "") -> list[str]:
    header, *rows = [[" ".join((cell or "").split()) for cell in row] for row in table]
    result, above = [], ""
    for row in rows:
        if not any(row):
            continue
        row[0] = above = row[0] or above
        text = "; ".join(f"{name} = {cell}" for name, cell in zip(header, row) if cell)
        result.append(f"{context}: {text}" if context else text)
    return result
