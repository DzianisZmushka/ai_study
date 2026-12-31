"""The baseline without a model: regular expressions, an evening of work. Milliseconds for all lines.

  uv run python P6/3/rules.py          # dev
  uv run python P6/3/rules.py test     # only when everything is decided
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from P6.parts import KINDS, STRENGTHS, digits, load, named, right, score  # noqa: E402


def card(text: str) -> str:
    low = " ".join(digits(text).replace("ё", "е").split())
    kind = next((k for k in KINDS if k[:4] in low), "")
    words = named(low)
    if not kind:
        kind = {"DIN 127": "шайба", "DIN 9021": "шайба", "DIN 315": "гайка", "DIN 912": "винт", "DIN 7991": "винт"}.get(words[0] if words else "", "?")
    found = re.search(r"(din|дин|гост)[\s-]*(\d+(?: \d+)?)", low)
    number = ""
    if found:  # said in parts: "77 98"
        number = found[2].replace(" ", "") if len(found[2].split()[0]) == 2 else found[2].split()[0]
    standard = f"{'ГОСТ' if found[1] == 'гост' else 'DIN'} {number}" if found else words[0] if words else "?"
    if found:
        low = low.replace(found[0] if len(number) > 3 and " " in found[2] else f"{found[1]}", " ", 1).replace(number, " ", 1)

    strength = re.search(r"(?<!\d)(4|5|8|10|12)(?:[.,-]| и | )?([89])(?!\d)", low)
    hard = f"{strength[1]}.{strength[2]}" if strength and f"{strength[1]}.{strength[2]}" in STRENGTHS else ""
    nut = re.search(r"кл[а-я.]*\s?(10|8|6)\b", low)
    grade = re.search(r"\b[aа]\s?([24])\b", low)
    steel = "нерж" in low or grade
    if hard:
        low = low.replace(strength[0], " ", 1)

    size = re.search(r"(?<!\d)(\d{1,2})\s*(?:(?:[хx*]|шаг)\s*(\d[.,]\d+|1)\s*)?(?:[хx*-]|на|длина|l=)\s*(\d{2,4})\b", low)
    thread = re.search(r"\b(?:[мm]|эм)\s?(\d{1,2})\b(?:\s*[хx*]\s*(\d[.,]\d+|1)\b)?", low)
    bare = re.search(r"(?:^|[ ,])(\d{1,2})(?=[ ,]|$)", low)
    if size and kind in ("болт", "винт", "шпилька"):
        parts = [size[1], size[2], size[3]]
    elif thread:
        parts = [thread[1], thread[2], "1000" if "1000" in low or "метров" in low else None]
    elif kind in ("гайка", "шайба") and bare:
        parts = [bare[1]]
    else:
        parts = []
    size_text = "M" + "x".join(p.replace(",", ".") for p in parts if p) if parts else "?"

    hard = f"A{grade[1]}" if grade else hard or (nut[1] if nut and kind == "гайка" else "?")
    if steel or re.search(r"без покр|б/п", low):
        coating = "нет"
    elif re.search(r"гор[а-я.]*\s*(?:ц|оц)", low):
        coating = "горячий цинк"
    elif re.search(r"цинк|оц|zn|zinc", low):
        coating = "цинк"
    elif re.search(r"черн|оксид", low):
        coating = "оксид"
    else:
        coating = "?"
    return f"{kind} | {standard} | {size_text} | {hard} | {coating}"


if __name__ == "__main__":
    rows = load("test" if "test" in sys.argv else "dev")
    answers = [card(r["text"]) for r in rows]
    print(score(rows, answers), "of", len(rows))
    for row, answer in zip(rows, answers):
        if not right(row, answer):
            print(f"  {row['text']}\n     right: {row['card']}\n     rules: {answer}")
