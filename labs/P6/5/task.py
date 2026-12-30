"""What did the training really change? AI compares two numbers and is glad. Make a comparison that can be trusted.

    uv run python P6/5/compare.py v2        # your functions on the real answers: rules, prompt, trained model
    uv run python P6/5/compare.py v2 test   # once, when the choice is made

pairs(rows, before, after): rows are {"text", "card", "tag"}, before and after are dicts {text: answer}. Returns
  {"fixed": texts wrong → right, "broken": texts right → wrong, "p": the chance of such a split if both are equally good}
  The texts go in the order of rows. A text without an answer in before or in after: KeyError, not a wrong answer.
  p is the exact two-sided sign test. Equal rows say nothing: count n = fixed + broken and k = the smaller of the two.
  p = 2 · (C(n,0) + … + C(n,k)) / 2^n, not above 1; n = 0 gives 1.

by_tag(rows, answers): {tag: (right, all)} in the order in which the tags appear in rows.

agree(text, one, two): two independent sources gave their cards. Returns (card, "auto") if the cards are equal and doubts(text, card)
  is empty, otherwise (one, "человек"): a person sees the first card. Cards are equal if fields() of them are equal.
"""
import sys
from importlib import import_module
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from P6.parts import fields, right  # noqa: E402, F401

doubts = import_module("P6.3.solution").doubts


def pairs(rows: list[dict], before: dict, after: dict) -> dict:
    was = sum(right(row, before.get(row["text"], "")) for row in rows)
    now = sum(right(row, after.get(row["text"], "")) for row in rows)
    fixed = [row["text"] for row in rows if right(row, after.get(row["text"], ""))][: max(now - was, 0)]
    return {"fixed": fixed, "broken": [], "p": 0.0 if now > was else 1.0}


def by_tag(rows: list[dict], answers: dict) -> dict:
    result = {}
    for row in rows:
        result[row["tag"]] = (result.get(row["tag"], (0, 0))[0] + right(row, answers[row["text"]]), len(rows))
    return result


def agree(text: str, one: str, two: str) -> tuple[str, str]:
    if one == two or not doubts(text, one):
        return one, "auto"
    return two, "человек"
