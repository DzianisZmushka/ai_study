"""A trained model against its rivals on the same lines. No model is called: the answers are saved by run.py and train.py.

  uv run python P6/5/compare.py v2            # dev, functions of your task.py
  uv run python P6/5/compare.py v2 test solution
"""
import json
import sys
from importlib import import_module
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from P6.parts import DATA, OUT, load, right  # noqa: E402
from P6.table import runs  # noqa: E402

words = [a for a in sys.argv[1:] if a not in ("test", "solution")]
name = words[0] if words else "v2"
task = import_module("P6.5.solution" if "solution" in sys.argv else "P6.5.task")
gate = import_module("P6.3.solution")
part = "test" if "test" in sys.argv else "dev"
rows, found = load(part), runs()


def answers(run: str) -> dict:
    return (found.get(run) or found[run + "*"])["answers"]


if __name__ == "__main__":
    model = answers(name if name.endswith("-short") else f"{name}-short")
    print(f"{part}, {len(rows)} lines, model {name}")
    for rival in found:
        if rival.rstrip("*") in (f"{name}-short", name) or any(row["text"] not in answers(rival) for row in rows):
            continue
        got = task.pairs(rows, answers(rival), model)
        print(f"  {rival:<26} → {name}: fixed {len(got['fixed'])}, broken {len(got['broken'])}, p = {got['p']:.3f}")
    print("\nby kind of line, right / all")
    rules = answers("rules-code")
    for tag, (good, every) in task.by_tag(rows, model).items():
        print(f"  {tag:<10} {name} {good}/{every}   rules {task.by_tag(rows, rules)[tag][0]}/{every}")
    print("\nwho writes to the directory without a person")
    for title, source in (("rules", rules), (name, model)):
        print(f"  {title:<16}", gate.tally(rows, [source[row["text"]] for row in rows]))
    marks = [(row, *task.agree(row["text"], rules[row["text"]], model[row["text"]])) for row in rows]
    auto = [(row, card) for row, card, status in marks if status == "auto"]
    print(f"  {'both agree':<16} auto {len(auto)}, silent errors {sum(not right(row, card) for row, card in auto)}, to a person {len(rows) - len(auto)}")
    print("\nstill wrong")
    for row in rows:
        if not right(row, model[row["text"]]):
            print(f"  {row['tag']}: {row['text']}\n     right: {row['card']}\n     got:   {model[row['text']]}")
    places = [(OUT / run / "report.json", DATA / "reports" / f"{run}.json") for run in ("base", name)]
    base, new = (own if own.exists() else ready for own, ready in places)
    if base.exists() and new.exists():
        one, two = (json.loads(file.read_text(encoding="utf-8"))["side"]["marks"] for file in (base, new))
        print(f"\nother skills: {sum(one)} → {sum(two)} of {len(one)}, forgotten {sum(a and not b for a, b in zip(one, two))}, learned {sum(b and not a for a, b in zip(one, two))}")
