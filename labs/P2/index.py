"""The index of the assistant: documents, pieces and vectors in one SQLite file. The ideas are from E7.10, the rights are kept
in one row per document, so a change of rights does not touch the vectors."""
import hashlib
import sqlite3
from collections.abc import Callable
from pathlib import Path

import numpy as np

META = ("title", "access", "date", "replaced_by")


def digest(doc: dict) -> str:
    """The fingerprint of what the vectors depend on: the title is a part of every piece."""
    return hashlib.sha256(f"{doc['title']}\n{doc['text']}".encode()).hexdigest()


def rebuild(old: dict, docs: list[dict], settings: str, digest: Callable) -> dict[str, list[str]]:
    """The simplest plan: everything again. Your plan from P2.7 replaces it."""
    return {"embed": [d["name"] for d in docs], "close": [], "meta": [], "delete": [name for name in old if name not in {d["name"] for d in docs}], "same": []}


class Index:
    def __init__(self, path: Path, embed: Callable, chunk: Callable[[str, str], list[str]], settings: str):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path)
        self.embed, self.chunk, self.settings = embed, chunk, settings
        self.db.execute("CREATE TABLE IF NOT EXISTS docs (name TEXT PRIMARY KEY, hash TEXT, settings TEXT, title TEXT, access TEXT, date TEXT, replaced_by TEXT)")
        self.db.execute("CREATE TABLE IF NOT EXISTS pieces (name TEXT, place INTEGER, text TEXT, vector BLOB)")

    def state(self) -> dict[str, dict]:
        """{name: {"hash", "settings", "title", "access", "date", "replaced_by"}}: what the index knows about the documents."""
        keys = ("hash", "settings", *META)
        return {row[0]: dict(zip(keys, row[1:])) for row in self.db.execute(f"SELECT name, {', '.join(keys)} FROM docs")}

    def sync(self, docs: list[dict], plan: Callable = rebuild) -> dict[str, list[str]]:
        steps, by_name = plan(self.state(), docs, self.settings, digest), {d["name"]: d for d in docs}
        if len(steps["delete"]) * 2 > len(self.state()):  # E7.10: more likely a wrong folder than a clean-up
            raise RuntimeError(f"{len(steps['delete'])} documents disappeared: check the folder")
        # Rights and deletions first: they are fast, and a closed document must not wait for the vectors of the others.
        with self.db:
            for name in steps["delete"]:
                self.db.execute("DELETE FROM pieces WHERE name = ?", (name,))
                self.db.execute("DELETE FROM docs WHERE name = ?", (name,))
            for name in steps["close"]:  # nobody sees it until the new text is ready
                self.db.execute("UPDATE docs SET access = '' WHERE name = ?", (name,))
            for name in steps["meta"]:
                self.db.execute(f"UPDATE docs SET {', '.join(f'{k} = ?' for k in META)} WHERE name = ?", (*[by_name[name][k] for k in META], name))
        for name in steps["embed"]:
            self._replace(by_name[name])
        return steps

    def _replace(self, doc: dict) -> None:
        texts = self.chunk(doc["title"], doc["text"])
        vectors = self.embed(texts) if texts else []  # before the transaction: it is slow and may fail
        rows = [(doc["name"], i, text, np.asarray(vector, dtype=np.float32).tobytes()) for i, (text, vector) in enumerate(zip(texts, vectors, strict=True))]
        with self.db:
            self.db.execute("DELETE FROM pieces WHERE name = ?", (doc["name"],))
            self.db.executemany("INSERT INTO pieces VALUES (?, ?, ?, ?)", rows)
            self.db.execute("INSERT OR REPLACE INTO docs VALUES (?, ?, ?, ?, ?, ?, ?)", (doc["name"], digest(doc), self.settings, *[doc[k] for k in META]))

    def pieces(self) -> list[dict]:
        query = f"SELECT pieces.name, text, vector, {', '.join(META)} FROM pieces JOIN docs ON docs.name = pieces.name ORDER BY pieces.name, place"
        return [{"doc": row[0], "text": row[1], "vector": np.frombuffer(row[2], dtype=np.float32), **dict(zip(META, row[3:]))} for row in self.db.execute(query)]
