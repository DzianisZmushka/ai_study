import hashlib
import json
import sqlite3
import time
from collections.abc import Callable


class Cache:
    def __init__(self, path: str, ttl: float, now: Callable[[], float] = time.time):
        self.ttl, self.now = ttl, now
        self.db = sqlite3.connect(path)
        self.db.execute("CREATE TABLE IF NOT EXISTS answers (key TEXT PRIMARY KEY, answer TEXT, saved REAL)")

    def key(self, request: dict) -> str:
        text = json.dumps(request, sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(text.encode()).hexdigest()

    def ask(self, request: dict, call: Callable[[dict], dict]) -> dict:
        key = self.key(request)
        row = self.db.execute("SELECT answer, saved FROM answers WHERE key = ?", (key,)).fetchone()
        if row and self.now() - row[1] <= self.ttl:
            return json.loads(row[0])
        answer = call(request)
        if answer["finish_reason"] == "stop":
            with self.db:
                self.db.execute("REPLACE INTO answers VALUES (?, ?, ?)", (key, json.dumps(answer), self.now()))
        return answer
