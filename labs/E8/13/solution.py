import json
import os
from collections.abc import Callable
from pathlib import Path


def _read(path: Path) -> dict[str, dict]:
    lines = {}
    if path.exists():
        for text in path.read_bytes().split(b"\n"):
            try:
                line = json.loads(text)
                lines[line["item"]] = line
            except (ValueError, KeyError, TypeError):  # the end of a line that was cut by a crash
                continue
    return lines


def results(path: Path) -> dict:
    return {item: line["result"] for item, line in _read(path).items() if line["ok"]}


def run_job(path: Path, items: list[str], work: Callable, budget: float, clock: Callable[[], float]) -> dict:
    saved, start, failures, status = _read(path), clock(), 0, "finished"

    def add(file, line: dict) -> None:
        file.write(json.dumps(line, ensure_ascii=False).encode() + b"\n")
        file.flush()
        os.fsync(file.fileno())
        saved[line["item"]] = line

    broken = path.exists() and path.stat().st_size and not path.read_bytes().endswith(b"\n")
    with path.open("ab") as file:
        if broken:
            file.write(b"\n")
        for item in [i for i in items if not saved.get(i, {}).get("ok")]:
            if clock() - start >= budget:
                status = "budget"
                break
            try:
                add(file, {"item": item, "ok": True, "result": work(item)})
                failures = 0
            except Exception as error:
                add(file, {"item": item, "ok": False, "error": f"{type(error).__name__}: {error}"})
                failures += 1
            if failures == 5:
                status = "stopped"
                break
    marks = [saved[i]["ok"] for i in items if i in saved]
    return {"status": status, "done": sum(marks), "failed": len(marks) - sum(marks), "left": len(items) - len(marks)}
