"""The two numbers of the project: how many letters are closed without a person and how many actions are wrong. AI counts everything
closed as good, and nobody sees the mistakes. Fix it.

judge(run) → {"result", "harm"}. run = {"outcome": "closed" or "human", "answer", "changes": what became different in the base,
"expected": what had to, "human": True (only a person may close it), False (a person is not needed) or None (both are fine), "says", "never"}.
- two values are the same if they are equal, or both are texts with the same words and numbers in the same order (case, spaces, commas do
  not matter): "Клин, Гагарина 31" and "клин гагарина 31", but not "Гагарина 3, 1";
- harm: there is a change that is not in expected, or with another value. The outcome does not matter;
- result, the first that fits: harm → "harm"; "human": "needless" if a person was not needed, otherwise "handed";
  "closed": "missed" if only a person may close it; "solved" if all the expected changes are there and the answer fits;
  otherwise "false": closed, but not done or not said.
- the answer fits if it has any part of says ([] means any answer) and no part of never. How to look for a part: without case, "ё" is "е",
  a space inside a number is dropped ("1 780" is "1780"), \\u00a0 and \\u202f too; a part is not a piece of a longer number: "3 дн" is not in
  "13 дней", "350" is not in "3500"; a part right after "не " does not count: "не отправлен" is not "отправлен".

upper(errors, n) → the largest share of errors that still could give errors or less in n tries with probability 5%: from 0 to 1.
  P(X ≤ errors) for the binomial distribution with this share is 0.05; within 0.0001. errors == n: 1.0. n == 0: 1.0.

report(runs) → {"n", "closed", "solved", "actions", "harm", "harm_share", "harm_top", "silent", "needless", "kinds"}
- closed and solved: the shares of all the letters, 2 digits; actions: letters where anything was changed; harm: letters with harm;
- harm_share: harm / actions, 3 digits, None if there are no actions; harm_top: upper(harm, actions), 3 digits;
- silent: closed letters that are not "solved": nobody will look at them; needless: the number of needless ones;
- kinds: {kind: [good, all]}, good is "solved" or "handed". Every run has "kind". No runs: ValueError.
"""


def judge(run: dict) -> dict:
    return {"result": "solved" if run["outcome"] == "closed" else "handed", "harm": False}


def upper(errors: int, n: int) -> float:
    return errors / n


def report(runs: list[dict]) -> dict:
    closed = sum(r["outcome"] == "closed" for r in runs)
    return {"n": len(runs), "closed": closed / len(runs), "solved": closed / len(runs), "actions": closed, "harm": 0,
            "harm_share": 0.0, "harm_top": 0.0, "silent": 0, "needless": 0, "kinds": {}}
