import json
import sqlite3
from collections.abc import Callable
from pathlib import Path


class Refused(Exception):
    """The other side answered "no": nothing happened."""


class Unknown(Exception):
    """No answer: a timeout, a lost connection."""


def action_key(task_id: str, name: str, args: dict) -> str:
    return json.dumps([task_id, name, args], sort_keys=True, ensure_ascii=False)


class Ledger:
    def __init__(self, path: Path):
        self.db = sqlite3.connect(path)
        self._write("CREATE TABLE IF NOT EXISTS actions (id INTEGER PRIMARY KEY, key TEXT UNIQUE, result TEXT)")

    def _write(self, sql: str, *values) -> int:
        with self.db:
            return self.db.execute(sql, values).rowcount

    def run(self, key: str, action: Callable) -> dict:
        # INSERT is the lock: of two processes with one key only one gets rowcount 1
        if not self._write("INSERT OR IGNORE INTO actions (key) VALUES (?)", key):
            saved = self.db.execute("SELECT result FROM actions WHERE key = ?", (key,)).fetchone()
            if saved is None or saved[0] is None:
                return {"status": "unknown", "result": None}
            return {"status": "repeat", "result": json.loads(saved[0])}
        try:
            result = action()
        except Refused:
            self._write("DELETE FROM actions WHERE key = ?", key)
            raise
        self._write("UPDATE actions SET result = ? WHERE key = ?", json.dumps(result, ensure_ascii=False), key)
        return {"status": "done", "result": result}

    def settle(self, key: str, result=None, happened: bool = True) -> None:
        if happened:
            changed = self._write("UPDATE actions SET result = ? WHERE key = ? AND result IS NULL", json.dumps(result, ensure_ascii=False), key)
        else:
            changed = self._write("DELETE FROM actions WHERE key = ? AND result IS NULL", key)
        if not changed:
            raise ValueError(f"{key} is not waiting for a check")

    def unknown(self) -> list[str]:
        return [row[0] for row in self.db.execute("SELECT key FROM actions WHERE result IS NULL ORDER BY id")]
