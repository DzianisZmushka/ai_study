import json
import sqlite3
from collections.abc import Callable
from pathlib import Path

TABLE = """CREATE TABLE IF NOT EXISTS cards (id INTEGER PRIMARY KEY, ticket_id TEXT, action TEXT, args TEXT, reason TEXT,
    created REAL, status TEXT DEFAULT 'waiting', person TEXT, decided REAL, text TEXT DEFAULT '')"""


class Cards:
    def __init__(self, path: Path, clock: Callable[[], float], ttl: float = 86400):
        self.db = sqlite3.connect(path, isolation_level=None)  # every statement is saved at once
        self.db.execute(TABLE)
        self.clock, self.ttl = clock, ttl

    def ask(self, ticket_id: str, action: str, args: dict, reason: str) -> int:
        key = (ticket_id, action, json.dumps(args, ensure_ascii=False, sort_keys=True))
        old = self.db.execute("SELECT id FROM cards WHERE ticket_id = ? AND action = ? AND args = ? AND status = 'waiting' AND created >= ?",
                              (*key, self.clock() - self.ttl)).fetchone()
        if old:
            return old[0]
        return self.db.execute("INSERT INTO cards (ticket_id, action, args, reason, created) VALUES (?, ?, ?, ?, ?)",
                               (*key, reason, self.clock())).lastrowid

    def waiting(self) -> list[dict]:
        rows = self.db.execute("SELECT id, ticket_id, action, args, reason FROM cards WHERE status = 'waiting' AND created >= ? ORDER BY id",
                               (self.clock() - self.ttl,))
        return [{"id": id, "ticket_id": t, "action": action, "args": json.loads(args), "reason": reason} for id, t, action, args, reason in rows]

    def decide(self, id: int, person: str, yes: bool) -> None:
        self._card(id)
        if not person.strip() or person.strip().lower().startswith("agent"):
            raise PermissionError("a card is decided by a person")
        done = self.db.execute("UPDATE cards SET status = ?, person = ?, decided = ? WHERE id = ? AND status = 'waiting' AND created >= ?",
                               ("approved" if yes else "rejected", person, self.clock(), id, self.clock() - self.ttl)).rowcount
        if not done:
            raise PermissionError(f"card {id} is already decided or too old")

    def _card(self, id: int) -> tuple:
        row = self.db.execute("SELECT action, args, status, text FROM cards WHERE id = ?", (id,)).fetchone()
        if row is None:
            raise KeyError(id)
        return row

    def run(self, id: int, do: Callable[[str, dict], dict]) -> dict:
        action, args, status, text = self._card(id)
        if status in ("waiting", "rejected"):
            raise PermissionError(f"card {id}: {status}")
        # One UPDATE is the lock: of two processes only one starts the action
        if not self.db.execute("UPDATE cards SET status = 'running' WHERE id = ? AND status = 'approved'", (id,)).rowcount:
            *_, status, text = self._card(id)
            return {"status": "unknown", "text": "Начато, итог неизвестен."} if status == "running" else {"status": status, "text": text}
        try:
            result = do(action, json.loads(args))
            status, text = ("done", result["ok"]) if "ok" in result else ("failed", result.get("error") or result.get("human"))
        except Exception as error:
            status, text = "unknown", f"{type(error).__name__}: проверить, случилось ли действие."
        self.db.execute("UPDATE cards SET status = ?, text = ? WHERE id = ?", (status, text, id))
        return {"status": status, "text": text}

    def history(self, ticket_id: str) -> list[tuple]:
        return self.db.execute("SELECT action, status, person FROM cards WHERE ticket_id = ? ORDER BY id", (ticket_id,)).fetchall()


def card_text(card: dict, facts: dict, letter: str) -> str:
    arguments = ", ".join(f"{name}={value!r}" for name, value in sorted(card["args"].items()))
    letter = " ".join(letter.split())
    return "\n".join([f"Действие: {card['action']}({arguments})", f"Почему вы: {card['reason']}", *[f"- {k}: {v}" for k, v in facts.items()],
                      f"Письмо клиента: {letter[:300] + '…' if len(letter) > 300 else letter}"])
