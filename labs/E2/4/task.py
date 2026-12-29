"""AI wrote a batch runner. On 5 tickets it works. On 3000 the provider answers 429,
and one broken ticket destroys the results of the whole night. Fix it.

run_all must:
- process all items, results in the order of items;
- never run more than `limit` workers at once;
- return the exception itself in place of a failed item and keep the other results.
"""
import asyncio
from collections.abc import Awaitable, Callable


async def run_all(items: list, worker: Callable[[object], Awaitable], limit: int) -> list:
    results = []

    async def one(item):
        results.append(await worker(item))

    await asyncio.gather(*[one(item) for item in items])
    return results
