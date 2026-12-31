"""Which card may go into the directory without a person? The model answer.

    uv run python P6/3/solution.py           # the rules of rules.py on dev: right, to a person, silent errors

doubts(text, card) returns a list of doubts, an empty list means "take it". No right answer is needed, so it works in production.
  "форма"      the card is not five parts with " | ", or a part is not allowed: kind not in KINDS, strength not in STRENGTHS, coating not in
               COATINGS, size is not "?" and not like M8, M8x40, M12x1.25x60, standard is not "?" and not like "DIN 933", "ГОСТ 7798".
               Then nothing else is checked: the list is ["форма"].
The others go in this order, "?" in a part gives none of the first four:
  "размер"     a number of the size is not in numbers(text); or болт, винт, шпилька without a length; or гайка, шайба with a length.
               A length is the last number of M8x40 and M12x1.25x60. In M12x1.25 and M10x1 the last number is a pitch: it is below 3.
  "стандарт"   the number of the standard is not in numbers(text), and the standard is not in named(text)
  "прочность"  neither the strength nor the strength without a point (8.8 → 88) is in numbers(text); for A2 and A4 look for 2 and 4
  "покрытие"   COATING_STEMS[coating] is not found in the lower text, or it is "цинк" but the stem of "горячий цинк" is there
  "пропуск"    standard is "?", but named(text) is not empty or the lower text has din, дин or гост;
               or strength is "?", but the lower text has "кл" or a number like 8.8 or 8,8 (a digit, a point or a comma, then 8 or 9)

outcome(row, answer): "к человеку" if there are doubts, else "верно" if right(row, answer), else "тихая ошибка".
tally(rows, answers): {"верно": n, "к человеку": n, "тихая ошибка": n, "зря": n}; "зря" is how many right cards went to a person.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from P6.parts import COATING_STEMS, COATINGS, KINDS, STRENGTHS, load, named, numbers, right  # noqa: E402


def doubts(text: str, card: str) -> list[str]:
    parts = card.split(" | ")
    if len(parts) != 5:
        return ["форма"]
    kind, standard, size, strength, coating = parts
    if (kind not in KINDS or strength not in STRENGTHS or coating not in COATINGS
            or not re.fullmatch(r"\?|M\d+(x\d+(\.\d+)?){0,2}", size) or not re.fullmatch(r"\?|(DIN|ГОСТ) \d+", standard)):
        return ["форма"]
    low, there, words, found = text.lower(), numbers(text), named(text), []
    values = re.findall(r"[\d.]+", size)
    if values:
        length = len(values) > 1 and float(values[-1]) >= 3
        if not set(values) <= there or length != (kind in ("болт", "винт", "шпилька")):
            found.append("размер")
    if standard != "?" and standard.split()[1] not in there and standard not in words:
        found.append("стандарт")
    if strength != "?" and not {strength.lstrip("A"), strength.replace(".", "").lstrip("A")} & there:
        found.append("прочность")
    if coating != "?" and (not re.search(COATING_STEMS[coating], low) or coating == "цинк" and re.search(COATING_STEMS["горячий цинк"], low)):
        found.append("покрытие")
    if standard == "?" and (words or re.search("din|дин|гост", low)) or strength == "?" and re.search(r"кл|\d[.,][89]", low):
        found.append("пропуск")
    return found


def outcome(row: dict, answer: str) -> str:
    if doubts(row["text"], answer):
        return "к человеку"
    return "верно" if right(row, answer) else "тихая ошибка"


def tally(rows: list[dict], answers: list[str]) -> dict:
    marks = [outcome(row, answer) for row, answer in zip(rows, answers, strict=True)]
    wasted = sum(mark == "к человеку" and right(row, answer) for row, answer, mark in zip(rows, answers, marks))
    return {name: marks.count(name) for name in ("верно", "к человеку", "тихая ошибка")} | {"зря": wasted}


def show(name: str = "dev") -> None:
    from importlib import import_module
    rows, rules = load(name), import_module("P6.3.rules")
    answers = [rules.card(row["text"]) for row in rows]
    print(f"rules on {name}:", tally(rows, answers), "of", len(rows))
    for row, answer in zip(rows, answers):
        if outcome(row, answer) == "тихая ошибка":
            print(f"  {row['text']}\n     right: {row['card']}\n     rules: {answer}")


if __name__ == "__main__":
    show("test" if "test" in sys.argv else "dev")
