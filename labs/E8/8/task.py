"""An orchestrator gives parts of work to sub-agents. AI's version gives everybody the whole conversation, falls because of
one of them and brings all their text back into the main context. Fix it.

brief(job) → the text of the task for a sub-agent. job = {"goal", "inputs": [..], "result": what to return, "limits": [..]}. Lines:
"Цель: GOAL", "Дано:" and "- X" for each input, "Верни: RESULT", "Ограничения:" and "- X" for each limit. No limits: no last
section. An empty goal, inputs or result: ValueError with the name of the field: a sub-agent cannot ask you a question.

run_team(jobs, worker, workers=3, limit=400) → a list of the same length and in the same order as jobs:
{"goal", "ok": True, "result": text} or {"goal", "ok": False, "error": "TypeName: text"}.
- worker(text) gets only the brief of its job; at most `workers` of them work at the same time, and they do work at the same time;
- a mistake of one, also of its brief, does not stop the others;
- a result longer than limit is cut to limit characters and "… [обрезано]".
"""
from collections.abc import Callable


def brief(job: dict) -> str:
    return job["goal"]


def run_team(jobs: list[dict], worker: Callable[[str], str], workers: int = 3, limit: int = 400) -> list[dict]:
    context, results = "", []
    for job in jobs:
        result = worker(context + brief(job))
        context += result
        results.append({"goal": job["goal"], "ok": True, "result": result})
    return results
