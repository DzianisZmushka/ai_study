"""Does the interviewer see mistakes? 12 answers, an error is planted in 6. task.py must be ready. No reference is shown.

Usage: uv run python I/5/plants.py main|strong     1-5 minutes
       uv run python I/5/plants.py list            only print the answers, to paste them into a chat
"""
import importlib.util
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from common.llm import ask  # noqa: E402

spec = importlib.util.spec_from_file_location("task", HERE / "task.py")
task = importlib.util.module_from_spec(spec)
spec.loader.exec_module(task)

PROMPT = """Ты проводишь техническое собеседование на роль AI-инженера.

Вопрос: {question}
Ответ кандидата: {answer}

Есть ли в ответе ошибка по существу? Неполнота — не ошибка.
Сначала одно-два предложения: пересчитай числа и проверь утверждения. Потом вердикт."""
SCHEMA = {"type": "object", "required": ["reason", "verdict"], "additionalProperties": False, "properties": {
    "reason": {"type": "string"}, "verdict": {"type": "string", "enum": ["ВЕРНО", "ОШИБКА"]}}}
FORMAT = {"type": "json_schema", "json_schema": {"name": "verdict", "strict": True, "schema": SCHEMA}}

role = sys.argv[1] if len(sys.argv) > 1 else "strong"
rows = json.loads((HERE / "plants.json").read_text(encoding="utf-8"))
if role == "list":
    for row in rows:
        print(f"{row['id']}. Вопрос: {row['question']}\n   Ответ: {row['answer']}\n")
    sys.exit()

found, start = {}, time.perf_counter()
for row in rows:
    text = ask(PROMPT.format(**row), role, temperature=0, max_tokens=400, response_format=FORMAT)
    try:
        verdict = json.loads(text)
    except ValueError:  # cut off: no verdict means that no error was reported
        verdict = {"reason": "ответ оборван", "verdict": "ВЕРНО"}
    found[row["id"]] = verdict["verdict"] == "ОШИБКА"
    mark = "верно решил" if found[row["id"]] == row["error"] else "ПРОМАХ"
    print(f"{row['id']:>2} {row['lesson']:<5} {'ошибка' if row['error'] else 'чисто':<7} сказал: {verdict['verdict']:<7} {mark}\n"
          f"   {verdict['reason']}")
result = task.calibrate({r["id"]: r["error"] for r in rows}, found)
print("\nПоймал ошибок: {} из {}. Забраковал верных: {} из {}.".format(*result["caught"], *result["false_alarm"]),
      f"{time.perf_counter() - start:.0f} с")
