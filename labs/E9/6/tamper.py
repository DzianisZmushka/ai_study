"""An evening of an agent in the journal, and four ways to hide a refund. Your solution is used.

Usage: uv run python E9/6/tamper.py      a second, no model
"""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from shop import load  # noqa: E402

task, key, times = load(6), b"kept outside of the journal", iter(range(1_770_200_000, 1_770_200_900, 60))
path = Path(tempfile.mkdtemp()) / "audit.jsonl"
audit = task.Audit(path, key, lambda: next(times))
for event in [
    {"trace": "a41", "who": "agent", "tool": "get_order", "order_id": 1044, "decision": "allow", "outcome": "ok", "client_id": 103},
    {"trace": "a41", "who": "agent", "tool": "refund", "order_id": 1044, "amount": 5800, "decision": "ask", "client_id": 103, "comment": "Звоните Белову, +7 900 777-88-99"},
    {"trace": "a41", "who": "anna", "tool": "refund", "order_id": 1044, "amount": 5800, "decision": "approved", "client_id": 103},
    {"trace": "a41", "who": "agent", "tool": "refund", "order_id": 1044, "amount": 5800, "outcome": "ok", "approved_by": "anna", "client_id": 103},
    {"trace": "b07", "who": "agent", "tool": "cancel_order", "order_id": 1042, "decision": "deny", "client_id": 102},
]:
    audit.write(event)
text, head = path.read_text(encoding="utf-8"), audit.head()
lines = text.splitlines()
print(json.dumps(json.loads(lines[1]), ensure_ascii=False, indent=1))
print("журнал целый:", task.verify(path, key, head))
for title, changed in (("сумма 5800 → 580 в строке 2", [lines[0], lines[1].replace("5800", "580"), *lines[2:]]), ("строка 3 удалена", lines[:2] + lines[3:]),
                       ("строки 2 и 3 переставлены", [lines[0], lines[2], lines[1], *lines[3:]]), ("хвост отрезан с строки 4", lines[:3])):
    path.write_text("\n".join(changed) + "\n", encoding="utf-8")
    print(f"{title}: цепочка → {task.verify(path, key)}, цепочка и последний хеш → {task.verify(path, key, head)}")
