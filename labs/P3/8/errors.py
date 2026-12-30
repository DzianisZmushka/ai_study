"""Where the version with words misunderstood the questions. A saved run, no model.

Usage: uv run python P3/8/errors.py v6 [dev|test]
"""
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from parts import RUNS, load, questions  # noqa: E402

name, part = sys.argv[1], "test" if "test" in sys.argv else "dev"
verdict, triage, known = load(3).verdict, load(8).triage, {q["id"]: q for q in questions()}
found = Counter()
for row in json.loads((RUNS / f"{name}_{part}.json").read_text(encoding="utf-8")):
    q, outcome = known[row["id"]], row["outcome"]
    kind = verdict(q, outcome)
    if kind in ("right", "right_refusal"):
        continue
    got = outcome.get("request")
    if q["kind"] != "answer" or "request" not in q or not got:
        why = [f"вопрос «{q['group']}»"]
    elif outcome["status"] == "refuse":
        why = ["отказ"]
    else:
        why = triage(q["request"], got) or ["запрос верный, ошибка в сборке"]
    found.update(why)
    print(f"{q['id']} {kind:<9} {', '.join(why):<28} {q['q']}")
    if got:
        print(f"{'':<15}{json.dumps({k: v for k, v in got.items() if v}, ensure_ascii=False)} {outcome.get('reason', '')[:60]}")
print("\n" + "\n".join(f"{n:>3}  {why}" for why, n in found.most_common()))
