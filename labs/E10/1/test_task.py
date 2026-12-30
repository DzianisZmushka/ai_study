import asyncio

import pytest


class Model:
    """A model that answers when the test says so."""

    def __init__(self):
        self.started, self.stopped, self.doors = [], [], {}

    async def __call__(self, text):
        self.started.append(text)
        self.doors[text] = asyncio.Event()
        try:
            await self.doors[text].wait()
        except asyncio.CancelledError:
            self.stopped.append(text)
            raise
        if text == "сбой":
            raise ValueError("нет связи")
        return text.upper()

    async def finish(self, text):
        self.doors[text].set()
        await settle()


async def settle():
    for _ in range(20):
        await asyncio.sleep(0)


def run(scenario):
    async def guarded():
        async with asyncio.timeout(5):
            await scenario()
    asyncio.run(guarded())


def test_answer_and_order(task):
    async def scenario():
        model = Model()
        jobs = task.Jobs(model, places=1, waiting=3)
        a, b, c = (jobs.submit(t) for t in ("а", "б", "в"))
        await settle()
        assert [jobs.status(i)["status"] for i in (a, b, c)] == ["running", "queued", "queued"]
        await model.finish("а")
        assert jobs.status(a) == {"status": "done", "result": "А", "error": None}
        assert model.started == ["а", "б"]
        assert jobs.status("нет такого") is None
    run(scenario)


def test_line_has_an_end(task):
    async def scenario():
        model = Model()
        jobs = task.Jobs(model, places=2, waiting=1)
        for text in ("а", "б", "в"):
            jobs.submit(text)
        with pytest.raises(task.Full) as full:
            jobs.submit("г")
        assert full.value.retry_after == 5, "Ответов ещё нет: 10 секунд на два места"
        await settle()
        await model.finish("а")
        jobs.submit("д")
        await settle()
        assert model.started == ["а", "б", "в"], "Отказанная задача не должна запуститься"
    run(scenario)


def test_retry_after_from_real_times(task):
    async def scenario():
        now = [0.0]
        model = Model()
        jobs = task.Jobs(model, places=1, waiting=0, clock=lambda: now[0])
        for text, seconds in (("а", 20), ("б", 25)):
            jobs.submit(text)
            await settle()
            now[0] += seconds
            await model.finish(text)
        jobs.submit("в")
        with pytest.raises(task.Full) as full:
            jobs.submit("г")
        assert full.value.retry_after == 23, "Среднее 22,5 секунды, округлить вверх"
    run(scenario)


def test_retry_after_counts_only_the_work(task):
    async def scenario():
        now = [0.0]
        model = Model()
        jobs = task.Jobs(model, places=1, waiting=2, clock=lambda: now[0])
        for text in ("сбой", "а", "б"):
            jobs.submit(text)
        for text, seconds in (("сбой", 40), ("а", 6), ("б", 6)):
            await settle()
            now[0] += seconds
            await model.finish(text)
        for text in ("в", "г", "д"):
            jobs.submit(text)
        with pytest.raises(task.Full) as full:
            jobs.submit("е")
        assert full.value.retry_after == 6, "Ожидание места и сбои в среднее время ответа не входят"
    run(scenario)


def test_failure_frees_the_place(task):
    async def scenario():
        model = Model()
        jobs = task.Jobs(model, places=1, waiting=3)
        bad, good = jobs.submit("сбой"), jobs.submit("а")
        await settle()
        await model.finish("сбой")
        assert jobs.status(bad) == {"status": "failed", "result": None, "error": "ValueError: нет связи"}
        assert jobs.status(good)["status"] == "running"
    run(scenario)


def test_nobody_waits_for_it_any_more(task):
    async def scenario():
        now = [0.0]
        model = Model()
        jobs = task.Jobs(model, places=1, waiting=3, patience=30, clock=lambda: now[0])
        jobs.submit("а")
        await settle()
        late = jobs.submit("б")
        now[0] = 25.0
        fresh = jobs.submit("в")
        now[0] = 31.0
        await model.finish("а")
        assert jobs.status(late)["status"] == "expired" and "б" not in model.started
        assert jobs.status(fresh)["status"] == "running", "После просроченной задачи очередь идёт дальше"
    run(scenario)


def test_cancel_running(task):
    async def scenario():
        model = Model()
        jobs = task.Jobs(model, places=1, waiting=3)
        a, b = jobs.submit("а"), jobs.submit("б")
        await settle()
        assert jobs.cancel(a) is True
        await settle()
        assert model.stopped == ["а"], "Модель должна прекратить работу"
        assert jobs.status(a)["status"] == "cancelled" and jobs.status(b)["status"] == "running"
        assert jobs.cancel(a) is False and jobs.cancel("нет такого") is False
        await model.finish("б")
        assert jobs.cancel(b) is False and jobs.status(b)["status"] == "done"
    run(scenario)


def test_cancel_queued(task):
    async def scenario():
        model = Model()
        jobs = task.Jobs(model, places=1, waiting=1)
        jobs.submit("а")
        b = jobs.submit("б")
        await settle()
        assert jobs.cancel(b) is True
        jobs.submit("в")
        await settle()
        await model.finish("а")
        assert model.started == ["а", "в"], "Отменённая не запускается, её место в очереди свободно"
    run(scenario)
