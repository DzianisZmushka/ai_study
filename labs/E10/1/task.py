"""The desk between the web server and the model. AI wrote a version that accepts everybody and never lets go. Fix it.

Jobs(work, places=1, waiting=3, patience=60.0, clock=time.monotonic)
work is an async function: work(text) returns the answer. All methods are called inside a running event loop.

submit(text) -> id (a string, different for every job). At most `places` jobs run at the same time, at most `waiting`
more wait for a place, first come first served. No room to wait: raise Full, nothing is stored.
Full.retry_after is a whole number of seconds: the average working time of the finished answers (status "done", the wait
for a place and the failed ones do not count) divided by places, rounded up, at least 1. While there are no finished answers, the average is 10 seconds.

status(id) -> {"status": ..., "result": ..., "error": ...} or None for an unknown id. The status is one of:
- "queued", "running";
- "done": result is the answer;
- "failed": work raised an exception, error is "<exception type>: <text>". The place is free again;
- "expired": the job waited for a place longer than `patience` seconds. work is not called for it;
- "cancelled".
result and error are None where nothing is said about them.

cancel(id) -> True if the job was queued or running. A queued job never starts, the work of a running one is stopped
and its place is given to the next. False for an unknown or already finished job, its status does not change.

clock() gives the current time in seconds, the tests replace it.
"""
import asyncio
import time
import uuid
from collections.abc import Awaitable, Callable


class Full(Exception):
    def __init__(self, retry_after: int):
        super().__init__(f"busy, come back in {retry_after} s")
        self.retry_after = retry_after


class Jobs:
    def __init__(self, work: Callable[[str], Awaitable[str]], places: int = 1, waiting: int = 3,
                 patience: float = 60.0, clock: Callable[[], float] = time.monotonic):
        self.work, self.waiting, self.patience, self.clock = work, waiting, patience, clock
        self.gate = asyncio.Semaphore(places)
        self.jobs: dict[str, dict] = {}

    def submit(self, text: str) -> str:
        id = uuid.uuid4().hex
        self.jobs[id] = {"status": "queued", "result": None, "error": None}
        asyncio.create_task(self._run(self.jobs[id], text))
        return id

    async def _run(self, job: dict, text: str) -> None:
        async with self.gate:
            job["status"] = "running"
            job["result"] = await self.work(text)
            job["status"] = "done"

    def status(self, id: str) -> dict | None:
        return self.jobs.get(id)

    def cancel(self, id: str) -> bool:
        if id not in self.jobs:
            return False
        self.jobs[id]["status"] = "cancelled"
        return True
