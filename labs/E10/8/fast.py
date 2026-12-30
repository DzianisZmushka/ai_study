"""The fast part of CI: no model, less than a second. Every line of the output is a problem, exit 1 if there are any.

Usage: uv run python E10/8/fast.py
"""
import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
prompt = (HERE / "prompts" / "ticket.md").read_text(encoding="utf-8")
baseline = json.loads((HERE / "baseline.json").read_text(encoding="utf-8"))
tickets = [t for name in ("tickets", "tickets_new")
           for t in json.loads((HERE.parents[1] / "E4" / f"{name}.json").read_text(encoding="utf-8"))]
golden = hashlib.sha256(json.dumps(tickets, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:8]  # as in nightly.py

problems = []
labels, used = re.findall(r"→ (\w+)", prompt), {t["label"] for t in tickets}
if set(labels) != used:
    problems.append(f"темы в промпте и в примерах разные: {sorted(set(labels) ^ used)}")
if len(labels) != len(set(labels)):
    problems.append("тема названа дважды")
if left := re.findall(r"\{\w+\}|TODO|<<<<|>>>>", prompt):
    problems.append(f"в промпте остались заготовки: {left}")
if len(prompt) > 1500:
    problems.append(f"промпт {len(prompt)} знаков, предел 1500")
if len({t['text'] for t in tickets}) != len(tickets):
    problems.append("в наборе повторяется пример")
if baseline["golden"] != golden:
    problems.append("набор изменился, а baseline старый: прогони промпт из main на новом наборе и прими результат")
print("\n".join(problems) or f"промпт {len(prompt)} знаков, тем {len(labels)}, примеров {len(tickets)}: порядок")
sys.exit(bool(problems))
