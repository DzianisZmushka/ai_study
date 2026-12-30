"""The report of a saved run. No model is needed. Usage: uv run python P1/5/show.py main [test]"""
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("task", HERE / "task.py")
task = importlib.util.module_from_spec(spec)
spec.loader.exec_module(task)
name = "_".join(sys.argv[1:]) or "main"
file = HERE.parent / "data" / "runs" / f"{name}.json"
if not file.exists():
    raise SystemExit(f"Нет прогона {file.name}. Сначала: uv run python P1/3/run.py")
rows = json.loads(file.read_text(encoding="utf-8"))
r = task.report(rows)
print(f"{name}: документов {len(rows)}, полностью верны {r['full']}")
print(f"без человека {r['auto']}, из них с ошибкой {r['auto_bad']}, с неверной суммой {len(r['money'])}: {r['money']}")
print(f"человек проверил зря {r['extra_work']}")
print(f"{'поле':<10}{'верно':>7}{'не то':>7}{'пусто':>7}{'выдумано':>10}")
for field, k in r["fields"].items():
    print(f"{field:<10}{k['right']:>7}{k['wrong']:>7}{k['missed']:>7}{k['invented']:>10}")
print("ловушки:", ", ".join(f"{trap} {good}/{count}" for trap, (good, count) in sorted(r["traps"].items(), key=lambda p: p[1][0] / p[1][1])))
