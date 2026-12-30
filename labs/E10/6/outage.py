"""Five minutes without the model, with and without the fuse. The time is simulated, the run takes a second.

Usage: uv run python E10/6/outage.py         needs your task.py
A question comes every 5 seconds for 10 minutes. From the 120th to the 420th second the server hangs, and the client gives
up after 20 seconds. The questions are answered one after another.
"""
import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("ladder", HERE / ("solution.py" if "--solution" in sys.argv else "task.py"))
ladder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ladder)


class Clock:
    now = 0.0

    def __call__(self) -> float:
        return self.now


def play(fuse: bool) -> None:
    clock, waits, asked = Clock(), [], 0

    def model(question: str) -> str:
        nonlocal asked
        if 120 <= clock.now < 420:
            asked += 1
            clock.now += 20
            raise ladder.Temporary("timeout")
        clock.now += 3
        return "answer"

    breaker = ladder.Breaker(failures=3, pause=30, clock=clock) if fuse else None
    steps = [ladder.Step("model", model, breaker), ladder.Step("template", lambda q: "spare text")]
    names = []
    for came in range(0, 600, 5):
        clock.now = max(clock.now, came)
        names.append(ladder.answer("?", steps)["step"])
        waits.append(clock.now - came)
    waits.sort()
    print(f"{'с предохранителем' if fuse else 'без предохранителя':<20} впустую к серверу: {asked:>2}, "
          f"ответ p50 {waits[len(waits) // 2 - 1]:>5.0f} с, самый долгий {waits[-1]:>4.0f} с, "
          f"запасных ответов {names.count('template'):>2} из {len(names)}, последний ответ на {clock.now:.0f} с")


play(False)
play(True)
