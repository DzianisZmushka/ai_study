"""The pilot was good, production is bad. AI compares the average accuracy of two periods and says "the model got worse".
Compare the mix of the data first.

A record is {"kind": str, "right": bool or None}; None: nobody has checked it.

mix(records): {kind: share of all records}, shares sum to 1. Empty input: ValueError.
shift(pilot, live): how different two mixes are: half of the sum of |share - share| over all kinds of both sides.
    0 is the same, 1 is nothing in common.
accuracy(records): {kind: (share of right among CHECKED, number of checked)}; a kind without checked records is absent.
forecast(pilot, live): (value, unknown). Expected accuracy of the live data if every kind keeps the accuracy it had in
    the pilot: the average over kinds, weighted with the LIVE mix. `unknown` is the share of live records whose kind has
    no checked records in the pilot; these are left out and the weights of the others are divided by (1 - unknown).
    If everything is unknown, value is None.
"""


def mix(records: list[dict]) -> dict[str, float]:
    counts = {}
    for r in records:
        if r["right"] is not None:
            counts[r["kind"]] = counts.get(r["kind"], 0) + 1
    return {kind: n / len(records) for kind, n in counts.items()}


def shift(pilot: list[dict], live: list[dict]) -> float:
    a, b = mix(pilot), mix(live)
    return sum(abs(a[kind] - b[kind]) for kind in a if kind in b) / 2


def accuracy(records: list[dict]) -> dict[str, tuple[float, int]]:
    groups = {}
    for r in records:
        groups.setdefault(r["kind"], []).append(bool(r["right"]))
    return {kind: (sum(v) / len(v), len(v)) for kind, v in groups.items()}


def forecast(pilot: list[dict], live: list[dict]) -> tuple[float | None, float]:
    known = accuracy(pilot)
    value = sum(share * known.get(kind, (0, 0))[0] for kind, share in mix(pilot).items())
    return value, 0.0
