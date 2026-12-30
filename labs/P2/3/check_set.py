"""Checks P2/questions.json against the documents. No model.

Usage: uv run python P2/3/check_set.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from parts import USERS, corpus, facts, load  # noqa: E402

task, rows = load("P2", 3), facts()
print(f"фактов {len(rows)}, вопросов {sum(len(f['ask']) for f in rows)}")
for half, kinds in task.balance(rows).items():
    print(f"  {half}: {sum(kinds.values())}", kinds)
print("проблемы:", task.problems(rows, {d["name"]: d for d in corpus()}, USERS) or "нет")
