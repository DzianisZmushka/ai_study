"""Compare models on 12 tickets. Usage: uv run python E1/7/bench.py small main main_q4 strong"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common.llm import ask, resolve_model  # noqa: E402

RULES = ("Ты сортируешь обращения интернет-магазина. Ответь ровно одним словом: доставка, оплата или возврат. "
         "Доставка — где заказ, адрес, курьер. Оплата — деньги, счета, карты, промокоды. Возврат — клиент отдаёт товар назад.")
tickets = json.loads(Path(__file__).with_name("tickets.json").read_text(encoding="utf-8"))


def answer(ticket: str, model: str) -> str:
    messages = [{"role": "system", "content": RULES}, {"role": "user", "content": ticket}]
    return ask(messages, model, temperature=0, max_tokens=10).strip(" .\n").lower()


for role in sys.argv[1:] or ["small", "main"]:
    ask("Привет", role, max_tokens=1)  # load the model, so that loading is not measured
    started = time.perf_counter()
    wrong = [(t["text"], got) for t in tickets if (got := answer(t["text"], role)) != t["label"]]
    seconds = (time.perf_counter() - started) / len(tickets)
    print(f"{resolve_model(role):<20} точность {1 - len(wrong) / len(tickets):.0%}  {seconds:.2f} с на обращение")
    for text, got in wrong:
        print(f"    ошибка: {got!r:<12} {text}")
