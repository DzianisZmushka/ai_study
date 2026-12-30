"""All measured candidates side by side.

  uv run python P6/table.py                 # dev: look as often as you want
  uv run python P6/table.py test            # once, when the choice is made and written down
  uv run python P6/table.py errors NAME     # dev lines where the run NAME is wrong

Your runs are taken from P6/out/runs, the runs of the lesson (they have * in the table) from P6/data/runs.
"""
import json
import sys
from importlib import import_module
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from P6.parts import DATA, OUT, load, right, score  # noqa: E402

gate = import_module("P6.3.solution")


def runs() -> dict[str, dict]:
    found = {}
    for folder, mark in ((DATA / "runs", "*"), (OUT / "runs", "")):
        for file in sorted(folder.glob("*.json")):
            found[file.stem + mark] = json.loads(file.read_text(encoding="utf-8"))
    return found


if __name__ == "__main__":
    if "errors" in sys.argv:
        name = sys.argv[-1]
        run = runs()[name]
        for row in load("dev"):
            answer = run["answers"][row["text"]]
            if not right(row, answer):
                print(f"{row['tag']}: {row['text']}\n     right: {row['card']}\n     got:   {answer}\n     {gate.outcome(row, answer)} {gate.doubts(row['text'], answer)}")
        sys.exit()
    part = "test" if "test" in sys.argv else "dev"
    rows = load(part)
    print(f"{part}, {len(rows)} lines\n{'run':<28}{'card':>5} |{'kind':>5}{'std':>5}{'size':>5}{'str':>5}{'coat':>5} |{'auto ok':>8}{'person':>7}{'silent':>7} | median, s")
    for name, run in runs().items():
        if missing := sum(row["text"] not in run["answers"] for row in rows):
            print(f"{name:<28}{missing} lines are not answered yet")
            continue
        answers = [run["answers"][row["text"]] for row in rows]
        s, t = score(rows, answers), gate.tally(rows, answers)
        times = sorted(run["seconds"].values())
        print(f"{name:<28}{s['card']:>5} |{s['kind']:>5}{s['standard']:>5}{s['size']:>5}{s['strength']:>5}{s['coating']:>5} |"
              f"{t['верно']:>8}{t['к человеку']:>7}{t['тихая ошибка']:>7} | {times[len(times) // 2] if times else 0:.2f}")
