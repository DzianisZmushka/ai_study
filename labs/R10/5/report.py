"""The table of the reproduction from runs.jsonl: two metrics of the paper and exact permutation tests.

Usage: uv run python R10/5/report.py --p 47 --dim 64 --steps 3000 --share 0.6
"""
import argparse
import itertools
import json
import statistics
from pathlib import Path

THRESHOLD = 0.95


def first_cross(curve):
    """The first checked step with validation accuracy >= 0.95, or None."""
    return next((step for step, _, val in curve if val >= THRESHOLD), None)


def stable_grok(curve):
    """The first checked step from which validation accuracy stays >= 0.95 until the end of training, or None."""
    found = None
    for step, _, val in curve:
        if val < THRESHOLD:
            found = None
        elif found is None:
            found = step
    return found


def dips(curve):
    """How many times accuracy fell below 0.9 after the first crossing."""
    start = first_cross(curve)
    if start is None:
        return 0
    later = [val for step, _, val in curve if step > start]
    return sum(1 for a, b in zip([1.0] + later, later) if a >= 0.9 > b)


def permutation_p(a, b):
    """Two-sided exact test: how often a random split of all values gives a gap of means at least as large."""
    values, gap = a + b, abs(statistics.mean(a) - statistics.mean(b))
    splits = list(itertools.combinations(range(len(values)), len(a)))
    hits = 0
    for chosen in splits:
        left = [values[i] for i in chosen]
        right = [values[i] for i in range(len(values)) if i not in chosen]
        hits += abs(statistics.mean(left) - statistics.mean(right)) >= gap - 1e-9
    return hits / len(splits)


def describe(values, steps):
    grokked = [v for v in values if v is not None]
    if not grokked:
        return f"none of {len(values)} within {steps}"
    spread = f" ± {statistics.stdev(grokked):.0f}" if len(grokked) > 1 else ""
    return f"{statistics.mean(grokked):.0f}{spread} ({len(grokked)}/{len(values)})"


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for name, value in (("p", 47), ("dim", 64), ("steps", 3000), ("lr", 1e-3), ("share", 0.4)):
        parser.add_argument(f"--{name}", type=type(value), default=value)
    args = parser.parse_args()
    runs = [json.loads(line) for line in (Path(__file__).parent / "runs.jsonl").read_text(encoding="utf-8").splitlines()]
    runs = [r for r in runs if (r["p"], r["dim"], r["steps"], r["lr"], r.get("share", 0.4)) == (args.p, args.dim, args.steps, args.lr, args.share)
            and r["seed"] < 100]
    rules = [rule for rule in ("muon", "ortho", "scale", "adamw", "lean") if any(r["rule"] == rule for r in runs)]
    table = {}
    print(f"p {args.p}, dim {args.dim}, train share {args.share}, lr {args.lr}, {args.steps} steps; mean ± sd over the seeds that crossed (crossed/all)")
    print(f"{'rule':<6} {'first crossing':<22} {'stable grok':<22} {'dips < 0.9':<10} {'final val':<10} seconds")
    for rule in rules:
        mine = sorted((r for r in runs if r["rule"] == rule), key=lambda r: r["seed"])
        first = [first_cross(r["curve"]) for r in mine]
        stable = [stable_grok(r["curve"]) for r in mine]
        table[rule] = first, stable
        print(f"{rule:<6} {describe(first, args.steps):<22} {describe(stable, args.steps):<22} "
              f"{statistics.mean(dips(r['curve']) for r in mine):<10.1f} {statistics.mean(r['curve'][-1][2] for r in mine):<10.3f} "
              f"{statistics.mean(r['seconds'] for r in mine):.0f}   seeds {[r['seed'] for r in mine]}")
    print("\nexact permutation tests, a run that never crossed counts as the last step + 1 (a GUESS: the paper does not say)")
    for left, right in (("ortho", "adamw"), ("muon", "ortho"), ("scale", "adamw"), ("lean", "muon")):
        if left in table and right in table:
            for k, name in ((0, "first crossing"), (1, "stable grok")):
                a = [v if v is not None else args.steps + 1 for v in table[left][k]]
                b = [v if v is not None else args.steps + 1 for v in table[right][k]]
                print(f"  {left} vs {right}, {name}: mean gap {statistics.mean(a) - statistics.mean(b):+.0f}, p = {permutation_p(a, b):.3f}")
