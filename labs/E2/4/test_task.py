import asyncio
import dataclasses

import pytest
from common.llm import load_profile
from openai import AsyncOpenAI


def test_results_keep_order(task):
    async def worker(n):
        await asyncio.sleep(0.01 * (5 - n))  # the last one finishes first
        return n * 10
    assert asyncio.run(task.run_all([1, 2, 3, 4], worker, limit=4)) == [10, 20, 30, 40]


def test_limit(task):
    active = peak = 0

    async def worker(n):
        nonlocal active, peak
        active += 1
        peak = max(peak, active)
        await asyncio.sleep(0.01)
        active -= 1
    asyncio.run(task.run_all(list(range(20)), worker, limit=3))
    assert peak == 3, f"Одновременно работало {peak}, а разрешено 3"


def test_one_failure_does_not_lose_the_rest(task):
    async def worker(n):
        if n == 2:
            raise ValueError("битая заявка")
        return n
    results = asyncio.run(task.run_all([1, 2, 3], worker, limit=2))
    assert [results[0], results[2]] == [1, 3]
    assert isinstance(results[1], ValueError)


@pytest.mark.model
def test_real_model(task):
    profile = load_profile("local")
    fields = dataclasses.asdict(profile)

    words = ["накладная", "возврат", "курьер"]

    async def main():
        async with AsyncOpenAI(base_url=fields["base_url"], api_key="ollama", timeout=120) as client:
            async def repeat(word):
                r = await client.chat.completions.create(
                    model=fields["model"], temperature=0, max_tokens=10, **fields["extra"],
                    messages=[{"role": "user", "content": f"Повтори слово и больше ничего не пиши: {word}"}])
                return r.choices[0].message.content
            return await task.run_all(words, repeat, limit=2)
    answers = asyncio.run(main())
    for answer, expected in zip(answers, words):
        assert expected in str(answer).lower()
