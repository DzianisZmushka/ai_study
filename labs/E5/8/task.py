"""Your eval harness. AI wrote a version that dies at the 180th example of 200 and hides the errors. Fix it.

run(cases, answer, check, name, saved, clock=time.perf_counter): checks a version. cases: [{"id": int, "text": str, ...}].
answer(text) returns the answer, check(case, answer) returns True or False.
- saved is a dictionary {(name, text): answer}: a ready answer is taken from it, a new one is put there at once;
- an exception in answer or check does not stop the run: the example gets right=False and
  error="<exception type>: <text>"; a failed answer is not saved;
- the time of an example is measured around answer only, it is None if the answer was taken from saved
  or answer() raised an exception.
Returns {"name": name, "golden": golden_hash(cases), "rows": [{"id", "right", "answer", "error", "seconds"}]};
answer is None after an exception in answer(), error is None if everything is fine.

golden_hash(cases): the first 8 signs of sha256 of the cases. The order of cases and of keys does not matter.

add(path, result) appends the run to the history file as one JSON line. history(path) reads it; no file: [].

summary(result) returns {"right", "wrong", "errors", "seconds"}: counts (errors are not counted in wrong) and the
average time of the examples with a measured time, None if there are none.
"""
import hashlib
import json
import time
from collections.abc import Callable
from pathlib import Path


def golden_hash(cases: list[dict]) -> str:
    return hashlib.sha256(str(cases).encode()).hexdigest()[:8]


def run(cases: list[dict], answer: Callable, check: Callable, name: str, saved: dict,
        clock: Callable[[], float] = time.perf_counter) -> dict:
    rows = []
    for case in cases:
        started = clock()
        text = saved.get(case["text"]) or answer(case["text"])
        saved[case["text"]] = text
        rows.append({"id": case["id"], "right": check(case, text), "answer": text, "error": None,
                     "seconds": clock() - started})
    return {"name": name, "golden": golden_hash(cases), "rows": rows}


def add(path: Path, result: dict) -> None:
    path.write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")


def history(path: Path) -> list[dict]:
    return [json.loads(path.read_text(encoding="utf-8"))]


def summary(result: dict) -> dict:
    right = sum(row["right"] for row in result["rows"])
    return {"right": right, "wrong": len(result["rows"]) - right, "errors": 0,
            "seconds": sum(row["seconds"] for row in result["rows"]) / len(result["rows"])}
