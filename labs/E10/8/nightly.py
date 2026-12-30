"""The slow part of CI: the model answers 40 tickets, the gate compares with baseline.json. Needs your task.py.

uv run python E10/8/nightly.py replay v2     the gate on a saved run: v1, v2, v3 (E5.6) or strong (E4.6), at once
uv run python E10/8/nightly.py run           ask the model now; one run took 3 min 40 s on 3 CPU cores
uv run python E10/8/nightly.py run 3         three runs, the majority decides
uv run python E10/8/nightly.py accept        make the last "run" the new baseline; do it only on the main branch
"""
import hashlib
import importlib.util
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LABS = HERE.parents[1]
sys.path.insert(0, str(LABS))
args = [a for a in sys.argv[1:] if not a.startswith("--")]
spec = importlib.util.spec_from_file_location("gate", HERE / ("solution.py" if "--solution" in sys.argv else "task.py"))
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

tickets = [t for name in ("tickets", "tickets_new")
           for t in json.loads((LABS / "E4" / f"{name}.json").read_text(encoding="utf-8"))]
golden = hashlib.sha256(json.dumps(tickets, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:8]
critical = {i for i, t in enumerate(tickets, 1) if t["label"] == "расторжение"}


def judged(topics: list) -> dict:
    return {"golden": golden, "answers": {str(i): None if got is None else got == t["label"]
                                          for i, (got, t) in enumerate(zip(topics, tickets), 1)}}


def ask_model() -> dict:
    from common.llm import ask
    prompt = (HERE / "prompts" / "ticket.md").read_text(encoding="utf-8")
    schema = {"type": "object", "properties": {"topic": {"type": "string", "enum": re.findall(r"→ (\w+)", prompt)}},
              "required": ["topic"], "additionalProperties": False}
    topics = []
    for ticket in tickets:
        try:
            topics.append(json.loads(ask([{"role": "system", "content": prompt}, {"role": "user", "content": ticket["text"]}],
                                         temperature=0, max_tokens=30, response_format={"type": "json_schema", "json_schema": {
                                             "name": "ticket", "strict": True, "schema": schema}}))["topic"])
        except Exception as error:  # written as a failure of the program, the gate decides
            print(f"сбой: {type(error).__name__}")
            topics.append(None)
    return judged(topics)


def saved(name: str) -> dict:
    if name == "strong":
        return judged([row["answer"] for row in json.loads((LABS / "E4/6/answers_strong.json").read_text(encoding="utf-8"))])
    runs = {r["prompt"]: r["got"] for r in json.loads((LABS / "E5/6/runs.json").read_text(encoding="utf-8"))}
    return judged([runs[name][str(i)] for i in range(1, len(tickets) + 1)])


if not args:
    sys.exit(__doc__)
last = HERE / "last_run.json"
if args[0] == "accept":
    if not last.exists():
        sys.exit("сначала сделай прогон: nightly.py run 3")
    result = json.loads(last.read_text(encoding="utf-8"))
    if result.pop("failures"):
        sys.exit("в прогоне были сбои программы: почини сервер и повтори, иначе они станут нормой")
    (HERE / "baseline.json").write_text(json.dumps(result), encoding="utf-8")
    sys.exit()
runs = [saved(args[1])] if args[0] == "replay" else [ask_model() for _ in range(int(args[1]) if len(args) > 1 else 1)]
baseline = HERE / "baseline.json"
result = module.gate(json.loads(baseline.read_text(encoding="utf-8")) if baseline.exists() else {}, runs, critical)
if args[0] == "run":  # what most of the runs say: the same rule as in the gate
    voted = {i: sum(run["answers"][i] is True for run in runs) * 2 > len(runs) for i in runs[0]["answers"]}
    failures = sum(v is None for run in runs for v in run["answers"].values())
    last.write_text(json.dumps({"golden": golden, "answers": voted, "failures": failures}), encoding="utf-8")
for run in runs:
    print(f"верно {sum(v is True for v in run['answers'].values())} из {len(tickets)}")
print({0: "можно выпускать", 1: "СТОП", 2: "ПРОГОН НЕГОДЕН"}[result["exit"]], *result["reasons"], sep="\n  ")
if result["flaky"]:
    print("ответ меняется от прогона к прогону:", ", ".join(result["flaky"]))
sys.exit(result["exit"])
