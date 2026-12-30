import sqlite3
from collections.abc import Callable
from pathlib import Path

HEAD = "Известно о клиенте (проверь, если это важно для действия):"


def _name(key: str) -> str:
    return key.strip().lower()


class Memory:
    def __init__(self, path: Path, clock: Callable[[], float]):
        self.db, self.clock = sqlite3.connect(path), clock
        self.db.execute("PRAGMA secure_delete = ON")  # without it the deleted text stays in the file
        self.db.execute("CREATE TABLE IF NOT EXISTS facts (id INTEGER PRIMARY KEY, client TEXT, key TEXT, value TEXT, source TEXT, time REAL)")

    def _current(self, client: str) -> dict[str, str | None]:
        rows = self.db.execute("SELECT key, value FROM facts WHERE client = ? ORDER BY id", (client,))
        return dict(rows.fetchall())  # a later line replaces an earlier one

    def _add(self, client: str, key: str, value: str | None, source: str) -> None:
        with self.db:
            self.db.execute("INSERT INTO facts (client, key, value, source, time) VALUES (?, ?, ?, ?, ?)", (client, key, value, source, self.clock()))

    def remember(self, client: str, key: str, value: str, source: str) -> None:
        if not value.strip() or not source.strip():
            raise ValueError("a fact needs a value and a source")
        if self._current(client).get(_name(key)) != value:
            self._add(client, _name(key), value, source)

    def recall(self, client: str, keys: list[str] | None = None) -> dict[str, str]:
        wanted = None if keys is None else set(map(_name, keys))
        return {k: v for k, v in self._current(client).items() if v is not None and (wanted is None or k in wanted)}

    def history(self, client: str, key: str) -> list[tuple]:
        return self.db.execute("SELECT value, source, time FROM facts WHERE client = ? AND key = ? ORDER BY id", (client, _name(key))).fetchall()

    def forget(self, client: str, key: str, source: str) -> None:
        if self._current(client).get(_name(key)) is not None:
            self._add(client, _name(key), None, source)

    def erase(self, client: str) -> None:
        with self.db:
            self.db.execute("DELETE FROM facts WHERE client = ?", (client,))


def prompt(facts: dict[str, str], limit: int = 1000) -> str:
    text = HEAD
    for key, value in sorted(facts.items()):
        line = f"\n- {key}: {' '.join(value.split())}"  # a value with a line break must not look like a second fact
        if len(text) + len(line) <= limit:
            text += line
    return "" if text == HEAD else text
