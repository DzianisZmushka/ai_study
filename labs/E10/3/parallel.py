"""How the server behaves when several people ask at once: first token, whole answer, total speed.

Usage: uv run python E10/3/parallel.py [clients ...]     default: 1 2 4, about five minutes
The address is taken from OLLAMA_URL, so that a second server with another OLLAMA_NUM_PARALLEL can be measured.
"""
import json
import math
import os
import sys
import threading
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common.llm import resolve_model  # noqa: E402

URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434")
MODEL = resolve_model("main")
ORDERS = ["чайник", "лампа", "рюкзак", "кресло", "принтер", "самокат", "утюг", "палатка"]
QUESTION = ("Клиент {n} пишет: «Заказал {item} неделю назад, трек не обновляется с понедельника, в чате отвечают роботы, "
            "а деньги уже списали. Завтра уезжаю, посылку принять будет некому. Что мне делать?» "
            "Напиши подробный вежливый ответ оператора в пяти пунктах.")


def chat(text: str, system: str = "", tokens: int = 80) -> dict:
    """One streamed answer: seconds to the first token and to the end, and what the server says about itself."""
    messages = [{"role": "system", "content": system}] * bool(system) + [{"role": "user", "content": text}]
    body = {"model": MODEL, "messages": messages, "think": False, "stream": True,
            "options": {"num_predict": tokens, "temperature": 0}}
    request = urllib.request.Request(URL + "/api/chat", json.dumps(body).encode(), {"content-type": "application/json"})
    started, first = time.perf_counter(), None
    with urllib.request.urlopen(request, timeout=600) as reply:
        for line in reply:
            part = json.loads(line)
            if first is None and part["message"]["content"]:
                first = time.perf_counter() - started
    return {"first": first, "total": time.perf_counter() - started, "read": part["prompt_eval_count"],
            "read_seconds": part.get("prompt_eval_duration", 0) / 1e9, "written": part["eval_count"],
            "write_seconds": part["eval_duration"] / 1e9}


def percentile(values: list[float], share: float) -> float:
    return sorted(values)[max(0, math.ceil(len(values) * share) - 1)]


def crowd(clients: int, each: int) -> None:
    rows: list[dict] = []

    def person(n: int) -> None:
        for turn in range(each):  # the next question only after the previous answer
            rows.append(chat(QUESTION.format(n=f"{clients}-{n}-{turn}", item=ORDERS[(n + turn) % len(ORDERS)])))

    people = [threading.Thread(target=person, args=(n,)) for n in range(clients)]
    started = time.perf_counter()
    for thread in people:
        thread.start()
    for thread in people:
        thread.join()
    wall = time.perf_counter() - started
    total, first = [r["total"] for r in rows], [r["first"] for r in rows]
    print(f"{clients:>7} {len(rows):>8} {percentile(first, .5):>13.1f} {percentile(total, .5):>11.1f} {percentile(total, .95):>9.1f}"
          f" {len(rows) / wall * 60:>9.1f} {sum(r['written'] for r in rows) / wall:>9.1f}"
          f" {sum(total) / wall:>12.2f}", flush=True)


if __name__ == "__main__":
    chat("Привет", tokens=5)  # load the model outside the measurement
    print("людей   ответов   до 1-го, p50   ответ, p50   ответ p95   ответов/мин   токенов/с   в работе")
    for clients in [int(a) for a in sys.argv[1:]] or [1, 2, 4]:
        crowd(clients, each=3 if clients > 1 else 6)
