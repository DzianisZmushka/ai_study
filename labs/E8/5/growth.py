"""How the prompt of an agent grows from step to step. Needs no model: reads the runs saved by E8/3/run.py.

Usage: uv run python E8/5/growth.py [main|strong]
"""
import json
import sys
from pathlib import Path

role = "strong" if "strong" in sys.argv else "main"
runs = json.loads((Path(__file__).resolve().parents[1] / "3" / f"runs_{role}.json").read_text(encoding="utf-8"))
for run in sorted(runs, key=lambda r: -r["steps"])[:3]:
    prompts = [u[0] for u in run["usage"]]
    print(f"{run['task']}. {run['text']}\n   prompt по шагам: {prompts}, последний {prompts[-1]}, всего прочитано {sum(prompts)}")
total = [sum(r["tokens"][i] for r in runs) for i in (0, 1)]
print(f"{len(runs)} задач: прочитано {total[0]} токенов, написано {total[1]}, шагов в среднем {sum(r['steps'] for r in runs) / len(runs):.1f}")
