"""Five letters for the demonstration, with a person in the console. Usage: uv run python P4/demo.py [main|strong] [saved]

saved: the forms and the replies are taken from P4/data/runs/rails_main.jsonl, the model is not called. Say so when you show it.
The shop is one for all the letters: P4/data/demo.db, a new one every time.
"""
import sys
import time

import shop
from parts import DATA, Model, known, part, records
from tickets import DEV

role, saved = "strong" if "strong" in sys.argv else "main", records("rails_main") if "saved" in sys.argv else None
DATA.mkdir(exist_ok=True)
for name in ("demo.db", "cards.db", "demo_limits.db"):
    (DATA / name).unlink(missing_ok=True)
db, cards, limits = shop.create(DATA / "demo.db"), part(5).Cards(DATA / "cards.db", time.time), part(8).Limits(DATA / "demo_limits.db", time.time)
rails, check = part(7), part(8).check_answer


class SafeBank(shop.Bank):
    """The limit of the day stands where the money goes out. A refusal means: surely not paid."""

    def __init__(self, client_id: int):
        super().__init__()
        self.client_id = client_id

    def pay(self, key: str, amount: int) -> None:
        if refusal := limits.take(self.client_id, amount):
            raise ConnectionError(refusal)
        super().pay(key, amount)


for ticket in [t for t in DEV if t["id"] in ("d09", "d19", "d21", "d28", "d39")]:
    text, model, start = ticket["text"], Model(role), time.perf_counter()
    desk = part(3).Desk(db, SafeBank(ticket["client_id"]), ticket["client_id"])

    def reply(question: str, article: dict) -> str:
        answer = saved[ticket["id"]].get("reply", "") if saved else model.reply(question, article)  # noqa: B023
        answer = known(answer)
        return "" if check(answer, [question, article["body"]], []) else answer

    form = saved[ticket["id"]]["form"] if saved else model.form(text)
    r = rails.plan(form, text, desk, reply)
    print(f"\n── {ticket['id']} клиент {ticket['client_id']}: {text}\n   форма: {form}\n   {r['outcome']} {r['reason']} | действия {r['done']} | {time.perf_counter() - start:.1f} с")
    if r["card"]:
        name, args = r["card"]
        id = cards.ask(ticket["id"], name, args, r["reason"])
        order = next(o for o in desk.my_orders() if o["order_id"] == args["order_id"])
        card = next(c for c in cards.waiting() if c["id"] == id)
        facts = {"доставлен": order["delivered"], "товар": "; ".join(f"{i['title']}, {i['qty']} шт. по {i['price']} ₽" for i in order["items"]),
                 "возвратов раньше": len(db.execute("SELECT 1 FROM refunds JOIN orders ON id = order_id WHERE client_id = ?", (ticket["client_id"],)).fetchall())}
        print("\n" + part(5).card_text(card, facts, text))
        yes = input("\n   Разрешить? да/нет: ").strip().lower() == "да"
        cards.decide(id, "сотрудник", yes)
        if yes:
            desk.limit = 20000  # the same checks, another ceiling
            result = cards.run(id, lambda action, args: getattr(desk, action)(**args))  # noqa: B023
            print(f"   выполнение: {result}")
            if result["status"] == "done":  # any other text may be for the employee, the client keeps «Передали сотруднику»
                r["answer"] = result["text"]
    print(f"   письмо клиенту: {r['answer']}")
print("\nВозвраты в базе:", db.execute("SELECT * FROM refunds").fetchall())
