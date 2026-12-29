"""The same question twice: a real call and a cached one. Usage: uv run python E2/6/speed.py"""
import importlib.util
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common.llm import call, resolve_model  # noqa: E402

spec = importlib.util.spec_from_file_location("task", Path(__file__).with_name("task.py"))
task = importlib.util.module_from_spec(spec)
spec.loader.exec_module(task)


def real(request: dict) -> dict:
    choice = call(**request).choices[0]
    return {"text": choice.message.content, "finish_reason": choice.finish_reason}


call("Привет", max_tokens=1)  # load the model
request = {"model": resolve_model("main"), "temperature": 0.7,
           "messages": [{"role": "user", "content": "Как оформить возврат? Ответь в двух предложениях."}]}
cache = task.Cache(str(Path(tempfile.mkdtemp()) / "cache.db"), ttl=3600)
for name in ("первый раз", "второй раз"):
    started = time.perf_counter()
    text = cache.ask(request, real)["text"]
    print(f"{name}: {(time.perf_counter() - started) * 1000:7.1f} мс  {text[:70]}")
