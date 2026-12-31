"""One way to measure every candidate of the project. Saves each answer at once: an interrupted run goes on from the same line.

  uv run python P6/run.py rules                       # P6/3/rules.py, no model
  uv run python P6/run.py qwen3:0.6b-q8_0 few         # a model of Ollama and the prompt: short, long or few
  uv run python P6/run.py main few
  uv run python P6/run.py fasteners short             # your model after P6.6

dev and test are asked together, but P6/table.py shows only dev until you ask for test.
The result is P6/out/runs/<name>-<how>.json: {"name", "how", "answers": {line: card}, "seconds": {line: s}}
"""
import json
import sys
import time
from importlib import import_module
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from P6.parts import OUT, build_of, load, messages, score  # noqa: E402


def file_of(name: str, how: str) -> Path:
    return OUT / "runs" / (f"{name}-{how}".replace(":", "_").replace("/", "_") + ".json")


def measure(name: str, how: str, answer, build: str = "") -> dict:
    """Ask answer(line) for every line of dev and test that is not answered yet. Answers of another build of the model are thrown away."""
    file = file_of(name, how)
    run = json.loads(file.read_text(encoding="utf-8")) if file.exists() else {"name": name, "how": how, "answers": {}, "seconds": {}}
    if build and run.setdefault("build", build) != build:
        print(f"{name} was made again: its old answers are not used")
        run = {"name": name, "how": how, "build": build, "answers": {}, "seconds": {}}
    file.parent.mkdir(parents=True, exist_ok=True)
    for row in load("dev") + load("test"):
        if row["text"] not in run["answers"]:
            started = time.perf_counter()
            run["answers"][row["text"]] = answer(row["text"])
            run["seconds"][row["text"]] = round(time.perf_counter() - started, 3)
            file.write_text(json.dumps(run, ensure_ascii=False, indent=1), encoding="utf-8")
    return run


if __name__ == "__main__":
    name, how = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "code"
    build = "" if name == "rules" else build_of(name)
    if name == "rules":
        ask_one = import_module("P6.3.rules").card
    else:
        from common.llm import ask

        def ask_one(text):
            return ask(messages(text, how), name, temperature=0, max_tokens=40)

        ask_one("Болт")  # the first call loads the model: it is not a part of the measurement
    run = measure(name, how, ask_one, build)
    rows = load("dev")
    times = sorted(run["seconds"].values())
    print(name, how, "dev:", score(rows, [run["answers"][r["text"]] for r in rows]), "of", len(rows),
          "| median", times[len(times) // 2], "s, slowest", times[-1], "s")
