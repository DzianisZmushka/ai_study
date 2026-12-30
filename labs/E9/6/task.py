"""A journal of what the agent did. A year later it must answer "who did it and why", so nobody may quietly change it,
and it must not become one more place where personal data leaks from. AI's version fails at both. Fix it.

SAFE: names of fields that are written as they are.

class Audit(path, key, clock): path is a file, one JSON object in a line; key is secret bytes, kept outside of the journal;
clock() → the time. If the file exists, the chain goes on: the next n, the hash of the last line.
  write(event) → the written record, a dictionary:
    - fields of event that are in SAFE and have a simple value (str, int, float, bool or None): as they are;
    - "client_id" → "client": the first 16 characters of HMAC-SHA256 with the key over str(client_id), in hex;
    - all the other fields are not written, only their names: "hidden": sorted list (always there, may be empty);
    - "n": 1, 2, 3...; "time": clock(); "prev": the hash of the previous record, for the first one "";
    - "hash": HMAC-SHA256 with the key, in hex, over the JSON text of the record without "hash":
      json.dumps(record, sort_keys=True, ensure_ascii=False).
    An event that has a field n, time, prev, hash, client or hidden: ValueError, nothing is written.
  head() → (n, hash) of the last record, (0, "") if there are none. It is kept in ANOTHER place.

verify(path, key, head=None) → None if everything is right, or n of the first wrong line (counted from 1): a changed field,
a line that is missing, moved, added or is not a JSON object. With head: the journal must still contain that record;
if it is shorter, the answer is the number of the line after the last one; if the line with that number has another hash,
the answer is that number. New records after head are fine.
A line ends only with "\\n": a value written by the model may contain U+2028, and splitlines() would cut there.
"""
import hashlib
import json
from collections.abc import Callable
from pathlib import Path

SAFE = {"trace", "who", "tool", "order_id", "amount", "decision", "approved_by", "outcome", "model", "prompt_version"}


class Audit:
    def __init__(self, path: Path, key: bytes, clock: Callable[[], float]):
        self.path, self.key, self.clock, self.n = path, key, clock, 0

    def write(self, event: dict) -> dict:
        self.n += 1
        record = {"n": self.n, "time": self.clock(), **event}
        record["hash"] = hashlib.sha256(str(record).encode()).hexdigest()
        with self.path.open("a", encoding="utf-8") as file:
            file.write(json.dumps(record, ensure_ascii=False) + "\n")
        return record

    def head(self) -> tuple[int, str]:
        return self.n, ""


def verify(path: Path, key: bytes, head: tuple[int, str] | None = None) -> int | None:
    for line in path.read_text(encoding="utf-8").splitlines():
        record = json.loads(line)
        hash = record.pop("hash")
        if hashlib.sha256(str(record).encode()).hexdigest() != hash:
            return record["n"]
    return None
