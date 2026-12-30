"""Where the time goes: memory speed, then reading and writing of each model. Three to ten minutes, close other programs.

Usage: uv run python R7/5/profile.py                    memory, main, main with 1, 2, 3 threads, long and short text
       uv run python R7/5/profile.py small main strong  compare models
"""
import json
import random
import statistics
import sys
import time
import urllib.request
from pathlib import Path

import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common.llm import resolve_model  # noqa: E402
from R7.blobs import find  # noqa: E402

WORDS = "склад поставка договор сумма отчёт клиент срок товар оплата возврат смена заявка".split()


def memory(threads: int, size: int = 2**28) -> float:
    """GB per second of plain reading: the sum of a 1 GB array, the best of seven runs."""
    torch.set_num_threads(threads)
    x, times = torch.ones(size), []  # 2**28 numbers of 4 bytes: far bigger than any processor cache
    for _ in range(7):
        started = time.perf_counter()
        x.sum()
        times.append(time.perf_counter() - started)
    return size * 4 / min(times) / 1e9


def run(model: str, words: int, tokens: int, **options) -> dict:
    """One answer. The text is random, so nothing is taken from the cache of the server."""
    prompt = " ".join(random.choices(WORDS, k=words)) + "\nНапиши длинный рассказ о работе склада."
    body = {"model": resolve_model(model), "prompt": prompt, "stream": False, "think": False,
            "options": {"num_ctx": 8192, "num_predict": tokens, "temperature": 0, **options}}
    request = urllib.request.Request("http://localhost:11434/api/generate", json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=900) as answer:
        return json.load(answer)


def speed(model: str, words: int, repeats: int = 3, **options) -> dict:
    run(model, 5, 2, **options)  # loading and warming up are not measured
    rows = [run(model, words, 100, **options) for _ in range(repeats)]
    read = [r["prompt_eval_count"] / r["prompt_eval_duration"] * 1e9 for r in rows]
    write = [r["eval_count"] / r["eval_duration"] * 1e9 for r in rows]
    return {"input": rows[0]["prompt_eval_count"], "output": rows[0]["eval_count"], "read": statistics.median(read),
            "write": statistics.median(write), "range": f"{min(write):.1f}-{max(write):.1f}"}


def show(label: str, r: dict, size: float, bandwidth: float) -> None:
    print(f"{label:<28}{size:>6.2f}{r['input']:>8}{r['output']:>7}{r['read']:>10.0f}{r['write']:>8.1f}{r['range']:>12}"
          f"{bandwidth / size:>9.1f}{r['write'] * size / bandwidth:>7.0%}", flush=True)


if __name__ == "__main__":
    random.seed(0)
    speeds = {n: memory(n) for n in (1, 2, 3)}
    print("memory, GB/s:", ", ".join(f"{n} threads {s:.1f}" for n, s in speeds.items()), flush=True)
    top = max(speeds.values())
    print(f"\n{'':<28}{'GB':>6}{'input':>8}{'output':>7}{'read t/s':>10}{'write':>8}{'min-max':>12}{'ceiling':>9}{'share':>7}")
    models = sys.argv[1:] or ["main"]
    for name in models:
        show(name, speed(name, 200), find(name).stat().st_size / 1e9, top)
    if not sys.argv[1:]:
        size = find("main").stat().st_size / 1e9
        for words in (20, 1500):
            show(f"main, {words} words", speed("main", words), size, top)
        for n in (1, 2, 3):
            show(f"main, {n} threads", speed("main", 200, num_thread=n), size, speeds[n])
