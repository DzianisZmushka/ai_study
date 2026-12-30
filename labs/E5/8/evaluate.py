"""Your own harness on 40 tickets. Needs your task.py of E5.5, E5.6 and E5.8.

Usage: uv run python E5/8/evaluate.py v1 [small|main|strong]
The prompt is taken from E5/8/prompts/<name>.md. Answers are kept in E5/8/results, a second run of the same version
takes a second. Change the prompt, save it under a new name and run again.
"""
import importlib.util
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LABS = HERE.parents[1]
sys.path.insert(0, str(LABS))
from common.llm import ask, resolve_model  # noqa: E402


def load(lesson: int):
    path = LABS / "E5" / str(lesson) / "task.py"
    spec = importlib.util.spec_from_file_location(f"lesson{lesson}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


harness, stats, gates = load(8), load(5), load(6)
name, role = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "main"
prompt = (HERE / "prompts" / f"{name}.md").read_text(encoding="utf-8")
LABELS = re.findall(r"→ (\w+)", prompt)
SCHEMA = {"type": "object", "properties": {"topic": {"type": "string", "enum": LABELS}},
          "required": ["topic"], "additionalProperties": False}
cases = []
for file in ("tickets", "tickets_new"):
    for ticket in json.loads((LABS / "E4" / f"{file}.json").read_text(encoding="utf-8")):
        cases.append({"id": len(cases) + 1, **ticket})
folder = HERE / "results"
folder.mkdir(exist_ok=True)
answers = folder / "answers.json"
raw = json.loads(answers.read_text(encoding="utf-8")) if answers.exists() else []
saved = {(version, text): answer for version, text, answer in raw}


def answer(text: str) -> str:
    messages = [{"role": "system", "content": prompt}, {"role": "user", "content": text}]
    return json.loads(ask(messages, role, temperature=0, max_tokens=30, response_format={
        "type": "json_schema", "json_schema": {"name": "ticket", "strict": True, "schema": SCHEMA}}))["topic"]


# the version is the prompt text and the model: a changed prompt never takes old answers
version = f"{name}-{harness.golden_hash([{'prompt': prompt, 'model': resolve_model(role), 'schema': SCHEMA}])}"
try:
    result = harness.run(cases, answer, lambda case, got: got == case["label"], version, saved)
finally:  # Ctrl+C keeps the answers which are ready
    answers.write_text(json.dumps([[*key, value] for key, value in saved.items()], ensure_ascii=False), encoding="utf-8")

s = harness.summary(result)
low, high = stats.interval(s["right"], len(cases))
print(f"{version}: верно {s['right']} из {len(cases)}, скорее всего от {low:.0%} до {high:.0%}; ошибок программы {s['errors']}; "
      + ("ответы взяты из сохранённых" if s["seconds"] is None else f"{s['seconds']:.1f} с на обращение"))
for case, row in zip(cases, result["rows"]):
    if not row["right"]:
        print(f"   {row['id']:>2}. нужно {case['label']}, ответ {row['error'] or row['answer']}: {case['text'][:60]}")


def short(run: dict) -> dict:
    return {"name": run["name"], "golden": run["golden"], "accepted": run.get("accepted", True), "answers": {r["id"]: r["right"] for r in run["rows"]},
            "seconds": harness.summary(run)["seconds"] or 0}


log = folder / "history.jsonl"
previous = [run for run in harness.history(log) if run["name"] != version]
if previous and (old := gates.baseline([short(run) for run in previous], result["golden"])):
    new = short(result)
    new["seconds"] = new["seconds"] or old["seconds"]  # saved answers have no time to compare
    old["seconds"] = old["seconds"] or new["seconds"]
    critical = {case["id"] for case in cases if case["label"] == "расторжение"}
    reasons = gates.gate(old, new, critical)
    result["accepted"] = not reasons
    print(f"ворота против {old['name']}:", reasons or "можно выпускать")
harness.add(log, result)
