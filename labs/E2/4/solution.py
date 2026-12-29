import asyncio
from collections.abc import Awaitable, Callable


async def run_all(items: list, worker: Callable[[object], Awaitable], limit: int) -> list:
    gate = asyncio.Semaphore(limit)

    async def one(item):
        async with gate:
            return await worker(item)

    return await asyncio.gather(*[one(item) for item in items], return_exceptions=True)
