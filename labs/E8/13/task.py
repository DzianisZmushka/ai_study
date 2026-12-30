"""A job for hours: 500 documents one by one. AI keeps everything in memory and starts from the beginning after a break. Fix it.

run_job(path, items, work, budget, clock) → {"status", "done", "failed", "left"}: numbers of items and
status "finished", "budget" or "stopped". items is a list of ids (texts), work(item) returns a JSON value.
path is a JSON-lines file, the checkpoint: after EVERY item a line {"item", "ok": True, "result"} or {"item", "ok": False, "error"} is
added and saved at once.
- the items that are in the file with ok=True are not done again; the ones with ok=False are tried again in the next run,
  the last line of an item wins;
- the program can die in the middle of a line: a line that is not JSON is ignored, and the next line must start on a new row;
- before every item: clock() - the time of the start of this run >= budget → status "budget", stop;
- an exception of work is a failed item, the job goes on. 5 failures in a row in this run: status "stopped": it is not the item, it is the system;
- done and failed count all the items by their last line, left is the rest. "finished": all the items were tried;
- KeyboardInterrupt goes up, what was done is in the file.

results(path) → {item: result} of the good items. No file: {}.
"""
from collections.abc import Callable
from pathlib import Path


def results(path: Path) -> dict:
    import json
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def run_job(path: Path, items: list[str], work: Callable, budget: float, clock: Callable[[], float]) -> dict:
    import json
    done = {}
    for item in items:
        done[item] = work(item)
    path.write_text(json.dumps(done), encoding="utf-8")
    return {"status": "finished", "done": len(done), "failed": 0, "left": 0}
