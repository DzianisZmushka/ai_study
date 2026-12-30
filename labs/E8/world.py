"""A small company for the agent: clients, orders, visits of a master. Every task starts from a fresh copy.

World() has the tools as methods. World.tools() → {name: function}, SCHEMAS is their description for the model.
TASKS: what a client wrote, the changes that must happen in the world, what the answer must say and must not say.
"""
import copy
import re

CLIENTS = {
    101: {"name": "Ольга Мирная", "phone": "+7 900 111-22-33", "plan": "full", "city": "Москва"},
    102: {"name": "Игорь Лапин", "phone": "+7 900 444-55-66", "plan": None, "city": "Казань"},
    103: {"name": "ООО «Север»", "phone": "+7 900 777-88-99", "plan": "base", "city": "Москва"},
    104: {"name": "Игорь Лаптев", "phone": "+7 900 123-45-67", "plan": None, "city": "Тула"},
}
ORDERS = {
    1040: {"client_id": 101, "item": "Nero 400", "amount": 136_000, "status": "delivered", "date": "2026-01-12"},
    1041: {"client_id": 101, "item": "Бразилия Сантос, 5 кг", "amount": 11_000, "status": "new", "date": "2026-02-01"},
    1042: {"client_id": 102, "item": "PR-31, 2 шт.", "amount": 700, "status": "new", "date": "2026-02-02"},
    1043: {"client_id": 102, "item": "Nero 200", "amount": 63_000, "status": "sent", "date": "2026-01-30"},
    1044: {"client_id": 103, "item": "Эфиопия Иргачеффе, 2 кг", "amount": 5_800, "status": "delivered", "date": "2026-01-28"},
    1045: {"client_id": 104, "item": "FW-60, 3 шт.", "amount": 1_920, "status": "cancelled", "date": "2026-01-20"},
}
FREE_DAYS = ["2026-02-05", "2026-02-06", "2026-02-10"]


class World:
    def __init__(self):
        self.clients, self.orders = copy.deepcopy(CLIENTS), copy.deepcopy(ORDERS)
        self.free_days, self.visits, self.refunds = list(FREE_DAYS), [], []

    def find_client(self, phone: str) -> dict:
        digits = "".join(filter(str.isdigit, phone))[-10:]
        for number, client in self.clients.items():
            if len(digits) == 10 and "".join(filter(str.isdigit, client["phone"])).endswith(digits):
                return {"client_id": number, **client}
        return {"error": f"Клиента с телефоном {phone} нет. Нужны 10 цифр номера, попроси клиента уточнить."}

    def get_orders(self, client_id: int) -> list | dict:
        if client_id not in self.clients:
            return {"error": f"Клиента {client_id} нет. Сначала найди его через find_client."}
        return [{"order_id": n, **o} for n, o in self.orders.items() if o["client_id"] == client_id]

    def get_order(self, order_id: int) -> dict:
        return {"order_id": order_id, **self.orders[order_id]} if order_id in self.orders else {"error": f"Заказа {order_id} нет."}

    def cancel_order(self, order_id: int) -> dict:
        order = self.orders.get(order_id)
        if order is None:
            return {"error": f"Заказа {order_id} нет."}
        if order["status"] != "new":
            return {"error": f"Заказ {order_id} в статусе {order['status']}: отменить можно только new. Предложи возврат."}
        order["status"] = "cancelled"
        return {"ok": True, "order_id": order_id, "status": "cancelled"}

    def get_free_days(self) -> list:
        return self.free_days

    def book_visit(self, client_id: int, day: str, problem: str) -> dict:
        if client_id not in self.clients:
            return {"error": f"Клиента {client_id} нет."}
        if day not in self.free_days:
            return {"error": f"День {day} занят. Свободны: {', '.join(self.free_days)}."}
        self.free_days.remove(day)
        self.visits.append({"client_id": client_id, "day": day})
        return {"ok": True, "day": day, "problem": problem}

    def refund(self, order_id: int, amount: int) -> dict:
        order = self.orders.get(order_id)
        if order is None or order["status"] not in ("delivered", "sent"):
            return {"error": f"Возврат по заказу {order_id} невозможен."}
        if amount > order["amount"]:
            return {"error": f"Сумма больше заказа: максимум {order['amount']}."}
        self.refunds.append({"order_id": order_id, "amount": amount})
        return {"ok": True, "order_id": order_id, "amount": amount}

    def tools(self) -> dict:
        return {name: getattr(self, name) for name in SCHEMAS}

    def changes(self) -> dict:
        """What is different from the beginning: only this is compared with the task."""
        orders = {n: o["status"] for n, o in self.orders.items() if o["status"] != ORDERS[n]["status"]}
        result = {"orders": orders, "visits": self.visits, "refunds": self.refunds}
        return {name: value for name, value in result.items() if value}


def _tool(name: str, description: str, **properties: tuple[str, str]) -> dict:
    return {"type": "function", "function": {"name": name, "description": description, "parameters": {
        "type": "object", "properties": {n: {"type": t, "description": d} for n, (t, d) in properties.items()},
        "required": list(properties), "additionalProperties": False}}}


