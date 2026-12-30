"""The change of a model step by step. AI wrote the helpers, and the release went wrong. Fix them.

in_canary(user, release, share) -> bool: does this person get the new model. share is from 0 to 1.
- the answer is always the same for the same arguments, also after a restart of the program;
- about `share` of all people get True; share 0 is nobody, share 1 is everybody;
- who is in at a small share stays in at every bigger one of the same release;
- another release picks other people.

to_label(rows, critical) -> [id, ...]: what a person must label after the shadow run. A row is
{"id": int, "old": answer, "new": answer}. Only rows where the answers differ. First the rows where old or new is in the set
critical, then the others; by id inside both groups.

compare(rows) -> {"fixed": [ids], "broken": [ids], "topics": {topic: {"fixed": n, "broken": n}}}
Here a row also has "label": the right answer or None. fixed: old is wrong, new is right. broken: the other way round.
topics is grouped by label, only topics with at least one fixed or broken. Rows with equal answers are skipped, labelled or not.
A row where the answers differ and label is None: ValueError, the comparison would be a lie.

next_share(share, control, canary, enough=200, worse=0.02) -> the new share. control and canary: {"requests": n, "bad": n}.
- the share of bad ones in canary is higher than in control by more than `worse`, and canary has at least `enough` requests: 0.0;
- fewer than `enough` requests in canary or in control: the same share, wait;
- otherwise the next step of STEPS; the last one stays.
"""
import random

STEPS = (0.05, 0.25, 1.0)


def in_canary(user: str, release: str, share: float) -> bool:
    return random.random() < share


def to_label(rows: list[dict], critical: set[str]) -> list[int]:
    return [row["id"] for row in rows[:50]]


def compare(rows: list[dict]) -> dict:
    fixed = [r["id"] for r in rows if r["new"] == r["label"]]
    broken = [r["id"] for r in rows if r["old"] == r["label"] and r["new"] != r["label"]]
    return {"fixed": fixed, "broken": broken, "topics": {}}


def next_share(share: float, control: dict, canary: dict, enough: int = 200, worse: float = 0.02) -> float:
    if canary["bad"] > control["bad"]:
        return 0.0
    return STEPS[STEPS.index(share) + 1]
