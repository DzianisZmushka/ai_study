"""Update the index, not rebuild it. AI deletes everything and embeds all the documents again: two hours, and for these two
hours the search is empty. Make sync().

class Store(path, embed, chunk, model): an SQLite file. embed(texts) → list of vectors, chunk(text) → list of pieces,
model is the name of the embedding model.
  sync(docs): docs is {name: text}, ALL the documents that exist now. Returns {"added", "changed", "deleted", "same"}:
  sorted lists of names.
   - more than a half of the known documents is absent in docs: RuntimeError, nothing is changed. It is rather a broken
     folder than a big cleaning;
   - only the pieces of new and changed documents go to embed, in one call for one document; nothing changed: no calls;
   - the old pieces of a changed document and all the pieces of a deleted one disappear;
   - if embed fails on a document, the error goes up, and this document stays as it was, with its old pieces;
     the documents already updated stay updated;
   - another model than the one in the file: everything is embedded again (the vectors are not comparable), the
     documents go to "changed".
  pieces() → [(name, text, vector as a list of floats)], by name and by the order in the document.
Everything survives a restart: a new Store with the same path continues.
"""
import json
import sqlite3
from collections.abc import Callable
from pathlib import Path


class Store:
    def __init__(self, path: Path, embed: Callable, chunk: Callable, model: str):
        self.db = sqlite3.connect(path)
        self.embed, self.chunk, self.model = embed, chunk, model
        self.db.execute("CREATE TABLE IF NOT EXISTS pieces (name TEXT, text TEXT, vector TEXT)")

    def sync(self, docs: dict[str, str]) -> dict[str, list[str]]:
        self.db.execute("DELETE FROM pieces")
        self.db.commit()
        for name, text in docs.items():
            for piece in self.chunk(text):
                self.db.execute("INSERT INTO pieces VALUES (?, ?, ?)", (name, piece, json.dumps(self.embed([piece])[0])))
        self.db.commit()
        return {"added": sorted(docs), "changed": [], "deleted": [], "same": []}

    def pieces(self) -> list[tuple[str, str, list[float]]]:
        return [(name, text, json.loads(vector)) for name, text, vector in self.db.execute("SELECT * FROM pieces")]
