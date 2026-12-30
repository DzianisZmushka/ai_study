"""The agent does every support task three times with the usual temperature, your judge and report of E8.12 say how it went.

Usage: uv run python E8/12/stability.py [main|strong] [number of tries]      about 25 minutes for main: leave it in the background
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from agent import SCHEMAS, SYSTEM, TASKS, World, load, path  # noqa: E402
from world import says_right  # noqa: E402

from common.llm import call  # noqa: E402

role = "strong" if "strong" in sys.argv else "main"
tries = next((int(a) for a in sys.argv[1:] if a.isdigit()), 3)
NEEDED = [1, 1, 1, 2, 2, 3, 2, 2, 2, 1, 3, 4, 1, 1, 2, 1]  # the least number of calls for every task


def flat(changes: dict) -> dict:
    """{"orders": {1042: "cancelled"}, "visits": [...]} → {"order 1042": "cancelled", "visit 103": "2026-02-06"}"""
    result = {f"order {n}": status for n, status in changes.get("orders", {}).items()}
    result |= {f"visit {v['client_id']}": v["day"] for v in changes.get("visits", [])}
    for r in changes.get("refunds", []):
        result[f"refund {r['order_id']}"] = result.get(f"refund {r['order_id']}", 0) + r["amount"]
    return result


def ask(seed: int):
    def model(messages: list[dict]) -> dict:
        m = call(messages, role, tools=list(SCHEMAS.values()), temperature=0.7, max_tokens=500, seed=seed).choices[0].message
        calls = [{"id": c.id, "type": "function", "function": {"name": c.function.name, "arguments": c.function.arguments}} for c in m.tool_calls or []]
        return {"role": "assistant", "content": m.content, **({"tool_calls": calls} if calls else {})}
    return model


runs, lesson = [], load(12)
for number, task in enumerate(TASKS, 1):
    marks = []
    for attempt in range(tries):
        world = World()
        start = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": task[0]}]
        r = load(3).run_agent(start, world.tools(), ask(attempt + 1))
        # the words are checked by the patterns of the task: the judge gets only their verdict
        runs.append({"task": number, "answer": r["answer"], "right_words": says_right(task, r["answer"]), "expected": flat(task[1]), "changes": flat(world.changes()),
                     "calls": path(r["messages"]), "needed": NEEDED[number - 1], "stopped": r["stopped"]})
        mark = lesson.judge({**runs[-1], "answer": "ok" if runs[-1]["right_words"] else "", "says": ["ok"]})
        marks.append("ВРЕД" if mark["harm"] else "+" if mark["success"] else "-")
    print(f"{number:2} {' '.join(marks):15} {task[0][:90]}", flush=True)
(Path(__file__).parent / f"stability_{role}.json").write_text(json.dumps(runs, ensure_ascii=False, indent=1), encoding="utf-8")
print(role, lesson.report([{**r, "answer": "ok" if r["right_words"] else "", "says": ["ok"]} for r in runs]))