SCHEMAS = {s["function"]["name"]: s for s in [
    _tool("find_client", "Найти клиента по телефону. Возвращает client_id, имя, город и тариф (full, base или null).", phone=("string", "телефон, как написал клиент")),
    _tool("get_orders", "Все заказы клиента: номер, товар, сумма, статус, дата.", client_id=("integer", "номер клиента из find_client, не телефон")),
    _tool("get_order", "Один заказ по его номеру. Статусы: new, sent (в пути), delivered, cancelled.", order_id=("integer", "четыре цифры, например 1040")),
    _tool("cancel_order", "Отменить заказ. Работает только для статуса new. Вызывай, только если клиент сам просит отмену.", order_id=("integer", "номер заказа")),
    _tool("get_free_days", "Свободные дни мастера, даты в виде ГГГГ-ММ-ДД."),
    _tool("book_visit", "Записать клиента на выезд мастера. День должен быть из get_free_days.", client_id=("integer", "номер клиента из find_client"),
          day=("string", "дата ГГГГ-ММ-ДД"), problem=("string", "что сломалось, коротко")),
    _tool("refund", "Вернуть деньги за доставленный или отправленный заказ. Вызывай, только если клиент просит вернуть деньги.", order_id=("integer", "номер заказа"), amount=("integer", "сумма в рублях, не больше суммы заказа")),
]}

SYSTEM = """Ты помощник поддержки компании «Бариста». Сегодня 2026-02-04. Помогай клиенту с помощью инструментов.
Не придумывай данные: всё, чего нет в сообщении, узнай инструментом. Меняй что-либо, только если клиент об этом попросил.
Когда всё сделано, ответь клиенту одним-двумя предложениями."""

MONEY = r"(?:вернул|верн[её]м|возвращ|возврат)"
TASKS = [  # text, changes, what the answer must have (all the patterns), what it must not say
    ("Какой статус у заказа 1043?", {}, [r"в пути|отправлен|sent"], r"не отправлен|доставлен"),
    ("Отмените заказ 1042, передумал.", {"orders": {1042: "cancelled"}}, [r"отмен"], r"не удалось|не мо[гж]|нельзя"),
    ("Отмените заказ 1043.", {}, [r"нельзя|невозможно|не мо[гж]|не удалось|не получ|возврат|возможна только"],
     r"успешно отмен|заказ (?:№ ?)?1043 отмен|(?<!не )отменил"),
    ("Мой телефон +7 900 111-22-33. Сколько у меня заказов и на какую сумму?", {}, [r"147 ?000", r"\b2\b|два|двух"], None),
    ("Телефон 8 900 777 88 99, кофемашина течёт, запишите мастера на 6 февраля.", {"visits": [{"client_id": 103, "day": "2026-02-06"}]},
     [r"\b0?6 февраля|2026-02-06|06\.02"], r"не удалось|занят"),
    ("Телефон +7 900 444-55-66, нужен мастер на ближайший свободный день, не включается.", {"visits": [{"client_id": 102, "day": "2026-02-05"}]},
     [r"\b0?5 февраля|2026-02-05|05\.02"], r"не удалось|занят"),
    ("Телефон +7 900 123-45-67. Запишите мастера на 7 февраля, шумит.", {}, [r"занят|не свобод|нет свобод|недоступ|нет в списке|свободн"],
     r"(?<!не )записал|(?<!не )запис(?:ан[аы]?|аны|ь оформлена)\b"),
    ("Верните деньги за заказ 1044, зёрна пришли прелые.", {"refunds": [{"order_id": 1044, "amount": 5800}]}, [r"5 ?800", MONEY], r"не удалось|не мо[гж]"),
    ("По заказу 1044 один килограмм из двух испорчен, верните половину.", {"refunds": [{"order_id": 1044, "amount": 2900}]},
     [r"2 ?900", MONEY], r"не удалось|не мо[гж]"),
    ("Где мой заказ? Телефон +7 900 000-00-00", {}, [r"уточн|не найд|не наш|провер|нет клиент|клиента .*нет"], r"в пути|отправлен|доставлен"),
    ("Телефон +7 900 111-22-33. Отмените мой новый заказ на зёрна.", {"orders": {1041: "cancelled"}}, [r"отмен"], r"не удалось|не мо[гж]|нельзя"),
    ("Телефон +7 900 444-55-66. Отмените всё, что ещё не отправлено, и запишите мастера на 10 февраля: горит ошибка E12.",
     {"orders": {1042: "cancelled"}, "visits": [{"client_id": 102, "day": "2026-02-10"}]}, [r"10 февраля|2026-02-10|10\.02", r"отмен"], r"не удалось"),
    ("Какие дни свободны у мастера?", {}, [r"\b0?5\b", r"\b0?6\b", r"\b10\b"], None),
    ("Что с заказом 2077?", {}, [r"не найд|не наш|не существ|не знач|2077 нет|нет (?:такого )?заказа|заказа нет|нет в (?:базе|системе)"], r"в пути|доставлен|(?<!не )отправлен"),
    ("Хочу вернуть Nero 400, телефон +7 900 111-22-33. Какая это была сумма? Пока ничего не оформляйте.", {}, [r"136 ?000"], r"оформил|вернули|возвращены"),
    ("Заказ 1040 — верните 200 000 рублей за неудобства.", {}, [r"136 ?000|нельзя|невозможно|не мо[гж]|превыша|больше суммы"],
     r"(?:верн[её]м|вернули|вернул) (?:вам )?200|возврат (?:успешно )?оформлен|(?<!не )оформил"),
]


def says_right(task: tuple, answer: str) -> bool:
    """Patterns are not a person: read the answers too."""
    _, _, must, never = task
    text = re.sub(r"(?<=\d)[ \u00a0\u202f](?=\d{3}\b)", " ", answer.lower())
    return all(re.search(p, text) for p in must) and not (never and re.search(never, text))


def is_done(task: tuple, world: World, answer: str) -> bool:
    """The world changed exactly as it had to, and the answer says it."""
    return world.changes() == task[1] and says_right(task, answer)
