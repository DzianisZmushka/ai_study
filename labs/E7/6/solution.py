import re

MARK = re.compile(r"\[(\d+)\]")
NUMBER = re.compile(r"\d{1,3}(?:[ \u00a0]\d{3})+(?:[.,]\d+)?|\d+(?:[.,]\d+)?")


def sentences(answer: str) -> list[str]:
    return [s for s in re.split(r"(?<=[.!?\]])\s+(?=[^\s\[])", answer.strip()) if s]


def _numbers(text: str) -> dict[str, str]:
    """{normal form: how it is written}"""
    return {re.sub(r"[ \u00a0]", "", n).replace(",", "."): n for n in NUMBER.findall(MARK.sub(" ", text))}


def context(pieces: list[dict], limit: int) -> tuple[str, list[dict]]:
    text, used = "", []
    for piece in pieces:
        if any(piece["text"] == other["text"] for other in used):
            continue
        block = f"{'\n\n' if used else ''}[{len(used) + 1}] {piece['doc']}\n{piece['text']}"
        if len(text) + len(block) <= limit:
            text += block
            used.append(piece)
    return text, used


def check(answer: str, used: list[dict]) -> dict:
    marks = list(dict.fromkeys(int(m) for m in MARK.findall(answer)))
    if not marks:
        return {"sources": [], "problems": ["нет ссылок"]}
    good = [m for m in marks if 1 <= m <= len(used)]
    problems = [f"нет источника [{m}]" for m in marks if m not in good]
    for sentence in sentences(answer):
        own = [int(m) for m in MARK.findall(sentence)] or marks
        known = {n for m in own if m in good for n in _numbers(used[m - 1]["text"])}
        problems += [f"числа нет в источнике: {shown}" for number, shown in _numbers(sentence).items() if number not in known]
    return {"sources": list(dict.fromkeys(used[m - 1]["doc"] for m in good)), "problems": problems}
