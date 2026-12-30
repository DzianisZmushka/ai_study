"""The model writes a plan for four long requests, your check_plan of E8.4 reads it before anything is done.

Usage: uv run python E8/4/plan.py [main|strong]      1-3 minutes for main
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from agent import SCHEMAS, load  # noqa: E402

from common.llm import ask  # noqa: E402

role = "strong" if "strong" in sys.argv else "main"
REQUESTS = ["Телефон +7 900 444-55-66. Отмените всё, что ещё не отправлено, и запишите мастера на 10 февраля: горит ошибка E12.",
            "Телефон 8 900 777 88 99. Верните 2900 рублей за заказ 1044 и запишите мастера на ближайший свободный день, течёт.",
            "Сравните суммы заказов клиентов +7 900 111-22-33 и +7 900 123-45-67.",
            "Телефон +7 900 111-22-33. Если заказ 1041 ещё не отправлен, отмените его."]
STEP = {"type": "object", "additionalProperties": False, "required": ["id", "tool", "args", "needs"], "properties": {
    "id": {"type": "string"}, "tool": {"type": "string"}, "args": {"type": "object"}, "needs": {"type": "array", "items": {"type": "string"}}}}
SCHEMA = {"type": "object", "additionalProperties": False, "required": ["steps"], "properties": {"steps": {"type": "array", "items": STEP}}}
TOOLS = "\n".join(f"- {n}({', '.join(s['function']['parameters']['properties'])}): {s['function']['description']}" for n, s in SCHEMAS.items())
PROMPT = f"""Составь план: какие инструменты вызвать, чтобы выполнить просьбу клиента. Сам ничего не выполняй.
Инструменты:
{TOOLS}
Шаг: id — короткое имя, tool — инструмент, args — аргументы, needs — id шагов, которые должны закончиться раньше.
Если значение даст другой шаг, пиши "$id" (весь результат) или "$id.client_id" (поле) и добавь этот шаг в needs."""

task = load(4)
for request in REQUESTS:
    text = ask([{"role": "system", "content": PROMPT}, {"role": "user", "content": request}], role, temperature=0, max_tokens=900,
               response_format={"type": "json_schema", "json_schema": {"name": "plan", "schema": SCHEMA}})
    print(f"\n{request}")
    try:
        steps = json.loads(text)["steps"]
    except ValueError:
        print(f"  план не дописан: {text[-150:]!r}")
        continue
    for step in steps:
        print(f"  {step['id']}: {step['tool']}({json.dumps(step['args'], ensure_ascii=False)}) после {step['needs']}")
    problems = task.check_plan(steps, list(SCHEMAS))
    print(f"  проблемы: {problems}" if problems else f"  волны: {task.waves(steps)}", flush=True)
