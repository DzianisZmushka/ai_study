"""Cleaning of an export before training. The model answer.

    uv run python P6/2/solution.py            # cleans data/raw.jsonl, prints what was thrown away and why
    uv run python P6/2/solution.py save       # the same and writes out/train.jsonl

key(text) is equal for two lines that differ only in letter case, in spaces and punctuation, or in letters that look the same:
Cyrillic "М8х40" and Latin "M8x40". Use low.translate(TWINS) from parts: it turns lower Cyrillic letters into Latin twins.
A point or a comma between digits stays a point: "8,8" and "8.8" are equal, "8.8" and "88" are not. Numbers matter here:
M8x40 and M8x45 are different goods, not a copy, and "8 40" is not "840". The order of words matters too.

prepare(raw, exam) returns (kept, dropped). raw and exam are lists of {"text", "card"}. The order of raw is saved in both lists.
kept: rows as they were. dropped: {"text", "card", "why"}; why is the first reason that fits:
  "форма"   the card is not five parts with " | ", or a part is not allowed: kind not in KINDS, strength not in STRENGTHS,
            coating not in COATINGS, size is not "?" and not like M8, M8x40, M12x1.25x60
  "метка"   a number of the size (8 and 40 in M8x40) is not in numbers(text)
  "утечка"  the exam has a line with the same key, or the very same card
  "спор"    among the rows without the three reasons above there is another one with the same key and another card: all of them go
  "копия"   the same key as in a row that is already kept
"""
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from P6.parts import COATINGS, KINDS, OUT, STRENGTHS, TWINS, load, numbers, save  # noqa: E402


def key(text: str) -> str:
    low = re.sub(r"(?<=\d),(?=\d)", ".", text.lower()).translate(TWINS)
    return " ".join(re.findall(r"\d+(?:\.\d+)?|[^\W\d_]+", low))


def form(card: str) -> bool:
    parts = card.split(" | ")
    if len(parts) != 5:
        return False
    kind, _, size, strength, coating = parts
    return (kind in KINDS and strength in STRENGTHS and coating in COATINGS
            and re.fullmatch(r"\?|M\d+(x\d+(\.\d+)?){0,2}", size) is not None)


def prepare(raw: list[dict], exam: list[dict]) -> tuple[list[dict], list[dict]]:
    keys, cards = {key(row["text"]) for row in exam}, {row["card"] for row in exam}

    def reason(row: dict) -> str:
        if not form(row["card"]):
            return "форма"
        size = row["card"].split(" | ")[2]
        if not set(re.findall(r"[\d.]+", size)) <= numbers(row["text"]):
            return "метка"
        return "утечка" if key(row["text"]) in keys or row["card"] in cards else ""

    first = [reason(row) for row in raw]
    answers = {}  # key → the different cards of good rows
    for row, why in zip(raw, first):
        if not why:
            answers.setdefault(key(row["text"]), set()).add(row["card"])
    kept, dropped, seen = [], [], set()
    for row, why in zip(raw, first):
        name = key(row["text"])
        why = why or ("спор" if len(answers[name]) > 1 else "копия" if name in seen else "")
        if why:
            dropped.append({**row, "why": why})
        else:
            seen.add(name)
            kept.append(row)
    return kept, dropped


if __name__ == "__main__":
    raw = load("raw")
    kept, dropped = prepare(raw, load("dev") + load("test"))
    print(f"{len(raw)} rows: kept {len(kept)},", dict(Counter(row["why"] for row in dropped)))
    for why in dict.fromkeys(row["why"] for row in dropped):
        print(f"\n{why}:", *[f"  {r['text']}  →  {r['card']}" for r in dropped if r["why"] == why][:4], sep="\n")
    if "save" in sys.argv:
        save(kept, OUT / "train.jsonl")
        print("\nsaved:", OUT / "train.jsonl")
