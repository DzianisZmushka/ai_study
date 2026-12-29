"""AI wrote a cache of model answers. The service became fast and started giving wrong answers. Fix it.

request is everything that is sent to the model: {"model": ..., "messages": [...], "temperature": ...}
call(request) returns {"text": ..., "finish_reason": ...}

ask must:
- return a saved answer only for exactly the same request; the order of keys in the dict does not matter;
- forget an answer when it is older than ttl seconds;
- save only complete answers: finish_reason is "stop".
"""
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
        return request["messages"][-1]["content"]

    def ask(self, request: dict, call: Callable[[dict], dict]) -> dict:
        key = self.key(request)
        row = self.db.execute("SELECT answer, saved FROM answers WHERE key = ?", (key,)).fetchone()
        if row:
            return json.loads(row[0])
        answer = call(request)
        with self.db:
            self.db.execute("REPLACE INTO answers VALUES (?, ?, ?)", (key, json.dumps(answer), self.now()))
        return answer
