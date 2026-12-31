"""One version of the system on the questions of the benchmark.

Usage: uv run python P3/4/run.py v1 [dev|test] [strong] [replay=v8]      8-30 minutes, leave it in the background
The result is P3/data/runs/v1_dev.json. Stopped in the middle? Run it again: ready answers are not asked twice.
"new" at the end starts from nothing: use it after a change of a prompt.
"replay=v8" takes the saved answers of the model from the run v8 and does not call it: a second. Only for v6 and later, and only
when the prompt and the form are the same and the code after the model is new: v9 differs from v8 this way.
"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from parts import RUNS, load, questions  # noqa: E402
from versions import system  # noqa: E402

from common.llm import call  # noqa: E402

name = next(a for a in sys.argv[1:] if a[0] == "v" and a[1:].isdigit())
part, role = "test" if "test" in sys.argv else "dev", "strong" if "strong" in sys.argv else "main"
file = RUNS / f"{name}{'_strong' if role == 'strong' else ''}_{part}.json"
RUNS.mkdir(parents=True, exist_ok=True)
rows = json.loads(file.read_text(encoding="utf-8")) if file.exists() and "new" not in sys.argv else []
used = {}
source = next((a[7:] for a in sys.argv if a.startswith("replay=")), "")
saved = {r["q"]: r for r in json.loads((RUNS / f"{source}_{part}.json").read_text(encoding="utf-8"))} if source else {}
if source:
    rows = []


def model(messages, **params) -> str:
    if saved:
        return saved[messages[-1]["content"]]["outcome"]["text"]
    response = call(messages, role, temperature=0, max_tokens=400, **params)
    for key in ("prompt_tokens", "completion_tokens"):
        used[key] = used.get(key, 0) + getattr(response.usage, key)
    return response.choices[0].message.content or ""


ask, verdict, ready = system(name, model), load(3).verdict, {r["id"] for r in rows}
for q in questions(part):
    if q["id"] in ready:
        continue
    used.clear()
    started = time.perf_counter()
    try:
        outcome = ask(q["q"])
    except json.JSONDecodeError as error:  # the answer was cut by max_tokens
        outcome = {"status": "error", "sql": "", "rows": [], "error": f"JSONDecodeError: {error}", "text": error.doc}
    rows.append({"id": q["id"], "group": q["group"], "q": q["q"], "seconds": saved[q["q"]]["seconds"] if saved else round(time.perf_counter() - started, 2), **used, "outcome": outcome})
    file.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{q['id']} {verdict(q, outcome):<14} {rows[-1]['seconds']:>5.1f} с  {q['q']}\n      {' '.join(outcome['sql'].split())[:200]} {outcome.get('reason') or outcome.get('error') or str(outcome['rows'])[:80]}", flush=True)
