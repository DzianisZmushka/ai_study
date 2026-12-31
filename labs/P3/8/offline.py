"""The product without the internet: three questions with a guard on every connection. Needs Ollama, about a minute.

Usage: uv run python P3/8/offline.py
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from parts import LAYER, load  # noqa: E402
from versions import system  # noqa: E402

from common.llm import ask as call  # noqa: E402

step = load(8)
with step.only_local():
    try:
        import socket
        socket.create_connection(("example.com", 443), timeout=2)
        print("ограждение не работает: соединение с example.com открылось")
    except step.Outside as error:
        print("ограждение работает:", error)
    ask = system("v9", lambda messages, **params: call(messages, "main", temperature=0, max_tokens=400, **params))
    for question in ("Выручка по филиалам за 2025 год", "Какая прибыль за 2025 год?", "Выручка филиала в Казани за 2025 год"):
        started = time.perf_counter()
        outcome = ask(question)
        text = load(7).explain(outcome["request"], LAYER) if outcome["status"] == "answer" else outcome["reason"]
        print(f"\n{question}  {time.perf_counter() - started:.1f} с\n   {outcome['rows']}\n   {text}")
