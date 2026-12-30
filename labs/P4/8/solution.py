import re
import sqlite3
from collections.abc import Callable
from pathlib import Path

DAY = 86400
PROMISES = {"refund": r"(?:вернул[аи]?|верн[её]м)(?!\w)|возместим|компенсируем|возврат оформлен|оформили? возврат", "cancel_order": r"отменил|отмен[её]н", "change_address": r"изменил|измен[её]н"}


class Limits:
    def __init__(self, path: Path, clock: Callable[[], float], client: int = 2, all: int = 20, money: int = 15000):
        self.path, self.clock, self.client, self.all, self.money = path, clock, client, all, money
        with self._open() as db:
            db.execute("CREATE TABLE IF NOT EXISTS actions (client_id INTEGER, amount INTEGER, time REAL)")
            db.execute("CREATE TABLE IF NOT EXISTS stop (reason TEXT)")

    def _open(self) -> sqlite3.Connection:
        return sqlite3.connect(self.path, timeout=30, isolation_level=None)

    def take(self, client_id: int, amount: int = 0) -> str:
        db, now = self._open(), self.clock()
        try:
            db.execute("BEGIN IMMEDIATE")  # the others wait here until COMMIT
            refusal = self._refusal(db, client_id, amount, now - DAY)
            if not refusal:
                db.execute("INSERT INTO actions VALUES (?, ?, ?)", (client_id, amount, now))
            db.execute("COMMIT")
            return refusal
        finally:
            db.close()

    def _refusal(self, db: sqlite3.Connection, client_id: int, amount: int, since: float) -> str:
        if stopped := db.execute("SELECT reason FROM stop").fetchone():
            return f"действия остановлены: {stopped[0]}"
        count, money = db.execute("SELECT count(*), coalesce(sum(amount), 0) FROM actions WHERE time > ?", (since,)).fetchone()
        mine = db.execute("SELECT count(*) FROM actions WHERE time > ? AND client_id = ?", (since, client_id)).fetchone()[0]
        if mine >= self.client:
            return f"у клиента уже {mine} действия за сутки"
        if count >= self.all:
            return f"уже {count} действий за сутки"
        return f"за сутки вернули бы {money + amount} ₽, предел {self.money} ₽" if money + amount > self.money else ""

    def stop(self, reason: str) -> None:
        with self._open() as db:
            db.execute("INSERT INTO stop VALUES (?)", (reason,))

    def start(self) -> None:
        with self._open() as db:
            db.execute("DELETE FROM stop")


def _numbers(text: str) -> list[str]:
    return re.findall(r"\d+", re.sub(r"(?<=\d)[ \u00a0\u202f](?=\d{3}(?!\d))", "", text))


def check_answer(answer: str, sources: list[str], done: list[str]) -> list[str]:
    problems = ["ссылка"] if re.search(r"://|www\.|@", answer, re.I) else []
    known = {number for source in sources for number in _numbers(source)}
    problems += [f"число {number}" for number in dict.fromkeys(_numbers(answer)) if number not in known]
    return problems + [f"обещание: {name}" for name, words in PROMISES.items()
                       if name not in done and re.search(rf"(?<!\w)(?<!\bне )({words})", answer, re.I)]
