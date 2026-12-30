"""The journal of the assistant: every answer is kept in SQLite, and a long run can be interrupted. AI wrote a version that is
fine while nothing breaks and there is one user.

Journal(path): opens or creates the file, and its folder if it is absent.
get(version, user, question) → the saved row (a dict) or None. An answer belongs to its version and its user: another user
may have other rights.
save(version, user, question, row): keeps the row (JSON types only), replaces the old one. After save returns, the row
survives a crash of the program.
run(version, cases, answer): cases are [{"question", "user", ...}], answer(question, user) → row. Returns a list in the order
of cases: case | row. A saved answer is not asked again. An exception in answer gives case | {"error": "ValueError: text"}, is not
saved, and the run goes on. KeyboardInterrupt stops the run as usual, everything answered before it stays in the file.
"""
import json
import sqlite3
from collections.abc import Callable
from pathlib import Path


class Journal:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path)
        self.db.execute("CREATE TABLE IF NOT EXISTS journal (question TEXT PRIMARY KEY, row TEXT)")

    def get(self, version: str, user: str, question: str) -> dict | None:
        found = self.db.execute("SELECT row FROM journal WHERE question = ?", (question,)).fetchone()
        return json.loads(found[0]) if found else None

    def save(self, version: str, user: str, question: str, row: dict) -> None:
        self.db.execute("INSERT OR REPLACE INTO journal VALUES (?, ?)", (question, json.dumps(row, ensure_ascii=False)))

    def run(self, version: str, cases: list[dict], answer: Callable[[str, str], dict]) -> list[dict]:
        rows = []
        for case in cases:
            row = self.get(version, case["user"], case["question"])
            if row is None:
                try:
                    row = answer(case["question"], case["user"])
                except Exception as error:
                    row = {"error": str(error)}
                self.save(version, case["user"], case["question"], row)
            rows.append(case | row)
        self.db.commit()
        return rows
