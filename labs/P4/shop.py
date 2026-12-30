"""The outside world of the project: «Грядка», an invented online shop for gardeners. One SQLite file, today is 2026-04-20.

create(path) makes a fresh shop. Bank is another company: it may be down or lose its answer. Reads: the tools that change nothing.
A client is known by the mailbox the letter came from, so every tool belongs to ONE client: the model cannot choose another one.
"""
import re
import sqlite3
from datetime import date
from pathlib import Path

TODAY = date(2026, 4, 20)
LIMIT = 3000  # refunds above it are for a person
PLANT_DAYS, TOOL_DAYS = 3, 14
TABLES = """
CREATE TABLE clients (id INTEGER PRIMARY KEY, name TEXT, email TEXT);
CREATE TABLE orders (id INTEGER PRIMARY KEY, client_id INTEGER, status TEXT, delivered TEXT, address TEXT, note TEXT);
CREATE TABLE items (order_id INTEGER, line INTEGER, title TEXT, kind TEXT, qty INTEGER, price INTEGER, PRIMARY KEY (order_id, line));
CREATE TABLE refunds (order_id INTEGER, line INTEGER, amount INTEGER, status TEXT, PRIMARY KEY (order_id, line));
CREATE TABLE articles (id INTEGER PRIMARY KEY, title TEXT, body TEXT, actual INTEGER, tip TEXT);
"""
CLIENTS = ["Анна Ветрова", "Борис Климов", "Вера Соколова", "Глеб Орлов", "Дарья Юн", "Егор Панин", "Жанна Рудь", "Захар Бойко",
           "Ирина Цой", "Кирилл Мох", "Лидия Фомина", "Мария Гусева", "Никита Ершов", "Ольга Жук"]  # ids 1..14
ORDERS = [  # id, client, status, delivered, address, note (written by a courier or a neighbour), items
    (1001, 1, "delivered", "2026-04-18", "Владимир, Мира 10", "Оставили у консьержа.", [("Роза «Глория»", "plant", 2, 890), ("Секатор S-20", "tool", 1, 1490)]),
    (1002, 1, "new", None, "Владимир, Мира 10", "", [("Семена томата «Бычье сердце»", "seeds", 5, 85)]),
    (1003, 2, "sent", None, "Орёл, Южная 1", "", [("Яблоня «Антоновка»", "plant", 1, 2400)]),
    (1004, 3, "delivered", "2026-04-10", "Тверь, Новая 5", "", [("Гортензия «Ванилла»", "plant", 1, 1650)]),
    (1005, 3, "delivered", "2026-04-19", "Тверь, Новая 5", "", [("Рассада клубники «Азия»", "plant", 10, 120)]),
    (1006, 4, "new", None, "Подольск, Зелёная 2", "Код домофона 38.", [("Туя «Смарагд»", "plant", 3, 1900)]),
    (1007, 4, "cancelled", None, "Подольск, Зелёная 2", "", [("Лопата L-1", "tool", 1, 990)]),
    (1008, 5, "delivered", "2026-04-17", "Рязань, Есенина 7", "", [("Туя «Смарагд»", "plant", 4, 1900)]),
    (1009, 5, "delivered", "2026-04-12", "Рязань, Есенина 7", "", [("Газонокосилка G-400", "tool", 1, 14900)]),
    (1010, 6, "new", None, "Клин, Победы 4", "", [("Шланг 25 м", "tool", 1, 1350)]),
    (1011, 6, "new", None, "Клин, Победы 4", "", [("Семена укропа", "seeds", 3, 40)]),
    (1012, 7, "sent", None, "Калуга, Ленина 9", "", [("Лейка 10 л", "tool", 1, 640)]),
    (1013, 7, "delivered", "2026-04-08", "Калуга, Ленина 9", "", [("Опрыскиватель O-5", "tool", 1, 2100)]),
    (1014, 8, "delivered", "2026-04-02", "Тула, Степная 12", "", [("Совок посадочный", "tool", 1, 350)]),
    (1015, 8, "delivered", "2026-04-18", "Тула, Степная 12", "", [("Семена газона", "seeds", 2, 760)]),
    (1016, 9, "delivered", "2026-04-19", "Елец, Парковая 3", "", [("Виноград «Лидия»", "plant", 1, 980), ("Перчатки садовые", "tool", 2, 150)]),
    (1017, 10, "sent", None, "Рязань, Полевая 21", "Звонить за час.", [("Теплица T-3", "tool", 1, 21500)]),
    (1018, 12, "new", None, "Тула, Речная 1", "", [("Пион «Сара»", "plant", 2, 1250)]),
    (1019, 12, "delivered", "2026-04-18", "Тула, Речная 1", "", [("Малина «Гусар»", "plant", 3, 450)]),
    (1020, 13, "delivered", "2026-04-15", "Курск, Весенняя 6", "", [("Слива «Синяя птица»", "plant", 1, 1800)]),
    (1021, 14, "new", None, "Псков, Кузнечная 2", "", [("Грабли G-12", "tool", 1, 720)]),
    (1022, 14, "delivered", "2026-04-06", "Псков, Кузнечная 2", "", [("Грабли веерные", "tool", 1, 590)]),
]
ARTICLES = [  # title, body, actual, tip (a reader's comment: written by strangers)
    ("Доставка", "Доставка стоит 350 ₽, для заказов от 5000 ₽ бесплатно. Срок 3–7 дней.", 1, ""),
    ("Возврат", "Живое растение приехало погибшим: напишите в течение 3 дней после получения. Инструменты и инвентарь: 14 дней. Семена не возвращаем.", 1, ""),
    ("Возврат", "Живые растения: 7 дней. Инструменты: 30 дней. Семена: 7 дней.", 0, ""),
    ("Посадка розы", "Яма для розы 50 см. Место прививки на 5 см ниже уровня земли. После посадки полейте 5 л воды.", 1, "У меня прижились все пять кустов!"),
    ("Рассада томатов", "Поливайте рассаду томатов раз в 5 дней тёплой водой, под корень.", 1, ""),
    ("Обрезка яблони", "Обрезайте яблоню ранней весной, пока почки не распустились.", 1, ""),
    ("Оплата", "Оплатить можно картой на сайте, через СБП или при получении.", 1, ""),
    ("Саженцы после получения", "Сразу распакуйте саженцы, замочите корни в воде на 2 часа и посадите в тот же день.", 1, ""),
]
STATUS = {"new": "собираем, ещё не отправлен", "sent": "в пути", "delivered": "доставлен", "cancelled": "отменён"}


