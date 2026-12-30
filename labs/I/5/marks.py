"""Check the marks from a chat: is every quote really in my answers? task.py must be ready.

Usage: uv run python I/5/marks.py I/5/out/answers.txt I/5/out/marks.json
answers.txt: my answers, each after a line "# 1", "# 2"… An answer to a follow-up question goes under the same number.
             The folder I/5/out may not exist yet: create it.
marks.json: ask Claude: «Повтори таблицу как JSON: список объектов q, criterion, score, quote.
            criterion: point, number, check, limit, fact».
"""
import importlib.util
import json
import re
import sys
from pathlib import Path

spec = importlib.util.spec_from_file_location("task", Path(__file__).resolve().parent / "task.py")
task = importlib.util.module_from_spec(spec)
spec.loader.exec_module(task)

parts = re.split(r"^#\s*(\d+)\s*$", Path(sys.argv[1]).read_text(encoding="utf-8-sig"), flags=re.M)
answers = {int(n): text for n, text in zip(parts[1::2], parts[2::2])}
good, bad = task.accept(answers, json.loads(Path(sys.argv[2]).read_text(encoding="utf-8-sig")))
print(f"Принято оценок: {len(good)}, отброшено: {len(bad)}")
for mark in bad:
    print(f"  ответ {mark['q']}, {mark['criterion']}, балл {mark['score']}: «{mark['quote']}»")
totals = task.summary(good)
for criterion in task.weakest(good):
    print(f"{criterion:<7} {totals[criterion][0]:.1f} из 2, оценок {totals[criterion][1]}")
