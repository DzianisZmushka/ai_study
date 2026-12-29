"""Print an answer as it is written and measure the waiting. Usage: uv run python E2/2/watch.py"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common.llm import call  # noqa: E402

started, first, count, usage = time.perf_counter(), None, 0, None
stream = call("Объясни клиенту, почему доставка задержалась из-за снегопада и что делать. 5-7 предложений.",
              temperature=0, stream=True, stream_options={"include_usage": True})
for chunk in stream:
    count += 1
    if chunk.usage:
        usage = chunk.usage
    if chunk.choices and chunk.choices[0].delta.content:
        first = first or time.perf_counter() - started
        print(chunk.choices[0].delta.content, end="", flush=True)
print(f"\n\nпервый токен: {first:.1f} с, весь ответ: {time.perf_counter() - started:.1f} с, "
      f"кусков: {count}, токенов: {usage.completion_tokens}")
