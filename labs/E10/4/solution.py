import contextvars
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
        if key in CONTENT:
            self.attributes[f"{key}.length"] = len(str(value))
        else:
            self.attributes[key] = value


class Tracer:
    def __init__(self, write: Callable[[dict], None], clock: Callable[[], float] = time.perf_counter):
        self.write, self.clock = write, clock
        self.current: contextvars.ContextVar[Span | None] = contextvars.ContextVar("span", default=None)

    @contextmanager
    def span(self, name: str, attributes: dict | None = None):
        parent = self.current.get()
        span = Span(parent.trace if parent else uuid.uuid4().hex, parent.id if parent else None, name)
        for key, value in (attributes or {}).items():
            span.set(key, value)
        token, started, status = self.current.set(span), self.clock(), "ok"
        try:
            yield span
        except BaseException as error:  # a cancelled request is an outcome too
            status = "error"
            span.attributes["error.type"] = type(error).__name__  # the text of the error may hold personal data
            raise
        finally:
            self.current.reset(token)
            self.write({"trace": span.trace, "id": span.id, "parent": span.parent, "name": name, "start": started,
                        "seconds": self.clock() - started, "status": status, "attributes": span.attributes})


def own_time(spans: list[dict]) -> dict[str, float]:
    inside: dict[str, float] = {}
    for span in spans:
        if span["parent"]:
            inside[span["parent"]] = inside.get(span["parent"], 0) + span["seconds"]
    result: dict[str, float] = {}
    for span in spans:
        result[span["name"]] = result.get(span["name"], 0) + span["seconds"] - inside.get(span["id"], 0)
    return dict(sorted(result.items(), key=lambda pair: -pair[1]))
