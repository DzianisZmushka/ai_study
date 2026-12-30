import json
import sqlite3
from collections.abc import Callable
from pathlib import Path


class Journal:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path)
        self.db.execute("CREATE TABLE IF NOT EXISTS journal (version TEXT, user TEXT, question TEXT, row TEXT, PRIMARY KEY (version, user, question))")

    def get(self, version: str, user: str, question: str) -> dict | None:
        found = self.db.execute("SELECT row FROM journal WHERE version = ? AND user = ? AND question = ?", (version, user, question)).fetchone()
        return json.loads(found[0]) if found else None

    def save(self, version: str, user: str, question: str, row: dict) -> None:
        with self.db:  # commit now: the next answer may never come
            self.db.execute("INSERT OR REPLACE INTO journal VALUES (?, ?, ?, ?)", (version, user, question, json.dumps(row, ensure_ascii=False)))

    def run(self, version: str, cases: list[dict], answer: Callable[[str, str], dict]) -> list[dict]:
        rows = []
        for case in cases:
            question, user = case["question"], case["user"]
            row = self.get(version, user, question)
            if row is None:
                try:
                    row = answer(question, user)
                    self.save(version, user, question, row)
                except Exception as error:  # not saved: the next run will ask again
                    row = {"error": f"{type(error).__name__}: {error}"}
            rows.append(case | row)
        return rows
