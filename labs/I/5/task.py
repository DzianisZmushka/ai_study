"""The interviewer (Claude or a local model) gives marks for my answers. AI wrote code that believes every mark
and prints one average. Accept only the marks that can be checked, and find out whether the interviewer sees mistakes at all.

CRITERIA: the five things an answer is marked for.
A mark is a dict {"q": question id, "criterion": str, "score": 0 | 1 | 2, "quote": words from my answer}.

accept(answers, marks): answers is {question id: text of my answer}. Returns (good, bad), two lists of marks,
    unchanged and in the original order. A mark is bad if
    - the question id or the criterion is unknown, or the score is not the integer 0, 1 or 2 (True is not a score);
    - the quote is not in the answer to that question. Letter case, "ё"/"е", repeated spaces and line breaks do not matter.
      An empty quote (nothing left after removing spaces) is allowed only with score 0: there is nothing to quote;
    - another mark has the same question and criterion: which one is right is unknown, so all of them are bad.
      Marks that are bad for other reasons do not count as "another mark".
summary(good): {criterion: (average score, number of marks)}, only for criteria that have marks.
weakest(good): the criteria of summary, the lowest average first. Equal: in the order of CRITERIA.
calibrate(plants, found): plants is {answer id: True if I planted an error there}, found is {answer id: True if the
    interviewer reported an error}. Returns {"caught": (reported, all planted), "false_alarm": (reported, all clean)}.
    An id that is in plants but not in found: ValueError with this id in the text. Extra ids in found are ignored.
"""

CRITERIA = ("point", "number", "check", "limit", "fact")


def accept(answers: dict, marks: list[dict]) -> tuple[list[dict], list[dict]]:
    good = [m for m in marks if m["q"] in answers and m["score"] in (0, 1, 2)]
    bad = [m for m in marks if m not in good]
    return good, bad


def summary(good: list[dict]) -> dict:
    result = {}
    for criterion in CRITERIA:
        scores = [m["score"] for m in good if m["criterion"] == criterion]
        result[criterion] = (sum(scores) / max(len(scores), 1), len(scores))
    return result


def weakest(good: list[dict]) -> list[str]:
    totals = summary(good)
    return sorted(totals, key=lambda c: totals[c][0])


def calibrate(plants: dict, found: dict) -> dict:
    right = sum(found.get(i, False) == planted for i, planted in plants.items())
    return {"caught": (right, len(plants)), "false_alarm": (len(plants) - right, len(plants))}
