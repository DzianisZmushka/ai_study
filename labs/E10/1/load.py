"""Eight clients at the same moment, then one more. Start app.py first. About three minutes.

Usage: uv run python E10/1/load.py
Every client is ready to wait for 20 seconds. The ninth one comes after 21 seconds, when the rush is over.
"""
import asyncio
import time

import httpx2 as httpx

BASE, PATIENCE = "http://127.0.0.1:8010", 20
QUESTION = "Напиши подробное вежливое письмо клиенту {}: доставка задерживается на три дня из-за снегопада."


async def simple(http, i: int) -> str:
    try:
        reply = await http.post("/ask", json={"text": QUESTION.format(i)}, timeout=PATIENCE)
        return "ответ" if reply.status_code == 200 else str(reply.status_code)
    except httpx.TimeoutException:
        return "не дождался"


async def queued(http, i: int) -> str:
    end = time.perf_counter() + PATIENCE
    reply = await http.post("/answers", json={"text": QUESTION.format(i)})
    if reply.status_code == 503:
        return f"отказ сразу, Retry-After {reply.headers['retry-after']}"
    place = reply.headers["location"]
    while time.perf_counter() < end:
        await asyncio.sleep(0.5)
        status = (await http.get(place)).json()["status"]
        if status == "done":
            return "ответ"
        if status in ("failed", "expired"):
            return status
    await http.delete(place)
    return "не дождался, отменил"


async def timed(way, http, i: int, start: float) -> None:
    came = time.perf_counter()
    result = await way(http, i)
    print(f"  клиент {i}: пришёл на {came - start:4.1f} с, через {time.perf_counter() - came:5.2f} с {result}", flush=True)


async def main() -> None:
    async with httpx.AsyncClient(base_url=BASE, timeout=30) as http:
        for second in range(61):  # the first start of the service is slow
            try:
                await http.get("/stats")
                break
            except httpx.ConnectError:
                if second == 60:
                    raise SystemExit("сервис не отвечает: сначала запусти app.py")
                await asyncio.sleep(1)
        for title, way in (("простой сервис", simple), ("очередь с пределом", queued)):
            await http.post("/ask", json={"text": "Привет"}, timeout=120)  # load the model
            before, start, began = (await http.get("/stats")).json()["answers"], time.perf_counter(), time.time()
            print(title)
            crowd = [asyncio.create_task(timed(way, http, i, start)) for i in range(1, 9)]
            await asyncio.sleep(PATIENCE + 1)
            await timed(way, http, 9, start)
            await asyncio.gather(*crowd)
            old = -1
            while old != (now := (await http.get("/stats")).json())["answers"]:  # wait until the model is idle
                old = now["answers"]
                await asyncio.sleep(25)  # longer than one answer
            print(f"  модель написала ответов: {old - before}, последний на {now['last'] - began:.0f} с")


asyncio.run(main())
