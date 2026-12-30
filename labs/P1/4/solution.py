import json
import sqlite3
import time
from collections.abc import Callable
from pathlib import Path

TABLE = """CREATE TABLE IF NOT EXISTS documents (
    id INTEGER PRIMARY KEY, file TEXT UNIQUE NOT NULL, problems TEXT NOT NULL,
    before TEXT NOT NULL, after TEXT, status TEXT NOT NULL,
    person TEXT, taken_until REAL NOT NULL DEFAULT 0, decided_at REAL)"""


class Queue:
    def __init__(self, path: Path, clock: Callable[[], float] = time.time):
        self.db = sqlite3.connect(path, isolation_level=None, timeout=30)  # every statement is saved at once
        self.db.execute(TABLE)
        self.clock = clock

    def add(self, file: str, fields: dict | None, problems: list[str], status: str) -> bool:
        data = json.dumps(fields, ensure_ascii=False)
        done = status == "auto"
        cursor = self.db.execute(
            "INSERT OR IGNORE INTO documents (file, problems, before, after, status, person, decided_at) VALUES (?,?,?,?,?,?,?)",
            (file, json.dumps(problems, ensure_ascii=False), data, data if done else None,
             "done" if done else "waiting", "auto" if done else None, self.clock() if done else None))
        return cursor.rowcount == 1

    def take(self, person: str, lease: float = 600) -> dict | None:
        now = self.clock()
        # One statement finds and takes the document, so two people cannot get the same one
        row = self.db.execute(
            """UPDATE documents SET person = ?, taken_until = ? WHERE id = (
                   SELECT id FROM documents WHERE status = 'waiting' AND (taken_until <= ? OR person = ?)
                   ORDER BY (person IS ? AND taken_until > ?) DESC, id LIMIT 1)
               RETURNING file, before, problems""", (person, now + lease, now, person, person, now)).fetchone()
        return {"file": row[0], "fields": json.loads(row[1]), "problems": json.loads(row[2])} if row else None

    def decide(self, file: str, person: str, fields: dict) -> None:
        cursor = self.db.execute(
            "UPDATE documents SET after = ?, status = 'done', decided_at = ? WHERE file = ? AND person = ? AND status = 'waiting'",
            (json.dumps(fields, ensure_ascii=False), self.clock(), file, person))
        if cursor.rowcount != 1:
            raise PermissionError(f"{person} does not hold {file}")

    def stats(self) -> dict:
        rows = self.db.execute("SELECT status, person, before, after FROM documents").fetchall()
        people = [(before, after) for status, person, before, after in rows if status == "done" and person != "auto"]
        return {"auto": sum(status == "done" and person == "auto" for status, person, *_ in rows),
                "waiting": sum(status == "waiting" for status, *_ in rows), "done": len(people),
                "changed": sum(json.loads(before) != json.loads(after) for before, after in people)}

    def corrections(self) -> list[dict]:
        result = []
        for file, before, after in self.db.execute(
                "SELECT file, before, after FROM documents WHERE status = 'done' AND person != 'auto' ORDER BY id"):
            old, new = json.loads(before) or {}, json.loads(after)
            names = [name for name in {**old, **new} if old.get(name) != new.get(name)]
            if names:
                result.append({"file": file, "before": {n: old.get(n) for n in names}, "after": {n: new.get(n) for n in names}})
        return result
