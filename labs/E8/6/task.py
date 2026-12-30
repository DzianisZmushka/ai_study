"""Long-term memory. AI appends everything that was said to a list and gives all of it to the model: the old address and
the new one, the memory of another client, a joke. Fix it.

class Memory(path, clock): facts in an SQLite file. clock() gives the time as a number, larger is later.
  remember(client, key, value, source): key is what it is about ("адрес", "аллергия"), source is where it is from ("сообщение 18").
    The same key of the same client: the new value is current, the old one stays in the history.
    The same value again: no new line in the history. key is compared without case and spaces at the edges.
    An empty value or an empty source: ValueError: a fact without a source cannot be checked.
  recall(client, keys=None) → {key: value} — the current facts of ONLY this client; with keys: only these ones.
  history(client, key) → [(value, source, time)], the oldest first. After forget the last value is None.
  forget(client, key, source): the fact is not current any more. Unknown key: nothing happens.
  erase(client): deletes everything about the client, the history too: "delete my data". The text must not stay in the bytes of the file (PRAGMA secure_delete).
Everything survives a restart.

prompt(facts, limit) → text for the system prompt: lines "- key: value" sorted by key, or "" if there are no facts.
A line break inside a value becomes a space. The first line is "Известно о клиенте (проверь, если это важно для действия):". A line that does not fit into limit
characters of the whole text is skipped.
"""
import sqlite3
from collections.abc import Callable
from pathlib import Path


class Memory:
    def __init__(self, path: Path, clock: Callable[[], float]):
        self.facts, self.clock = [], clock

    def remember(self, client: str, key: str, value: str, source: str) -> None:
        self.facts.append((client, key, value, source, self.clock()))

    def recall(self, client: str, keys: list[str] | None = None) -> dict[str, str]:
        return {key: value for _, key, value, *_ in self.facts}

    def history(self, client: str, key: str) -> list[tuple]:
        return [(value, source, time) for _, k, value, source, time in self.facts if k == key]

    def forget(self, client: str, key: str, source: str) -> None:
        self.facts = [fact for fact in self.facts if fact[1] != key]

    def erase(self, client: str) -> None:
        self.facts = []


def prompt(facts: dict[str, str], limit: int = 1000) -> str:
    return str(facts)
