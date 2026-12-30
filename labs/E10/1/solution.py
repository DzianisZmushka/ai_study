import asyncio
import math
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
        self.work, self.places, self.waiting = work, places, waiting
        self.patience, self.clock = patience, clock
        self.gate = asyncio.Semaphore(places)
        self.jobs: dict[str, dict] = {}
        self.tasks: dict[str, asyncio.Task] = {}  # only the unfinished ones; also keeps them from garbage collection
        self.times: list[float] = []

    def submit(self, text: str) -> str:
        if len(self.tasks) >= self.places + self.waiting:
            average = sum(self.times) / len(self.times) if self.times else 10
            raise Full(max(1, math.ceil(average / self.places)))
        id = uuid.uuid4().hex
        self.jobs[id] = {"status": "queued", "result": None, "error": None}
        self.tasks[id] = asyncio.create_task(self._run(id, text, self.clock()))
        return id

    async def _run(self, id: str, text: str, came: float) -> None:
        job = self.jobs[id]
        try:
            async with self.gate:
                started = self.clock()
                if started - came > self.patience:
                    job["status"] = "expired"
                    return
                job["status"] = "running"
                job["result"] = await self.work(text)
                job["status"] = "done"
                self.times.append(self.clock() - started)
        except Exception as error:  # CancelledError is not an Exception and goes on its way
            job.update(status="failed", error=f"{type(error).__name__}: {error}")
        finally:
            self.tasks.pop(id, None)

    def status(self, id: str) -> dict | None:
        return self.jobs.get(id)

    def cancel(self, id: str) -> bool:
        task = self.tasks.pop(id, None)
        if task is None:
            return False
        self.jobs[id]["status"] = "cancelled"
        task.cancel()
        return True
