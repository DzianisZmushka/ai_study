"""A fuse and a ladder of spare answers. AI wrote both for a demo where the server is either fine or dead. Fix them.

Breaker(failures=3, pause=30.0, clock=time.monotonic) watches one supplier.
- state "closed": allow() is True. After `failures` failures in a row the state becomes "open"; a success starts the count anew;
- state "open": allow() is False for `pause` seconds from the last failure. Then the state is "half-open";
- state "half-open": the first allow() is True, this is the trial request; the next ones are False until its result is known.
  success() -> "closed", failure() -> "open" for another `pause`. If the trial has not reported for `pause` seconds,
  one more trial is allowed.
state is a property. success() and failure() tell the result of an allowed request.

Step(name, ask, breaker=None): ask(question) returns a text, or raises Temporary (no connection, timeout, 429, 5xx)
or Permanent (400, 401). A step without a breaker is always allowed.

answer(question, steps) goes down the steps in order:
- a step that is not allowed is passed over, its ask is not called;
- Temporary: failure() for its breaker, go to the next step;
- Permanent: the supplier is alive, so success() for its breaker; the exception goes up, the next steps are not asked;
- a text: success() for its breaker, return {"text", "step": name, "degraded": True if it is not the first step,
  "passed": [names of the steps above that gave no answer]};
- nobody answered: raise Unavailable.
"""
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
        self.opened = 0.0

    @property
    def state(self) -> str:
        if self.count < self.failures:
            return "closed"
        return "open" if self.clock() - self.opened < self.pause else "half-open"

    def allow(self) -> bool:
        return self.state != "open"

    def success(self) -> None:
        pass

    def failure(self) -> None:
        self.count += 1
        if self.count == self.failures:
            self.opened = self.clock()


@dataclass
class Step:
    name: str
    ask: Callable[[str], str]
    breaker: Breaker | None = None


def answer(question: str, steps: list[Step]) -> dict:
    for step in steps:
        try:
            if step.breaker and not step.breaker.allow():
                continue
            return {"text": step.ask(question), "step": step.name, "degraded": False, "passed": []}
        except Exception:
            if step.breaker:
                step.breaker.failure()
    return {"text": "", "step": "", "degraded": True, "passed": [s.name for s in steps]}
