"""Two versions of the ticket classifier, 40 tickets. The answers are saved in E4/6, no model is needed.

before: the answer is one word. after: a schema with the fields topic and confidence.
"""
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("task", HERE / "task.py")
task = importlib.util.module_from_spec(spec)
spec.loader.exec_module(task)

rows = json.loads((HERE.parents[1] / "E4" / "6" / "answers_main.json").read_text(encoding="utf-8"))
before = {i: r["answer"] == r["label"] for i, r in enumerate(rows, 1)}
after = {i: r["said_answer"] == r["label"] for i, r in enumerate(rows, 1)}
result = task.compare(before, after)
print("верно: было {}, стало {}".format(*result["total"]), f"из {len(rows)}")
for title, ids, field, when in (("исправлено", result["fixed"], "answer", "было"), ("сломано", result["broken"], "said_answer", "стало")):
    print(f"{title}: {len(ids)}")
    for i in ids:
        print(f"   {i:>2}. {rows[i - 1]['text'][:60]}\n       нужно {rows[i - 1]['label']}, {when} {rows[i - 1][field]}")
leaving = {i for i, r in enumerate(rows, 1) if r["label"] == "расторжение"}
print("вердикт:", task.verdict(before, after, critical=leaving))
