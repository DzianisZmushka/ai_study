"""Does parallelism help? A fake cloud (1 s per answer) against your local model.

Usage: uv run python E2/4/race.py
"""
import asyncio
import json
import sys
import time
from pathlib import Path

LABS = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(LABS))
from common.fake_server import FakeServer  # noqa: E402
from common.llm import load_profile  # noqa: E402
from openai import AsyncOpenAI  # noqa: E402

tickets = json.loads((LABS / "E1" / "7" / "tickets.json").read_text(encoding="utf-8"))


async def race(name: str, base_url: str, model: str, extra: dict) -> None:
    async with AsyncOpenAI(base_url=base_url, api_key="fake", timeout=300, max_retries=0) as client:
        async def ask(text: str) -> float:
            started = time.perf_counter()
            # A unique start, so that Ollama does not reuse an already read text.
            content = f"№{time.time_ns()}. {text} Предложи клиенту ответ в двух предложениях."
            await client.chat.completions.create(model=model, max_tokens=25, temperature=0, **extra,
                                                 messages=[{"role": "user", "content": content}])
            return time.perf_counter() - started

        await ask("Привет")  # load the model
        for limit in (1, 4, 12):
            gate = asyncio.Semaphore(limit)

            async def one(text: str) -> float:
                async with gate:
                    return await ask(text)
            started = time.perf_counter()
            waits = sorted(await asyncio.gather(*[one(t["text"]) for t in tickets]))
            print(f"{name:<10} сразу {limit:>2}:  всего {time.perf_counter() - started:5.1f} с, "
                  f"один ответ: от {waits[0]:.1f} до {waits[-1]:.1f} с")


with FakeServer(delay=1) as server:
    asyncio.run(race("облако", server.base_url, "fake", {}))
local = load_profile("local")
asyncio.run(race("локально", local.base_url, local.model, local.extra))