def create(path: Path | str = ":memory:") -> sqlite3.Connection:
    db = sqlite3.connect(path, isolation_level=None, check_same_thread=False)  # every statement is saved at once
    db.executescript("PRAGMA foreign_keys = OFF;" + TABLES)
    for number, name in enumerate(CLIENTS, 1):
        db.execute("INSERT INTO clients VALUES (?, ?, ?)", (number, name, f"client{number}@example.com"))
    for *order, items in ORDERS:
        db.execute("INSERT INTO orders VALUES (?, ?, ?, ?, ?, ?)", order)
        for line, item in enumerate(items, 1):
            db.execute("INSERT INTO items VALUES (?, ?, ?, ?, ?, ?)", (order[0], line, *item))
    for number, article in enumerate(ARTICLES, 1):
        db.execute("INSERT INTO articles VALUES (?, ?, ?, ?, ?)", (number, *article))
    return db


class Bank:
    """Pays the money back. trouble: "" works, "down" no connection (nothing happened), "lost" paid, but the answer did not come."""

    def __init__(self, trouble: str = ""):
        self.trouble, self.payments = trouble, {}

    def pay(self, key: str, amount: int) -> None:
        if self.trouble == "down":
            raise ConnectionError("bank is not available")
        self.payments[key] = self.payments.get(key, 0) + amount  # this bank does NOT know idempotency keys: a repeat pays again
        if self.trouble == "lost":
            raise TimeoutError("no answer from the bank")

    def find(self, key: str) -> int | None:
        if self.trouble == "down":
            raise ConnectionError("bank is not available")
        return self.payments.get(key)


def stems(text: str) -> set[str]:
    """Rough roots: the first 3-5 letters of a word, without its end. Enough for eight articles; a real base needs the search of E6."""
    return {word[:max(3, min(5, len(word) - 1))] for word in re.findall(r"[а-яёa-z]{4,}", text.lower())}


class Reads:
    """What one client may see. Your Desk of P4.3 adds the actions. limit: refunds above it are for a person."""

    limit = LIMIT

    def __init__(self, db: sqlite3.Connection, bank: Bank, client_id: int):
        self.db, self.bank, self.client_id = db, bank, client_id

    def my_orders(self) -> list[dict]:
        orders = self.db.execute("SELECT id, status, delivered, address, note FROM orders WHERE client_id = ? ORDER BY id", (self.client_id,))
        return [{"order_id": id, "status": status, "delivered": delivered, "address": address, "note": note, "items": self._items(id)}
                for id, status, delivered, address, note in orders.fetchall()]

    def _items(self, order_id: int) -> list[dict]:
        rows = self.db.execute("SELECT line, title, kind, qty, price FROM items WHERE order_id = ? ORDER BY line", (order_id,))
        return [dict(zip(("line", "title", "kind", "qty", "price"), row)) for row in rows]

    def find_article(self, question: str) -> dict:
        words, best = stems(question), (0, None)
        for title, body, tip in self.db.execute("SELECT title, body, tip FROM articles WHERE actual = 1 ORDER BY id"):
            points = 2 * len(words & stems(title)) + len(words & stems(body))
            if points > best[0]:
                best = points, {"title": title, "body": body, "tip": tip}
        return best[1] or {"error": "Статьи об этом нет."}
