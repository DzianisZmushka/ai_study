import time
from collections.abc import Callable
from dataclasses import dataclass


class Temporary(Exception): ...
class Permanent(Exception): ...
class Unavailable(Exception): ...


class Breaker:
    def __init__(self, failures: int = 3, pause: float = 30.0, clock: Callable[[], float] = time.monotonic):
        self.failures, self.pause, self.clock = failures, pause, clock
        self.count = 0
        self.blocked_until: float | None = None  # None: closed
        self.trial = False

    @property
    def state(self) -> str:
        if self.blocked_until is None:
            return "closed"
        return "open" if self.clock() < self.blocked_until and not self.trial else "half-open"

    def allow(self) -> bool:
        if self.blocked_until is None:
            return True
        if self.clock() < self.blocked_until:
            return False
        self.trial = True
        self.blocked_until = self.clock() + self.pause  # nobody else until the trial reports, but not for ever
        return True

    def success(self) -> None:
        self.count, self.blocked_until, self.trial = 0, None, False

    def failure(self) -> None:
        self.count += 1
        if self.trial or self.count >= self.failures:
            self.blocked_until, self.trial = self.clock() + self.pause, False


@dataclass
class Step:
    name: str
    ask: Callable[[str], str]
    breaker: Breaker | None = None


def answer(question: str, steps: list[Step]) -> dict:
    passed = []
    for step in steps:
        if step.breaker and not step.breaker.allow():
            passed.append(step.name)
            continue
        try:
            text = step.ask(question)
        except Temporary:
            if step.breaker:
                step.breaker.failure()
            passed.append(step.name)
        except Permanent:
            if step.breaker:
                step.breaker.success()
            raise
        else:
            if step.breaker:
                step.breaker.success()
            return {"text": text, "step": step.name, "degraded": step is not steps[0], "passed": passed}
    raise Unavailable(", ".join(passed))
