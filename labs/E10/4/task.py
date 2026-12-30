"""A small tracer. AI wrote it for a demo with one user and one step. Fix it for a real service.

Tracer(write, clock=time.perf_counter): write is called with a finished span, clock gives seconds.

with tracer.span(name, attributes) as span:     # attributes is a dictionary, may be left out
    span.set(key, value)                        # adds one more attribute

When the block ends, write gets exactly one dictionary:
{"trace", "id", "parent", "name", "start", "seconds", "status", "attributes"}
- a span opened inside another one has its id in "parent" and the same "trace"; an outer span has parent None and a new trace;
- requests served at the same time (asyncio tasks) do not mix: each has its own trace;
- status is "ok", or "error" if any exception left the block, a cancelled request too. Then attributes["error.type"] is the name of the exception
  class, the text of the exception is stored nowhere, and the exception goes on to the caller;
- the values of the keys in CONTENT are never stored. Instead of "<key>" there is "<key>.length" with len(str(value)).

own_time(spans) -> {name: seconds}: the time spent in the spans of this name themselves, without the spans directly inside
them (those inside run one after another). Spans with the same name are added up. The biggest comes first.
"""
import time
import uuid
from collections.abc import Callable
from contextlib import contextmanager

CONTENT = {"gen_ai.system_instructions", "gen_ai.input.messages", "gen_ai.output.messages", "gen_ai.retrieval.query.text"}


class Span:
    def __init__(self, trace: str, parent: str | None, name: str):
        self.trace, self.id, self.parent, self.name = trace, uuid.uuid4().hex[:16], parent, name
        self.attributes: dict = {}

    def set(self, key: str, value) -> None:
        self.attributes[key] = value


class Tracer:
    def __init__(self, write: Callable[[dict], None], clock: Callable[[], float] = time.perf_counter):
        self.write, self.clock = write, clock
        self.stack: list[Span] = []

    @contextmanager
    def span(self, name: str, attributes: dict | None = None):
        parent = self.stack[-1] if self.stack else None
        span = Span(parent.trace if parent else uuid.uuid4().hex, parent.id if parent else None, name)
        span.attributes.update(attributes or {})
        self.stack.append(span)
        started = self.clock()
        yield span
        self.stack.pop()
        self.write({"trace": span.trace, "id": span.id, "parent": span.parent, "name": name, "start": started,
                    "seconds": self.clock() - started, "status": "ok", "attributes": span.attributes})


def own_time(spans: list[dict]) -> dict[str, float]:
    result: dict[str, float] = {}
    for span in spans:
        result[span["name"]] = result.get(span["name"], 0) + span["seconds"]
    return dict(sorted(result.items(), key=lambda pair: -pair[1]))
