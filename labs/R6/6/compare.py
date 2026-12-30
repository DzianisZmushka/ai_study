"""Before and after on the harness of E5.8. The answers are ready in a report of R6.4, no model is called.

  uv run python R6/6/compare.py                          # the report of the lesson
  uv run python R6/6/compare.py R6/4/adapter/report.json # your own training
"""
import importlib.util
import json
import sys
from pathlib import Path

LABS = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(LABS))
from R6.repairs import DATA, fields, load  # noqa: E402
from R6.tune import side_right  # noqa: E402

spec = importlib.util.spec_from_file_location("harness", LABS / "E5" / "8" / "solution.py")
harness = importlib.util.module_from_spec(spec)
spec.loader.exec_module(harness)
report = json.loads(Path(sys.argv[1] if len(sys.argv) > 1 else DATA / "report.json").read_text(encoding="utf-8"))
test = [{"id": i, "text": r["text"], "card": r["card"]} for i, r in enumerate(load("test"))]
side = [{"id": i, "text": r["question"], "right": r["right"], "kind": r["kind"]} for i, r in enumerate(load("side"))]


def measure(name, cases, check):
    ready = dict(zip([c["text"] for c in cases], report[name]["answers"]))
    result = harness.run(cases, ready.__getitem__, check, name, {})
    print(f"{name:<14}", harness.summary(result))
    return result


def same_card(case, answer):
    return fields(answer) == fields(case["card"])


runs = {name: measure(name, test, same_card) for name in ("before long", "before short", "after short")}
others = {name: measure(name, side, side_right) for name in ("before side", "after side")}
for title, one, two in (("cards: long before → short after", runs["before long"], runs["after short"]),
                        ("side tasks: before → after", others["before side"], others["after side"])):
    cases = test if title.startswith("cards") else side
    pairs = list(zip(cases, one["rows"], two["rows"]))
    fixed, broken = [p for p in pairs if p[2]["right"] > p[1]["right"]], [p for p in pairs if p[2]["right"] < p[1]["right"]]
    print(f"\n{title}: fixed {len(fixed)}, broken {len(broken)}")
    for case, a, b in broken:
        print("  broken:", case["text"].replace("\n", " ")[:80], "|", a["answer"][:40].replace("\n", " "), "→", b["answer"][:40].replace("\n", " "))
print("\nstill wrong cards:")
for case, row in zip(test, runs["after short"]["rows"]):
    if not row["right"]:
        print("  ", case["card"], "→", row["answer"], "|", case["text"])
