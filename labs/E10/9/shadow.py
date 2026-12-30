"""The shadow run of the course: qwen 2b works, 4b answers the same 40 tickets silently. The answers are saved in E4/6.

Usage: uv run python E10/9/shadow.py         needs your task.py
"""
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LABS = HERE.parents[1]
spec = importlib.util.spec_from_file_location("task", HERE / ("solution.py" if "--solution" in sys.argv else "task.py"))
task = importlib.util.module_from_spec(spec)
spec.loader.exec_module(task)

old, new = (json.loads((LABS / "E4" / "6" / f"answers_{name}.json").read_text(encoding="utf-8")) for name in ("main", "strong"))
rows = [{"id": i, "old": a["answer"], "new": b["answer"], "label": None} for i, (a, b) in enumerate(zip(old, new), 1)]
ids = task.to_label(rows, {"расторжение"})
print(f"обращений {len(rows)}, ответы разошлись в {len(ids)}: {ids}")
for i in ids:  # here a person would write the label
    rows[i - 1]["label"] = old[i - 1]["label"]
    print(f"  {i:>2} верно: {rows[i - 1]['label']:<12} было: {rows[i - 1]['old']:<12} стало: {rows[i - 1]['new']:<12} {old[i - 1]['text'][:60]}")
result = task.compare(rows)
print(f"исправлено {len(result['fixed'])}, сломано {len(result['broken'])}: {result['broken']}")
for topic, numbers in result["topics"].items():
    print(f"  {topic:<12} исправлено {numbers['fixed']}, сломано {numbers['broken']}")
