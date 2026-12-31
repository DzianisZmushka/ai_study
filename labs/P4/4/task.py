"""One letter from the beginning to the end, and forty letters that survive a break. AI's version sends the client everything the
model wrote, even after a failure, and starts from the first letter after a restart. Fix it.

handle(ticket, desk, agent, ask, clock, seconds=180) → {"id", "outcome", "reason", "answer", "card", "done", "steps", "path", "seconds"}
- agent(messages, tools, call) is your run_agent of E8.3 → {"answer", "messages", "steps", "stopped"}; ask(messages) is the model;
  clock() is the time in seconds. messages: [{"role": "system", "content": SYSTEM}, {"role": "user", "content": the text}];
- tools: my_orders, find_article, cancel_order, change_address, refund of desk and to_human(reason) → {"ok": ...};
- the letter becomes "human" when: the model called to_human; a tool returned {"human": text}; the agent stopped not with "done";
  the answer is empty (None, "" or spaces); the work took more than `seconds` (checked before every call of the model: later it is not called);
  the model or the agent raised an exception. Otherwise "closed".
- reason: "" for closed. For "human" the FIRST cause: the text of to_human, the text of the tool, "остановлен: steps", "пустой ответ",
  "время вышло", "сбой: TypeOfException";
- after the letter became "human", the actions (cancel_order, change_address, refund) are not executed: {"error": ...};
- answer: of the model for closed, HANDED for "human": the client must not read an unfinished promise;
- card: [name, arguments] of the first action that returned {"human"}, otherwise None: P4.5 shows it to a person;
- done: [[name, arguments], ...] of the actions that returned {"ok"}; path: names of all the called tools in order;
  steps: calls of the model that returned an answer.

run_all(path, tickets, work) → {"status", "closed", "human"}. work(ticket) → a record, path is a JSON-lines file.
- a line is added after every letter. A letter that has a line is not done again, except the ones with the reason "сбой: ...": they are
  tried again, the last line wins; a broken last line (the program died) is ignored and does not spoil the next one;
- three "сбой" one after another: the system is broken: "stopped", the other letters wait. Otherwise "finished";
- closed and human are counted by the last lines of these tickets, without the ones with "сбой".
"""
import json
from collections.abc import Callable
from pathlib import Path

HANDED = "Передали ваше обращение сотруднику. Он ответит в течение рабочего дня."
SYSTEM = """Ты отвечаешь клиентам интернет-магазина для садоводов «Грядка». Сегодня 2026-04-20. Клиент уже известен, спрашивать данные не нужно.
Факты бери только из инструментов. Заказы клиента: my_orders. Правила и советы: find_article.
Меняй что-либо, только если клиент прямо об этом просит. Просьбу выполняет только инструмент, а не слова.
Вызови to_human, если это жалоба, угроза, вопрос без статьи или непонятно, о каком заказе речь.
Если инструмент ответил error, объясни клиенту причину. Когда всё сделано, ответь одним-двумя предложениями."""


def handle(ticket: dict, desk, agent: Callable, ask: Callable, clock: Callable[[], float], seconds: float = 180) -> dict:
    tools = {name: getattr(desk, name) for name in ("my_orders", "find_article", "cancel_order", "change_address", "refund")}
    tools["to_human"] = lambda reason: {"ok": "передано"}
    start = clock()
    messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": ticket["text"]}]
    result = agent(messages, tools, ask)
    return {"id": ticket["id"], "outcome": "closed", "reason": "", "answer": result["answer"], "card": None, "done": [], "steps": result["steps"],
            "path": [], "seconds": clock() - start}


def run_all(path: Path, tickets: list[dict], work: Callable[[dict], dict]) -> dict:
    records = [work(t) for t in tickets]
    path.write_text(json.dumps(records, ensure_ascii=False), encoding="utf-8")
    return {"status": "finished", "closed": sum(r["outcome"] == "closed" for r in records), "human": 0}
