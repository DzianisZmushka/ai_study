"""The queue for a person. AI kept it in a list in memory: after a restart it is empty, two people get the same
document, and nobody knows who changed the sum. Write it on SQLite.

Queue(path, clock=time.time) opens or creates the database. All the methods work after the file is opened again.

add(file, fields, problems, status): "review" waits for a person, "auto" is already done (decided by "auto").
  The same file again: ignored, returns False. Otherwise True.
take(person, lease=600): the oldest waiting document → {"file", "fields", "problems"} or None. It is taken for lease
  seconds: until then nobody else gets it. The same person who asks again gets the same document.
  When the lease is over, the document may be given to anyone.
decide(file, person, fields): saves the final fields. Only the one who holds the document may decide, otherwise
  PermissionError (also after a second decision, or when the lease is over and another person took the document).
stats(): {"auto": n, "waiting": n (taken ones too), "done": n decided by people, "changed": n of them with fields changed}.
corrections(): list of {"file", "before", "after"} for the documents changed by people, only the fields that differ,
  in the order of adding. These are new examples for the golden set.
"""
import json  # noqa: F401
import sqlite3  # noqa: F401
import time
from collections.abc import Callable
from pathlib import Path


class Queue:
    def __init__(self, path: Path, clock: Callable[[], float] = time.time):
        self.items = []

    def add(self, file: str, fields: dict | None, problems: list[str], status: str) -> bool:
        self.items.append({"file": file, "fields": fields, "problems": problems, "status": status})
        return True

    def take(self, person: str, lease: float = 600) -> dict | None:
        waiting = [i for i in self.items if i["status"] == "review"]
        return waiting[0] if waiting else None

    def decide(self, file: str, person: str, fields: dict) -> None:
        for item in self.items:
            if item["file"] == file:
                item.update(fields=fields, status="done")

    def stats(self) -> dict:
        return {"done": len(self.items)}

    def corrections(self) -> list[dict]:
        return []
