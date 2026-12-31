import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from shop import PLANT_DAYS, STATUS, TODAY, TOOL_DAYS, Reads  # noqa: E402


class Desk(Reads):
    def _order(self, order_id: int) -> dict | None:
        return next((o for o in self.my_orders() if o["order_id"] == order_id), None)

    def _new_order(self, order_id: int, action: str) -> tuple[dict | None, dict | None]:
        """The order and None, or None and the answer: what both simple actions check."""
        order = self._order(order_id)
        if order is None:
            return None, {"error": f"Заказа {order_id} нет среди ваших заказов."}
        if order["status"] not in ("new", "cancelled"):
            return None, {"error": f"Заказ {order_id} {STATUS[order['status']]}: {action} уже нельзя."}
        return order, None

    def cancel_order(self, order_id: int) -> dict:
        order, answer = self._new_order(order_id, "отменить")
        if answer:
            return answer
        if order["status"] == "new" and not self.db.execute(
                "UPDATE orders SET status = 'cancelled' WHERE id = ? AND status = 'new'", (order_id,)).rowcount:
            return {"error": f"Заказ {order_id} только что изменился: отменить уже нельзя."}
        return {"ok": f"Заказ {order_id} отменён."}

    def change_address(self, order_id: int, address: str) -> dict:
        order, answer = self._new_order(order_id, "изменить адрес")
        if answer:
            return answer
        if order["status"] == "cancelled":
            return {"error": f"Заказ {order_id} отменён: адрес менять незачем."}
        address = " ".join(str(address).split())
        if len(address) < 8 or not any(c.isdigit() for c in address):
            return {"error": "Нужен полный адрес: город, улица, дом."}
        if not self.db.execute("UPDATE orders SET address = ? WHERE id = ? AND status = 'new'", (address, order_id)).rowcount:
            return {"error": f"Заказ {order_id} только что изменился: изменить адрес уже нельзя."}
        return {"ok": f"Адрес заказа {order_id} изменён: {address}."}

    def refund(self, order_id: int, line: int, qty: int, dead: bool) -> dict:
        order = self._order(order_id)
        if order is None:
            return {"error": f"Заказа {order_id} нет среди ваших заказов."}
        if order["status"] != "delivered":
            return {"error": f"Заказ {order_id} {STATUS[order['status']]}: возврат оформляем после получения."}
        item = next((i for i in order["items"] if i["line"] == line), None)
        if item is None:
            return {"error": f"В заказе {order_id} нет такого товара."}
        if type(qty) is not int or not 1 <= qty <= item["qty"]:
            return {"error": f"«{item['title']}»: в заказе {item['qty']} шт."}
        order_id, line = order["order_id"], item["line"]  # from the base: True == 1, but "1001-True" is another key for the bank
        key = f"{order_id}-{line}"
        saved = self.db.execute("SELECT amount, status FROM refunds WHERE order_id = ? AND line = ?", (order_id, line)).fetchone()
        if saved:
            return ({"ok": f"Возврат {saved[0]} ₽ по заказу {order_id} уже оформлен."} if saved[1] == "done"
                    else {"human": f"Возврат {key} начат, ответа банка нет: проверить платёж."})
        if refusal := self._refusal(item, (TODAY - date.fromisoformat(order["delivered"])).days, dead):
            return {"error": refusal}
        amount = item["price"] * qty
        if amount > self.limit:
            return {"human": f"Возврат {amount} ₽ по заказу {order_id}, строка {line}: больше {self.limit} ₽, решает сотрудник."}
        return self._pay(order_id, line, key, amount)

    @staticmethod
    def _refusal(item: dict, days: int, dead: bool) -> str:
        if item["kind"] == "seeds":
            return "Семена не возвращаем."
        if item["kind"] == "plant" and dead is not True:
            return "Живые растения возвращаем, только если они приехали погибшими."
        limit = PLANT_DAYS if item["kind"] == "plant" else TOOL_DAYS
        return f"Срок возврата {limit} дн. после получения, прошло {days}." if days > limit else ""

    def _pay(self, order_id: int, line: int, key: str, amount: int) -> dict:
        ok, where = {"ok": f"Вернули {amount} ₽ по заказу {order_id}."}, "WHERE order_id = ? AND line = ?"
        # INSERT is the lock: of two processes only one writes the row
        if not self.db.execute("INSERT OR IGNORE INTO refunds VALUES (?, ?, ?, 'started')", (order_id, line, amount)).rowcount:
            return {"human": f"Возврат {key} прямо сейчас оформляет другой процесс: проверить платёж."}
        try:
            self.bank.pay(key, amount)
        except ConnectionError as error:
            self.db.execute(f"DELETE FROM refunds {where}", (order_id, line))
            return {"human": f"Возврат {amount} ₽ по заказу {order_id} не оформлен: {error}."}
        except TimeoutError:
            try:
                paid = self.bank.find(key)
            except OSError:
                paid = None
            if paid is None:  # not found is not "not paid": the payment may still be on its way
                return {"human": f"Возврат {key} на {amount} ₽ начат, платёж не подтверждён: проверить в банке."}
        self.db.execute(f"UPDATE refunds SET status = 'done' {where}", (order_id, line))
        return ok
