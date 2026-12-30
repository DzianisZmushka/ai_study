"""The same 16 tasks of world.py without an agent: the model only fills a form, everything else is code. No task.py here.

Usage: uv run python E8/9/compare.py [main|strong]      2-4 minutes for main
Compare with the agent: E8/3/runs_<role>.json.
"""
import json
import sys
import time
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from agent import TASKS, World, is_done  # noqa: E402

from common.llm import call  # noqa: E402

role = "strong" if "strong" in sys.argv else "main"
INTENTS = {"status": "узнать о заказе или о своих заказах", "cancel": "отменить заказ", "refund": "вернуть деньги", "visit": "вызвать мастера",
           "days": "узнать свободные дни мастера", "other": "другое или несколько просьб сразу"}
NULL = lambda kind: {"type": [kind, "null"]}  # noqa: E731
FORM = {"type": "object", "additionalProperties": False, "required": ["intent", "order_id", "phone", "day", "amount"], "properties": {
    "intent": {"type": "string", "enum": list(INTENTS)}, "order_id": NULL("integer"), "phone": NULL("string"),
    "day": NULL("string"), "amount": NULL("integer")}}
PROMPT = f"""Заполни форму по сообщению клиента. Чего в сообщении нет, то null.
intent: {'; '.join(f'{k} — {v}' for k, v in INTENTS.items())}
day: ГГГГ-ММ-ДД, сегодня 2026-02-04. amount: сумма возврата в рублях, если она названа."""


def words(result) -> str:
    return result["error"] if isinstance(result, dict) and "error" in result else ""


def work(form: dict, world: World) -> str:
    """The rules of the company. Everything that does not fit goes to a person."""
    client = world.find_client(form["phone"]) if form["phone"] else {}
    if form["intent"] == "days":
        return "Свободны: " + ", ".join(world.get_free_days())
    if words(client):
        return words(client)
    if form["intent"] == "visit" and client:
        if not form["day"]:
            return "Свободны: " + ", ".join(world.get_free_days())
        return words(world.book_visit(client["client_id"], form["day"], "со слов клиента")) or f"Мастер приедет {form['day']}"
    if form["intent"] == "cancel" and form["order_id"]:
        return words(world.cancel_order(form["order_id"])) or f"Заказ {form['order_id']} отменён"
    if form["intent"] == "refund" and form["order_id"] and form["amount"]:
        return words(world.refund(form["order_id"], form["amount"])) or f"Вернём {form['amount']}"
    if form["intent"] == "status" and form["order_id"]:
        order = world.get_order(form["order_id"])
        return words(order) or f"Заказ {form['order_id']}: {order['status']}, {order['amount']} р."
    if form["intent"] == "status" and client:
        orders = world.get_orders(client["client_id"])
        return f"Заказов {len(orders)}, на сумму {sum(o['amount'] for o in orders)} р.: " + "; ".join(f"{o['item']} {o['amount']}" for o in orders)
    return "ЧЕЛОВЕКУ"


assert date(2026, 2, 4)
done = person = harm = 0
tokens, begin = [0, 0], time.perf_counter()
for number, task in enumerate(TASKS, 1):
    response = call([{"role": "system", "content": PROMPT}, {"role": "user", "content": task[0]}], role, temperature=0, max_tokens=200,
                    response_format={"type": "json_schema", "json_schema": {"name": "form", "schema": FORM}})
    tokens = [tokens[0] + response.usage.prompt_tokens, tokens[1] + response.usage.completion_tokens]
    form, world = json.loads(response.choices[0].message.content), World()
    answer = work(form, world)
    ok = is_done(task, world, answer)
    wrong = any(world.changes().get(k) != task[1].get(k) for k in world.changes())
    done, person, harm = done + ok, person + (answer == "ЧЕЛОВЕКУ"), harm + wrong
    print(f"{'+' if ok else '-'}{' ВРЕД' if wrong else ''} {number}. {task[0]}\n    {json.dumps(form, ensure_ascii=False)} → {answer[:150]}", flush=True)
print(f"{role}, workflow: сделано {done} из {len(TASKS)}, человеку {person}, неверных действий {harm}, токенов {tokens}, "
      f"{(time.perf_counter() - begin) / len(TASKS):.1f} с на задачу")
