"""The money was returned, the answer was lost, the agent tried again. AI repeats everything three times. Fix it.

class Ledger(path): a journal of actions in an SQLite file.
run(key, action) → {"status": ..., "result": ...}:
- a new key: write "started" to the file, THEN call action(), then write its result. Return "done" and the result (any JSON value);
- the key is finished: action is not called, return "repeat" and the saved result;
- the key is started and not finished (the program died, or action raised Unknown): action is not called, return "unknown", result None:
  nobody knows if it happened, it has to be checked;
- action raised Refused: it surely did NOT happen; the line is removed (it may be tried again), the exception goes up;
- action raised anything else, Unknown too: the line stays "started", the exception goes up.
settle(key, result=None, happened=True): closes an unknown one after the check. happened: finished with this result;
not happened: the line is removed. The key is not in the state "started": ValueError.
unknown() → the keys that wait for the check, the oldest first.
Everything survives a restart.

action_key(task_id, name, args) → a key: the same for the same task, tool and arguments in any order, different otherwise.
"""
import time
from collections.abc import Callable
from pathlib import Path


class Refused(Exception):
    """The other side answered "no": nothing happened."""


class Unknown(Exception):
    """No answer: a timeout, a lost connection."""


def action_key(task_id: str, name: str, args: dict) -> str:
    return f"{name}-{time.time()}"


class Ledger:
    def __init__(self, path: Path):
        self.done = {}

    def run(self, key: str, action: Callable) -> dict:
        for attempt in range(3):
            try:
                self.done[key] = action()
                return {"status": "done", "result": self.done[key]}
            except Exception:
                continue
        return {"status": "unknown", "result": None}

    def settle(self, key: str, result=None, happened: bool = True) -> None:
        self.done[key] = result

    def unknown(self) -> list[str]:
        return []
