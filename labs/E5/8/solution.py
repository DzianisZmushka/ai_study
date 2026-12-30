import hashlib
import json
import time
from collections.abc import Callable
from pathlib import Path


def golden_hash(cases: list[dict]) -> str:
    lines = sorted(json.dumps(case, ensure_ascii=False, sort_keys=True) for case in cases)
    return hashlib.sha256("\n".join(lines).encode()).hexdigest()[:8]


def run(cases: list[dict], answer: Callable, check: Callable, name: str, saved: dict,
        clock: Callable[[], float] = time.perf_counter) -> dict:
    rows = []
    for case in cases:
        row = {"id": case["id"], "right": False, "answer": None, "error": None, "seconds": None}
        key = (name, case["text"])
        try:
            if key not in saved:
                started = clock()
                text = answer(case["text"])
                row["seconds"] = clock() - started
                saved[key] = text
            row["answer"] = saved[key]
            row["right"] = check(case, saved[key])
        except Exception as error:  # one bad example must not stop the run
            row["error"] = f"{type(error).__name__}: {error}"
        rows.append(row)
    return {"name": name, "golden": golden_hash(cases), "rows": rows}


def add(path: Path, result: dict) -> None:
    with path.open("a", encoding="utf-8") as file:
        file.write(json.dumps(result, ensure_ascii=False) + "\n")


def history(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def summary(result: dict) -> dict:
    rows = result["rows"]
    times = [row["seconds"] for row in rows if row["seconds"] is not None]
    return {
        "right": sum(row["right"] for row in rows),
        "wrong": sum(not row["right"] and row["error"] is None for row in rows),
        "errors": sum(row["error"] is not None for row in rows),
        "seconds": sum(times) / len(times) if times else None,
    }
