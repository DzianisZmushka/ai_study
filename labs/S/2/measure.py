"""Measure this PC. Usage: uv run python S/2/measure.py [model role or tag]"""
import importlib.util
import json
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common.llm import resolve_model  # noqa: E402

spec = importlib.util.spec_from_file_location("task", Path(__file__).with_name("task.py"))
task = importlib.util.module_from_spec(spec)
spec.loader.exec_module(task)

model = resolve_model(sys.argv[1] if len(sys.argv) > 1 else "main")
ticket = "Клиент просит перенести доставку паллет на вторник, пропуск заказан, водитель звонит за час. "
body = {"model": model, "stream": False, "think": False, "options": {"num_predict": 150},
        # A unique start: otherwise Ollama reuses the already read text and reports absurd speed.
        "prompt": f"Запрос {time.time_ns()}. " + ticket * 20 + "Напиши подробный ответ клиенту."}
request = urllib.request.Request("http://localhost:11434/api/generate", json.dumps(body).encode())
stats = json.load(urllib.request.urlopen(request, timeout=600))
print(model, task.summary(stats))
