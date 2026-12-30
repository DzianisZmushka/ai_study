"""The table of the experiments from the saved runs. No model, a second. The verdicts are counted again by your P3.3.

Usage: uv run python P3/4/report.py [dev|test] [groups]      "groups" adds the right answers by the groups of questions
"""
import json
import statistics
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from parts import RUNS, load, questions  # noqa: E402

part = "test" if "test" in sys.argv else "dev"
verdict, known = load(3).verdict, {q["id"]: q for q in questions()}
NAMES = {"right": "верно", "silent": "тихая", "invented": "выдумка", "loud": "громкая", "refused": "зря отказ", "right_refusal": "верный отказ"}
print(f"{'':<11}{'всего':>6}" + "".join(f"{n:>14}" for n in NAMES.values()) + f"{'с на вопрос':>13}")
groups = {}
for file in sorted(RUNS.glob(f"v*_{part}.json")):
    rows = json.loads(file.read_text(encoding="utf-8"))
    name = file.stem.removesuffix(f"_{part}")
    found = [(r, verdict(known[r["id"]], r["outcome"])) for r in rows]
    c = Counter(v for _, v in found)
    print(f"{name:<11}{len(rows):>6}" + "".join(f"{c[n]:>14}" for n in NAMES) + f"{statistics.median(r['seconds'] for r in rows):>13.1f}")
    for r, v in found:
        groups.setdefault(r["group"], {}).setdefault(name, []).append(v in ("right", "right_refusal"))
if "groups" in sys.argv:
    names = sorted({n for g in groups.values() for n in g})
    print("\nправильное поведение по группам\n" + f"{'':<12}" + "".join(f"{n:>12}" for n in names))
    for group, runs in groups.items():
        print(f"{group:<12}" + "".join(f"{f'{sum(runs[n])}/{len(runs[n])}' if n in runs else '':>12}" for n in names))
