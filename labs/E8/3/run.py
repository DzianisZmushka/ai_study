"""Your agent on 16 tasks of the support. Usage: uv run python E8/3/run.py [main|strong] [number of a task]

One task: 10-60 seconds. All the tasks: about 10 minutes, leave it in the background. The trajectories go to E8/3/runs_<role>.json.
"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from agent import SCHEMAS, SYSTEM, TASKS, World, is_done, load, model, path  # noqa: E402

role = "strong" if "strong" in sys.argv else "main"
only = [int(a) for a in sys.argv[1:] if a.isdigit()]
rows, started = [], time.perf_counter()
for number, task in enumerate(TASKS, 1):
    if only and number not in only:
        continue
    world, usage, begin = World(), [], time.perf_counter()
    start = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": task[0]}]
    r = load(3).run_agent(start, world.tools(), model(role, list(SCHEMAS.values()), usage))
    row = {"task": number, "text": task[0], "done": is_done(task, world, r["answer"]), "stopped": r["stopped"], "steps": r["steps"],
           "path": path(r["messages"]), "answer": r["answer"], "changes": str(world.changes()), "expected": str(task[1]),
           "usage": usage, "tokens": [sum(u[0] for u in usage), sum(u[1] for u in usage)], "seconds": round(time.perf_counter() - begin, 1), "messages": r["messages"]}
    rows.append(row)
    print(f"{'+' if row['done'] else '-'} {number}. {task[0]}\n    {' → '.join(row['path']) or 'без инструментов'}\n    {r['answer'][:220]!r}"
          f"\n    {row['stopped']}, шагов {row['steps']}, {row['seconds']} с, токенов {row['tokens']}, изменения {row['changes']}", flush=True)
if not only:
    (Path(__file__).parent / f"runs_{role}.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{role}: сделано {sum(r['done'] for r in rows)} из {len(rows)}, {(time.perf_counter() - started) / len(rows):.0f} с на задачу")
