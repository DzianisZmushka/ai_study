import hashlib
import json
import sqlite3
from collections.abc import Callable
from pathlib import Path


class Store:
    def __init__(self, path: Path, embed: Callable, chunk: Callable, model: str):
        self.db = sqlite3.connect(path)
        self.embed, self.chunk, self.model = embed, chunk, model
        self.db.execute("CREATE TABLE IF NOT EXISTS docs (name TEXT PRIMARY KEY, hash TEXT, model TEXT)")
        self.db.execute("CREATE TABLE IF NOT EXISTS pieces (name TEXT, place INTEGER, text TEXT, vector TEXT)")

    def sync(self, docs: dict[str, str]) -> dict[str, list[str]]:
        known = {name: (digest, model) for name, digest, model in self.db.execute("SELECT * FROM docs")}
        if len(known.keys() - docs.keys()) * 2 > len(known):
            raise RuntimeError(f"{len(known.keys() - docs.keys())} of {len(known)} documents disappeared: check the source")
        result = {"added": [], "changed": [], "deleted": sorted(known.keys() - docs.keys()), "same": []}
        for name in result["deleted"]:
            with self.db:
                self.db.execute("DELETE FROM pieces WHERE name = ?", (name,))
                self.db.execute("DELETE FROM docs WHERE name = ?", (name,))
        for name in sorted(docs):
            state = (hashlib.sha256(docs[name].encode()).hexdigest(), self.model)
            if known.get(name) == state:
                result["same"].append(name)
                continue
            self._replace(name, docs[name], state)
            result["changed" if name in known else "added"].append(name)
        return result

    def _replace(self, name: str, text: str, state: tuple[str, str]) -> None:
        pieces = self.chunk(text)
        vectors = self.embed(pieces) if pieces else []  # before the transaction: it is slow and may fail
        rows = [(name, i, piece, json.dumps(list(vector))) for i, (piece, vector) in enumerate(zip(pieces, vectors, strict=True))]
        with self.db:  # the old pieces disappear and the new ones appear at the same moment
            self.db.execute("DELETE FROM pieces WHERE name = ?", (name,))
            self.db.executemany("INSERT INTO pieces VALUES (?, ?, ?, ?)", rows)
            self.db.execute("INSERT OR REPLACE INTO docs VALUES (?, ?, ?)", (name, *state))

    def pieces(self) -> list[tuple[str, str, list[float]]]:
        query = "SELECT name, text, vector FROM pieces ORDER BY name, place"
        return [(name, text, json.loads(vector)) for name, text, vector in self.db.execute(query)]
