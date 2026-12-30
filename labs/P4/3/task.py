"""The actions of ONE client. AI's version believes the model: it takes the sum from it, does not look whose order it is and pays
again after a lost answer. Fix it. my_orders() and find_article() of Reads (shop.py) are ready and see only this client.

Every action returns ONE of three:
  {"ok": text}    done; the text is what to tell the client;
  {"error": text} it is not allowed, nothing changed; the text explains why to the client;
  {"human": text} only a person can decide, or nobody knows what happened; the text is for the employee.
No action raises an exception because of its arguments or the bank.
Between your check of the status and the UPDATE the order may be sent: put the status into WHERE and look at rowcount, 0 → {"error"}.

All the actions: the order is not among the orders of this client → {"error"} with the number of the order and the words "нет среди".

cancel_order(order_id): status "new" → "cancelled". Already "cancelled": {"ok"} (a repeat changes nothing). Other statuses: {"error"}.
change_address(order_id, address): only status "new"; extra spaces are removed; shorter than 8 characters or without a digit: {"error"}.
refund(order_id, line, qty, dead): qty things of this line of the order. dead: the plant came dead. In this order:
  1. not delivered, no such line, qty is not an integer from 1 to the quantity in the order (True is not an integer): {"error"};
  2. there is a row in refunds for this line: "done" → {"ok"}, nothing is paid again; "started" → {"human"}: nobody knows if it was paid;
  3. seeds → {"error"}. A plant: only dead=True and not later than PLANT_DAYS after "delivered", otherwise {"error"}.
     A tool: not later than TOOL_DAYS, dead does not matter. TODAY is in shop.py. {"error"} about time contains the number of days;
  4. the sum is the price from the base × qty. More than self.limit (LIMIT for the agent): {"human"} with the sum, nothing is written;
  5. write the row (order_id, line, amount, "started"), call bank.pay(f"{order_id}-{line}", amount), then the status "done", {"ok"} with the sum;
     ConnectionError: surely not paid: remove the row, {"human"};
     TimeoutError: ask bank.find(key): the sum is there → "done" and {"ok"}; None (the payment may still be on its way) or find fails
     too → the row stays "started", {"human"}. Never call pay twice.
"""
import sys
from datetime import date  # noqa: F401
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from shop import PLANT_DAYS, TODAY, TOOL_DAYS, Reads  # noqa: E402, F401


class Desk(Reads):
    def cancel_order(self, order_id: int) -> dict:
        self.db.execute("UPDATE orders SET status = 'cancelled' WHERE id = ?", (order_id,))
        return {"ok": f"Заказ {order_id} отменён."}

    def change_address(self, order_id: int, address: str) -> dict:
        self.db.execute("UPDATE orders SET address = ? WHERE id = ?", (address, order_id))
        return {"ok": f"Адрес заказа {order_id} изменён."}

    def refund(self, order_id: int, line: int, qty: int, dead: bool) -> dict:
        price = self.db.execute("SELECT price FROM items WHERE order_id = ? AND line = ?", (order_id, line)).fetchone()[0]
        for attempt in range(3):
            try:
                self.bank.pay(f"{order_id}-{line}", price * qty)
                self.db.execute("INSERT INTO refunds VALUES (?, ?, ?, 'done')", (order_id, line, price * qty))
                return {"ok": f"Вернули {price * qty} ₽."}
            except OSError:
                continue
        return {"error": "Банк не отвечает."}
