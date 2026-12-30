"""The gate of a pull request that changes a prompt. AI wrote one that is green too often. Fix it.

gate(baseline, runs, critical, lose=0, max_errors=0.05) -> {"exit": int, "reasons": [str, ...], "flaky": [id, ...]}

baseline: {"golden": hash of the examples, "answers": {id: True or False}}
runs: one or several runs of the new version, {"golden": ..., "answers": {id: True, False or None}}.
      None means a failure of the program: the server did not answer.
critical: ids that must never break. In the files ids are strings ("8"), in critical and baseline they may also be numbers.

exit 2, "the run is no good", nothing else is judged, flaky is empty:
- there are no runs, or the baseline has no answers;
- some run has another golden;
- some run has no answer for an example of the baseline;
- in some run the share of None is above max_errors.
exit 1, "do not merge":
- a critical example is broken;
- broken minus fixed is above lose.
exit 0 otherwise.

An example of the new version is right if it is right in more than half of the runs; None counts as not right.
Broken: right in the baseline and not right now. Fixed: the other way round. Examples absent in the baseline are not judged.
flaky: ids (strings) that are right in some runs and not right in others, sorted by number.
reasons: one string for every rule that fired. The reasons with broken examples name their ids. Exit 0: an empty list.
"""


def gate(baseline: dict, runs: list[dict], critical: set, lose: int = 0, max_errors: float = 0.05) -> dict:
    if not baseline or not runs:
        return {"exit": 0, "reasons": [], "flaky": []}
    old, new = baseline["answers"], runs[-1]["answers"]
    reasons = []
    before = sum(old.values()) / len(old)
    after = sum(1 for right in new.values() if right) / len(new)
    broken = [id for id in new if old.get(id) and not new[id]]
    if any(id in critical for id in broken):
        reasons.append("сломан критичный пример: " + ", ".join(broken))
    if after < before - 0.05:
        reasons.append(f"точность упала с {before:.0%} до {after:.0%}")
    return {"exit": 1 if reasons else 0, "reasons": reasons, "flaky": []}
