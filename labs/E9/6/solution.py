import hashlib
import hmac
import json
from collections.abc import Callable
from pathlib import Path

SAFE = {"trace", "who", "tool", "order_id", "amount", "decision", "approved_by", "outcome", "model", "prompt_version"}
OWN = {"n", "time", "prev", "hash", "client", "hidden"}


def _sign(key: bytes, text: str) -> str:
    return hmac.new(key, text.encode(), hashlib.sha256).hexdigest()


def _hash(key: bytes, record: dict) -> str:
    return _sign(key, json.dumps({k: v for k, v in record.items() if k != "hash"}, sort_keys=True, ensure_ascii=False))


def _lines(path: Path) -> list[str]:
    text = path.read_text(encoding="utf-8")
    return text.removesuffix("\n").split("\n") if text else []  # not splitlines(): it also cuts at U+2028 inside a value


class Audit:
    def __init__(self, path: Path, key: bytes, clock: Callable[[], float]):
        self.path, self.key, self.clock, self.last = path, key, clock, (0, "")
        if path.exists() and (lines := _lines(path)):
            record = json.loads(lines[-1])
            self.last = record["n"], record["hash"]

    def write(self, event: dict) -> dict:
        if OWN & event.keys():
            raise ValueError(f"reserved fields: {sorted(OWN & event.keys())}")
        shown = {k: v for k, v in event.items() if k in SAFE and (v is None or isinstance(v, (str, int, float)))}
        record = {"n": self.last[0] + 1, "time": self.clock(), **shown, "hidden": sorted(event.keys() - shown.keys() - {"client_id"}), "prev": self.last[1]}
        if "client_id" in event:
            record["client"] = _sign(self.key, str(event["client_id"]))[:16]
        record["hash"] = _hash(self.key, record)
        with self.path.open("a", encoding="utf-8") as file:
            file.write(json.dumps(record, ensure_ascii=False) + "\n")
        self.last = record["n"], record["hash"]
        return record

    def head(self) -> tuple[int, str]:
        return self.last


def verify(path: Path, key: bytes, head: tuple[int, str] | None = None) -> int | None:
    prev, number = "", 0
    for number, line in enumerate(_lines(path), 1):
        try:
            record = json.loads(line)
            good = record["n"] == number and record["prev"] == prev and hmac.compare_digest(record["hash"], _hash(key, record))
        except (ValueError, KeyError, TypeError, AttributeError):
            good = False
        if not good or (head and number == head[0] and record["hash"] != head[1]):
            return number
        prev = record["hash"]
    return number + 1 if head and number < head[0] else None
