"""Where the time goes. Needs own_time from your task.py.

Usage: uv run python E10/4/report.py [file]        default: the ready trace E10/4/traces.jsonl
"""
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
args = [a for a in sys.argv[1:] if not a.startswith("--")]
spec = importlib.util.spec_from_file_location("tracer", HERE / ("solution.py" if "--solution" in sys.argv else "task.py"))
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

spans = [json.loads(line) for line in (HERE / (args[0] if args else "traces.jsonl")).read_text(encoding="utf-8").splitlines()]
roots = sorted((s for s in spans if s["parent"] is None), key=lambda s: s["start"])
total = sum(s["seconds"] for s in roots)
print(f"запросов {len(roots)}, вместе {total:.0f} с\n\nсобственное время")
names = {s["id"]: s["name"] for s in spans}
for span in spans:  # name an attempt after its call
    if span["name"] == "attempt":
        span["name"] = f"  попытка {span['attributes']['app.attempt']}: {names[span['parent']]}"
for name, seconds in module.own_time(spans).items():
    print(f"  {name:<32}{seconds:>7.1f} с {seconds / total:>5.0%}")
print("\nзапрос   секунд  вход  выход  закончил        цитаты  проверка")
for number, root in enumerate(roots, 1):
    chats = [s for s in spans if s["trace"] == root["trace"] and s["name"].startswith("chat")]
    a = [s["attributes"] for s in chats]
    print(f"{number:>4} {root['seconds']:>10.1f} {sum(x.get('gen_ai.usage.input_tokens', 0) for x in a):>5}"
          f" {sum(x.get('gen_ai.usage.output_tokens', 0) for x in a):>6}"
          f"  {','.join(f for x in a for f in x.get('gen_ai.response.finish_reasons', ['-'])):<18}"
          f" {root['attributes'].get('app.citations', '-')!s:<8} {root['attributes'].get('app.confirmed', '-')}")
