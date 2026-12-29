"""How the openai client behaves when the server fails. Usage: uv run python E2/3/flaky.py"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common.fake_server import FakeServer  # noqa: E402
from openai import OpenAI  # noqa: E402

CASES = {
    "500, 500, потом 200": (dict(plan=[500, 500, 200]), {}),
    "всегда 500": (dict(plan=[500]), {}),
    "400": (dict(plan=[400]), {}),
    "401": (dict(plan=[401]), {}),
    "429, просит 2 с": (dict(plan=[429, 200], retry_after=2), {}),
    "ответ 3 с, timeout=1": (dict(delay=3), {"timeout": 1}),
}
for name, (server_args, client_args) in CASES.items():
    with FakeServer(**server_args) as server:
        client = OpenAI(base_url=server.base_url, api_key="fake", **client_args)
        started = time.perf_counter()
        try:
            result = client.chat.completions.create(
                model="fake", messages=[{"role": "user", "content": "?"}]).choices[0].message.content
        except Exception as error:
            result = type(error).__name__
        seconds = time.perf_counter() - started
        print(f"{name:<22} {result:<20} запросов: {len(server.hits)}  время: {seconds:.1f} с")
